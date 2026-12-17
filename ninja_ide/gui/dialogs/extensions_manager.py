# -*- coding: utf-8 -*-
#
# This file is part of NINJA-IDE (http://ninja-ide.org).
#
# NINJA-IDE is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# any later version.
#
# NINJA-IDE is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with NINJA-IDE; If not, see <http://www.gnu.org/licenses/>.

"""Diálogos del menú Extensions: temas, editor schemes, plugins y lenguajes.

La estructura es la del sistema original (menú Extensions), pero apuntando al
sistema vivo de temas (``.ninjatheme``) y de schemes (JSON de colores). La
página vieja ``preferences_theme`` quedó huérfana del sistema ``.qss`` muerto.
"""

import json
import os

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox,
                             QHBoxLayout, QLabel, QLineEdit, QListWidget,
                             QMessageBox, QPushButton, QVBoxLayout)

from ninja_ide import resources
from ninja_ide import translations
from ninja_ide.gui.ide import IDE


# ── utilidades puras (probadas en ninja_tests) ────────────────────────────


def theme_files():
    """Lista (nombre, ruta) de temas: empaquetados + del usuario."""
    found = []
    for directory in (resources.NINJA_THEMES, resources.NINJA_THEMES_DOWNLOAD):
        if not os.path.isdir(directory):
            continue
        for fname in sorted(os.listdir(directory)):
            if not fname.endswith(".ninjatheme"):
                continue
            path = os.path.join(directory, fname)
            try:
                with open(path, encoding="utf-8") as handle:
                    name = json.load(handle).get("name") or fname[:-11]
            except (ValueError, OSError):
                name = fname[:-11]
            found.append((name, path))
    return found


def theme_names():
    return [name for name, _path in theme_files()]


def slugify(name):
    slug = "".join(c if c.isalnum() or c in "-_" else "-" for c in name)
    return slug.strip("-").lower() or "mi-tema"


def create_theme_file(name, base_name, dest_dir):
    """Copia un tema base como tema nuevo del usuario. Devuelve la ruta.

    El tema nuevo es el JSON del base con el campo "name" cambiado: el usuario
    lo edita en el IDE para ajustar colores (ver docs en 07.8).
    """
    base_path = None
    for theme_name, path in theme_files():
        if theme_name == base_name:
            base_path = path
            break
    if base_path is None:
        raise FileNotFoundError("tema base no encontrado: %s" % base_name)
    with open(base_path, encoding="utf-8") as handle:
        data = json.load(handle)
    data["name"] = name
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, slugify(name) + ".ninjatheme")
    with open(dest, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
    return dest


# ── Temas ─────────────────────────────────────────────────────────────────


class ThemeCreatorDialog(QDialog):
    """Crear tu propio tema: nombre + tema base → .ninjatheme del usuario."""

    def __init__(self, parent=None):
        super(ThemeCreatorDialog, self).__init__(parent)
        self.setWindowTitle(self.tr("Create Theme"))
        self.setMinimumWidth(420)
        vbox = QVBoxLayout(self)
        vbox.addWidget(QLabel(
            self.tr("New theme name (it will start as a copy of the base):")))
        self.line_name = QLineEdit()
        self.line_name.setPlaceholderText(self.tr("my_theme"))
        vbox.addWidget(self.line_name)
        vbox.addWidget(QLabel(self.tr("Base theme:")))
        self.combo_base = QComboBox()
        self.combo_base.addItems(theme_names())
        current = QSettings_theme()
        if current in theme_names():
            self.combo_base.setCurrentText(current)
        vbox.addWidget(self.combo_base)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(
            self.tr("Create and apply"))
        buttons.accepted.connect(self._create)
        buttons.rejected.connect(self.reject)
        vbox.addWidget(buttons)

    def _create(self):
        name = self.line_name.text().strip()
        if not name:
            QMessageBox.information(
                self, self.tr("Create Theme"),
                self.tr("The theme needs a name."))
            return
        if name in theme_names():
            QMessageBox.information(
                self, self.tr("Create Theme"),
                self.tr("There is already a theme named '%s'.") % name)
            return
        try:
            dest = create_theme_file(
                name, self.combo_base.currentText(),
                resources.NINJA_THEMES_DOWNLOAD)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, self.tr("Create Theme"), str(exc))
            return
        ide = IDE.get_service("ide")
        if ide is not None:
            ide.apply_theme(name)
            ide.refresh_theme_menu()
        # Abrir el JSON en el editor: aquí se ajustan los colores
        main_container = IDE.get_service("main_container")
        if main_container is not None:
            main_container.open_file(dest)
        self.accept()


# ── Editor Schemes ────────────────────────────────────────────────────────


class SchemesDialog(QDialog):
    """Editor Schemes: elegir el scheme de colores del editor y crear el tuyo."""

    def __init__(self, parent=None):
        super(SchemesDialog, self).__init__(parent)
        self.setWindowTitle(translations.TR_EDITOR_SCHEMES)
        self.setMinimumWidth(420)
        vbox = QVBoxLayout(self)
        vbox.addWidget(QLabel(
            self.tr("Editor color scheme (applies live):")))
        self.list_schemes = QListWidget()
        self._schemes = {}
        self._refresh()
        vbox.addWidget(self.list_schemes)
        row = QHBoxLayout()
        btn_new = QPushButton(self.tr("Create scheme…"))
        btn_new.clicked.connect(self._create_scheme)
        btn_apply = QPushButton(self.tr("Apply"))
        btn_apply.clicked.connect(self._apply)
        row.addWidget(btn_new)
        row.addStretch(1)
        row.addWidget(btn_apply)
        vbox.addLayout(row)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        vbox.addWidget(buttons)

    def _refresh(self):
        from ninja_ide.tools import json_manager
        self._schemes = json_manager.load_editor_schemes()
        self.list_schemes.clear()
        for name in sorted(self._schemes):
            self.list_schemes.addItem(name)
        current = resources.COLOR_SCHEME.get("name")
        items = self.list_schemes.findItems(current, Qt.MatchFlag.MatchExactly)
        if items:
            self.list_schemes.setCurrentItem(items[0])

    def _apply(self):
        item = self.list_schemes.currentItem()
        if item is None:
            return
        self._apply_scheme(item.text())
        self.accept()

    def _apply_scheme(self, name):
        scheme = self._schemes.get(name)
        if scheme is None:
            return
        resources.COLOR_SCHEME = scheme
        # Re-pintar los editores abiertos con el scheme nuevo
        main_container = IDE.get_service("main_container")
        combo_area = getattr(main_container, "combo_area", None)
        stacked = getattr(combo_area, "stacked", None)
        if stacked is not None:
            for index in range(stacked.count()):
                editor = stacked.widget(index)
                register = getattr(editor, "register_syntax_for", None)
                if callable(register):
                    register()
        bar = (IDE.get_service("status_bar") or
               (main_container.window().statusBar()
                if main_container else None))
        if bar is not None:
            bar.showMessage(translations.TR_EDITOR_SCHEMES + ": " + name, 4000)

    def _create_scheme(self):
        from ninja_ide.gui.dialogs.preferences import (
            preferences_editor_scheme_designer)
        item = self.list_schemes.currentItem()
        base = dict(self._schemes.get(
            item.text() if item else "", resources.COLOR_SCHEME))
        designer = preferences_editor_scheme_designer.EditorSchemeDesigner(
            base, self)
        designer.exec()
        self._refresh()


# ── Plugins y Lenguajes ───────────────────────────────────────────────────


class _ExtensionsFolderDialog(QDialog):
    """Diálogo común: qué hay instalado + abrir la carpeta de extensiones."""

    def __init__(self, title, description, folder, listing, parent=None):
        super(_ExtensionsFolderDialog, self).__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(440)
        vbox = QVBoxLayout(self)
        vbox.addWidget(QLabel(description))
        self.list_items = QListWidget()
        self.list_items.addItems(listing)
        vbox.addWidget(self.list_items)
        row = QHBoxLayout()
        self._folder = folder
        btn_open = QPushButton(self.tr("Open folder"))
        btn_open.clicked.connect(self._open_folder)
        row.addWidget(btn_open)
        row.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        row.addWidget(buttons)
        vbox.addLayout(row)

    def _open_folder(self):
        os.makedirs(self._folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(self._folder))


class PluginsDialog(_ExtensionsFolderDialog):
    """Plugins Store: lo instalado en la carpeta de plugins del usuario."""

    def __init__(self, parent=None):
        listing = _list_folder(resources.PLUGINS)
        super(PluginsDialog, self).__init__(
            translations.TR_MANAGE_PLUGINS,
            self.tr("Plugins installed in your extensions folder "
                    "(the plugin engine is being revived — see 07.8):"),
            resources.PLUGINS, listing, parent)


class LanguagesDialog(_ExtensionsFolderDialog):
    """Language Manager: definiciones de lenguaje cargadas y del usuario."""

    def __init__(self, parent=None):
        from ninja_ide.core import settings
        bundled = sorted(getattr(settings, "SYNTAX", {}).keys())
        listing = ["%s  (bundled)" % name for name in bundled]
        user = _list_folder(resources.LANGS)
        listing += ["%s  (user)" % name for name in user]
        super(LanguagesDialog, self).__init__(
            translations.TR_LANGUAGE_MANAGER,
            self.tr("Languages known to the editor "
                    "(drop your own in the languages folder):"),
            resources.LANGS, listing, parent)


def _list_folder(folder):
    if not os.path.isdir(folder):
        return []
    return sorted(os.listdir(folder))


def QSettings_theme():
    """Tema recordado en QSettings (o el default)."""
    try:
        from PyQt6.QtCore import QSettings
        return QSettings().value(
            'preferences/interface/theme', 'Ninja Rojo', type=str)
    except Exception:  # pragma: no cover
        return 'Ninja Rojo'

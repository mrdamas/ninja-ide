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

"""Gestor de atajos (Preferences → Shortcuts).

Regresiones: load_shortcuts() no se llamaba al arrancar (la página
arrancaba vacía y los atajos personalizados nunca se aplicaban) y las
claves del diccionario de nombres no coincidían con las de
resources.SHORTCUTS (KeyError al abrir la página).
"""

import pytest

from PyQt6.QtCore import QObject
from PyQt6.QtCore import QSettings
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QMessageBox

from ninja_ide import resources
from ninja_ide.core import settings
from ninja_ide.gui.dialogs.preferences import preferences_shortcuts


class _FakePreferences(QObject):
    savePreferences = pyqtSignal()


@pytest.fixture
def isolated_settings(tmp_path, monkeypatch):
    ini = tmp_path / "ninja_settings.ini"
    monkeypatch.setattr(resources, "SETTINGS_PATH", str(ini))
    return ini


@pytest.fixture
def shortcuts_page(qtbot, isolated_settings):
    resources.load_shortcuts()
    # El constructor ya carga los atajos (_load_shortcuts en __init__)
    page = preferences_shortcuts.ShortcutConfiguration(_FakePreferences())
    qtbot.addWidget(page)
    return page


def _item_by_name(page, name):
    for index in range(page.result_widget.topLevelItemCount()):
        item = page.result_widget.topLevelItem(index)
        if item.text(2) == name:
            return item
    return None


def test_load_shortcuts_puebla_custom(isolated_settings):
    assert not resources.CUSTOM_SHORTCUTS  # aún sin cargar
    resources.load_shortcuts()
    assert len(resources.CUSTOM_SHORTCUTS) == len(resources.SHORTCUTS)


def test_pagina_lista_todos_los_atajos_sin_keyerror(shortcuts_page,
                                                    isolated_settings):
    assert shortcuts_page.result_widget.topLevelItemCount() == \
        len(resources.SHORTCUTS)


def test_cambio_sin_conflicto_se_aplica(shortcuts_page, isolated_settings):
    item = _item_by_name(shortcuts_page, "find")
    shortcuts_page.result_widget.setCurrentItem(item)

    shortcuts_page._shortcut_changed(QKeySequence("Ctrl+Alt+Shift+X"))
    assert item.text(1) == "Ctrl+Alt+Shift+X"


def test_conflicto_rechazado_mantiene_el_original(shortcuts_page,
                                                  isolated_settings,
                                                  monkeypatch):
    item = _item_by_name(shortcuts_page, "find")
    shortcuts_page.result_widget.setCurrentItem(item)
    original = item.text(1)

    asked = []
    monkeypatch.setattr(
        QMessageBox, "warning",
        staticmethod(lambda *a, **k: (asked.append(True) or
                                      QMessageBox.StandardButton.No)))

    # usa el atajo de OTRO ítem → conflicto → preguntar → rechazado
    other = _item_by_name(shortcuts_page, "save-file")
    shortcuts_page._shortcut_changed(QKeySequence(other.text(1)))

    assert asked, "el conflicto debería haberse preguntado"
    assert item.text(1) == original


def test_conflicto_aceptado_libera_el_otro(shortcuts_page,
                                           isolated_settings,
                                           monkeypatch):
    item = _item_by_name(shortcuts_page, "find")
    shortcuts_page.result_widget.setCurrentItem(item)
    other = _item_by_name(shortcuts_page, "save-file")
    # Texto nativo del otro atajo: en macOS es «⌘S». La comparación debe
    # hacerse con QKeySequence, no con strings (portable entre SO).
    conflicting = QKeySequence(other.text(1))

    monkeypatch.setattr(
        QMessageBox, "warning",
        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))

    shortcuts_page._shortcut_changed(conflicting)

    assert item.text(1) == conflicting.toString()
    assert other.text(1) == "", "el dueño anterior debe liberar el atajo"


def test_save_persiste_y_reload_aplica(shortcuts_page, isolated_settings):
    item = _item_by_name(shortcuts_page, "find")
    shortcuts_page.result_widget.setCurrentItem(item)
    shortcuts_page._shortcut_changed(QKeySequence("Ctrl+Alt+Shift+J"))
    shortcuts_page.save()

    qsettings = QSettings(str(isolated_settings), QSettings.Format.IniFormat)
    qsettings.beginGroup("shortcuts")
    assert qsettings.value("find") == "Ctrl+Alt+Shift+J"
    qsettings.endGroup()

    resources.load_shortcuts()
    assert resources.get_shortcut("find").toString() == "Ctrl+Alt+Shift+J"

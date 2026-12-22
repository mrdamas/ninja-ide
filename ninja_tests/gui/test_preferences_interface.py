# -*- coding: utf-8 -*-
#
# This file is part of NINJA-IDE (http://ninja-ide.org).
#
# NINJA-IDE is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.
#
# NINJA-IDE is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with NINJA-IDE.  If not, see <http://www.gnu.org/licenses/>.

"""Persistencia de Preferencias → Interface.

Regresiones:
- Project Explorer y Symbols List se guardaban bajo ``ide/interface/...``
  pero ``load_settings()`` tenía esas cargas comentadas.
- Web Inspector, Errors List y Migration List no se guardaban, y las dos
  primeras se leían desde el grupo equivocado (``interface/...``).
"""

from PyQt6.QtCore import QSettings, pyqtSignal
from PyQt6.QtWidgets import QWidget

from ninja_ide import resources
from ninja_ide.core import nsettings
from ninja_ide.core import settings
from ninja_ide.gui.dialogs.preferences import preferences_interface


class _FakePreferences(QWidget):
    savePreferences = pyqtSignal()


INTERFACE_SETTINGS = (
    "SHOW_PROJECT_EXPLORER",
    "SHOW_SYMBOLS_LIST",
    "SHOW_WEB_INSPECTOR",
    "SHOW_ERRORS_LIST",
    "SHOW_MIGRATION_LIST",
)

INTERFACE_KEYS = {
    "SHOW_PROJECT_EXPLORER": "showProjectExplorer",
    "SHOW_SYMBOLS_LIST": "showSymbolsList",
    "SHOW_WEB_INSPECTOR": "showWebInspector",
    "SHOW_ERRORS_LIST": "showErrorsList",
    "SHOW_MIGRATION_LIST": "showMigrationList",
}


def test_interface_save_persiste_los_cinco_checkboxes(
        qtbot, monkeypatch, tmp_path):
    ini = tmp_path / "ninja_settings.ini"
    monkeypatch.setattr(
        preferences_interface.IDE, "ninja_settings",
        classmethod(lambda cls: nsettings.NSettings(str(ini))))

    page = preferences_interface.Interface(_FakePreferences())
    qtbot.addWidget(page)
    page._checkProjectExplorer.setChecked(False)
    page._checkSymbols.setChecked(False)
    page._checkWebInspetor.setChecked(True)
    page._checkFileErrors.setChecked(False)
    page._checkMigrationTips.setChecked(False)
    page.save()

    stored = QSettings(str(ini), QSettings.Format.IniFormat)
    for name in INTERFACE_SETTINGS:
        expected = name in ("SHOW_WEB_INSPECTOR",)
        key = f"ide/interface/{INTERFACE_KEYS[name]}"
        assert stored.value(key, not expected, type=bool) is expected, key


def test_load_settings_carga_preferencias_de_interfaz(
        tmp_path, monkeypatch):
    ini = tmp_path / "ninja_settings.ini"
    monkeypatch.setattr(resources, "SETTINGS_PATH", str(ini))
    monkeypatch.setattr(resources, "DATA_SETTINGS_PATH",
                        str(tmp_path / "data_settings.ini"))
    stored = QSettings(str(ini), QSettings.Format.IniFormat)
    for name in INTERFACE_SETTINGS:
        key = f"ide/interface/{INTERFACE_KEYS[name]}"
        stored.setValue(key, name == "SHOW_WEB_INSPECTOR")
    stored.sync()

    # load_settings() muta los globales; monkeypatch los restaura al final.
    for name in INTERFACE_SETTINGS:
        monkeypatch.setattr(settings, name, getattr(settings, name))

    settings.load_settings()

    for name in INTERFACE_SETTINGS:
        expected = name == "SHOW_WEB_INSPECTOR"
        assert getattr(settings, name) is expected, name

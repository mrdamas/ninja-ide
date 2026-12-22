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

"""Persistencia de Preferencias → Editor → Behavior.

Regresión: la página guardaba ``REMOVE_TRAILING_SPACES``,
``ADD_NEW_LINE_AT_EOF``, ``HIDE_MOUSE_CURSOR`` y
``SCROLL_WHEEL_ZOMMING`` bajo ``editor/behavior/...`` pero
``load_settings()`` tenía esas cuatro cargas comentadas, así que todo
volvía a ``True`` al reiniciar.
"""

from PyQt6.QtCore import QSettings, pyqtSignal
from PyQt6.QtWidgets import QWidget

from ninja_ide import resources
from ninja_ide.core import nsettings
from ninja_ide.core import settings
from ninja_ide.gui.dialogs.preferences import preferences_editor_behavior


class _FakePreferences(QWidget):
    savePreferences = pyqtSignal()


BEHAVIOR_SETTINGS = {
    "REMOVE_TRAILING_SPACES": "removeTrailingSpaces",
    "ADD_NEW_LINE_AT_EOF": "addNewLineAtEnd",
    "HIDE_MOUSE_CURSOR": "hideMouseCursor",
    "SCROLL_WHEEL_ZOMMING": "scrollWheelZomming",
}


def test_behavior_save_persiste_y_refleja_en_controles(
        qtbot, monkeypatch, tmp_path):
    ini = tmp_path / "ninja_settings.ini"

    def _new_settings():
        return nsettings.NSettings(str(ini))

    monkeypatch.setattr(
        preferences_editor_behavior.IDE, "ninja_settings",
        classmethod(lambda cls: _new_settings()))
    monkeypatch.setattr(
        preferences_editor_behavior.IDE, "editor_settings",
        classmethod(lambda cls: _new_settings()))
    for name in BEHAVIOR_SETTINGS:
        monkeypatch.setattr(settings, name, getattr(settings, name))

    page = preferences_editor_behavior.Behavior(_FakePreferences())
    qtbot.addWidget(page)
    page._check_remove_spaces.setChecked(False)
    page._check_add_new_line.setChecked(False)
    page._check_hide_cursor.setChecked(False)
    page._check_scroll_wheel.setChecked(False)
    page._save()

    stored = QSettings(str(ini), QSettings.Format.IniFormat)
    for name, key in BEHAVIOR_SETTINGS.items():
        assert getattr(settings, name) is False, name
        assert stored.value(
            f"editor/behavior/{key}", True, type=bool) is False, key

    reopened = preferences_editor_behavior.Behavior(_FakePreferences())
    qtbot.addWidget(reopened)
    assert reopened._check_remove_spaces.isChecked() is False
    assert reopened._check_add_new_line.isChecked() is False
    assert reopened._check_hide_cursor.isChecked() is False
    assert reopened._check_scroll_wheel.isChecked() is False


def test_load_settings_carga_editor_behavior(tmp_path, monkeypatch):
    ini = tmp_path / "ninja_settings.ini"
    monkeypatch.setattr(resources, "SETTINGS_PATH", str(ini))
    monkeypatch.setattr(resources, "DATA_SETTINGS_PATH",
                        str(tmp_path / "data_settings.ini"))
    stored = QSettings(str(ini), QSettings.Format.IniFormat)
    for key in BEHAVIOR_SETTINGS.values():
        stored.setValue(f"editor/behavior/{key}", False)
    stored.sync()

    for name in BEHAVIOR_SETTINGS:
        monkeypatch.setattr(settings, name, getattr(settings, name))

    settings.load_settings()

    for name in BEHAVIOR_SETTINGS:
        assert getattr(settings, name) is False, name

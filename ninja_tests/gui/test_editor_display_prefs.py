# -*- coding: utf-8 -*-
#
# This file is part of NINJA-IDE (http://ninja-ide.org).
#
# NINJA-IDE is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# NINJA-IDE is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with NINJA-IDE.  If not, see <http://www.gnu.org/licenses/>.

"""Preferencias de visualización del editor.

Regresiones:
- ``NEditor.__init__`` llamaba ``allow_word_wrap(False)`` ignorando
  ``settings.ALLOW_WORD_WRAP``, así que el ajuste "Enable text wrapping"
  no se aplicaba a los editores nuevos ni al arrancar.
- Preferencias → Display actualizaba ``SHOW_INDENTATION_GUIDES`` pero el
  ``setValue("show_indentation_guides", ...)`` estaba comentado, por lo
  que la guía de indentación no se persistía.
"""

from unittest.mock import Mock

import pytest

from PyQt6.QtCore import QSettings, pyqtSignal
from PyQt6.QtGui import QTextDocument
from PyQt6.QtWidgets import QPlainTextEdit, QWidget

from ninja_ide.core import nsettings
from ninja_ide.core import settings
from ninja_ide.gui.dialogs.preferences import preferences_editor_display
from ninja_ide.gui.editor import editor as editor_mod


class _FakePreferences(QWidget):
    savePreferences = pyqtSignal()


class _FakeBookmarks(QWidget):
    dataChanged = pyqtSignal()

    def bookmarks(self, fname):
        return []


class _FakeSyntaxRegistry:

    def get_syntax_for(self, language):
        return None

    def register_syntax(self, language, syntax):
        pass


def test_display_save_persiste_word_wrap_y_guias_de_sangria(
        qtbot, monkeypatch, tmp_path):
    ini = tmp_path / "ninja_settings.ini"
    monkeypatch.setattr(
        preferences_editor_display.IDE, "editor_settings",
        classmethod(lambda cls: nsettings.NSettings(str(ini))))
    monkeypatch.setattr(
        preferences_editor_display.IDE, "get_service",
        classmethod(lambda cls, name: None))
    monkeypatch.setattr(settings, "SHOW_INDENTATION_GUIDES", False)
    monkeypatch.setattr(settings, "ALLOW_WORD_WRAP", False)

    page = preferences_editor_display.EditorDisplay(_FakePreferences())
    qtbot.addWidget(page)
    page._check_indentation_guides.setChecked(True)
    page._check_text_wrapping.setChecked(True)
    page._save()

    assert settings.SHOW_INDENTATION_GUIDES is True
    assert settings.ALLOW_WORD_WRAP is True
    stored = QSettings(str(ini), QSettings.Format.IniFormat)
    assert stored.value(
        "editor/display/show_indentation_guides", False, type=bool) is True
    assert stored.value(
        "editor/display/allow_word_wrap", False, type=bool) is True


@pytest.mark.parametrize(
    "enabled, expected",
    [
        (True, QPlainTextEdit.LineWrapMode.WidgetWidth),
        (False, QPlainTextEdit.LineWrapMode.NoWrap),
    ],
)
def test_neditor_nuevo_respeta_allow_word_wrap(
        qtbot, monkeypatch, enabled, expected):
    monkeypatch.setattr(settings, "ALLOW_WORD_WRAP", enabled)
    services = {
        "bookmarks": _FakeBookmarks(),
        "syntax_registry": _FakeSyntaxRegistry(),
    }
    monkeypatch.setattr(
        editor_mod.IDE, "get_service",
        classmethod(lambda cls, name: services.get(name)))
    editable = Mock()
    editable.document = QTextDocument()
    editable.language.return_value = None

    neditor = editor_mod.create_editor(editable)
    qtbot.addWidget(neditor)

    assert neditor.lineWrapMode() == expected

# -*- coding: utf-8 -*-
#
# This file is part of NINJA-IDE (http://ninja-ide.org).
#
# NINJA-IDE is free software; you can redistribute it and/or modify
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
# along with NINJA-IDE; If not, see <http://www.gnu.org/licenses/>.

"""Atajos Ctrl+F3 / Shift+F3 para Buscar siguiente / anterior.

Regresión: ``actions.ACTIONS_STATUS_SEARCH`` existía pero ``SearchWidget``
no implementaba ``install()``, así que los atajos ``find-next`` y
``find-previous`` nunca se registraban (el original los instalaba en
``SearchWidget.install``).
"""

import re

from PyQt6.QtCore import QObject
from PyQt6.QtCore import Qt

from ninja_ide import resources
from ninja_ide.gui import status_bar
from ninja_ide.gui.editor.base import CodeEditor


class _FakeIDE(QObject):

    def __init__(self):
        super().__init__()
        self.shortcuts = {}
        self.messages = []

    def register_shortcut(self, name, shortcut, action=None):
        self.shortcuts[name] = shortcut

    def show_message(self, message):
        self.messages.append(message)


class _FakeMainContainer:

    def __init__(self, editor):
        self.editor = editor

    def get_current_editor(self):
        return self.editor


class _SearchEditor(CodeEditor):

    def __init__(self):
        super().__init__()
        self.cleared = 0

    def clear_found_results(self):
        self.cleared += 1

    def highlight_found_results(self, text, cs=False, wo=False):
        index, matches = self._get_find_index_results(text, cs, wo)
        return index, len(matches)

    def _get_find_index_results(self, expr, cs, wo):
        flags = 0 if cs else re.IGNORECASE
        pattern = re.escape(expr)
        if wo:
            pattern = r"\b" + pattern + r"\b"
        matches = [
            (match.start(), match.end())
            for match in re.finditer(pattern, self.text, flags)
        ]
        return (1 if matches else 0), matches


def _make_widget(qtbot, monkeypatch):
    ide = _FakeIDE()
    editor = _SearchEditor()
    editor.text = "needle one needle two needle"
    main = _FakeMainContainer(editor)
    monkeypatch.setattr(
        status_bar.IDE, "get_service",
        lambda name: {"ide": ide, "main_container": main}.get(name))
    monkeypatch.setattr(
        status_bar.IDE, "register_service", lambda *a, **k: None)
    widget = status_bar.SearchWidget()
    qtbot.addWidget(widget)
    return widget, editor, ide


def test_install_registra_atajos_find_next_y_find_previous(
        qtbot, monkeypatch):
    widget, _editor, ide = _make_widget(qtbot, monkeypatch)
    widget.install()

    assert set(ide.shortcuts) == {"find-next", "find-previous"}
    for name in ("find-next", "find-previous"):
        shortcut = ide.shortcuts[name]
        assert shortcut.key() == resources.get_shortcut(name)
        assert shortcut.context() == Qt.ShortcutContext.ApplicationShortcut


def test_atajos_avanzan_y_retroceden_por_las_coincidencias(
        qtbot, monkeypatch):
    widget, editor, ide = _make_widget(qtbot, monkeypatch)
    widget.install()
    widget._line_search.setText("needle")
    cursor = editor.textCursor()
    assert (cursor.selectionStart(), cursor.selectionEnd()) == (0, 6)

    ide.shortcuts["find-next"].activated.emit()
    cursor = editor.textCursor()
    assert (cursor.selectionStart(), cursor.selectionEnd()) == (11, 17)

    ide.shortcuts["find-previous"].activated.emit()
    cursor = editor.textCursor()
    assert (cursor.selectionStart(), cursor.selectionEnd()) == (0, 6)

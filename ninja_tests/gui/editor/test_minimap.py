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

"""Minimapa del editor: colores por tipo de línea, mapeo clic→línea y
margen derecho del side widget manager."""

import pytest

from ninja_ide.gui.editor import base
from ninja_ide.gui.editor import minimap
from ninja_ide.gui.editor.side_area.manager import SideWidgetManager


def test_block_color_segun_tipo():
    assert minimap.block_color("") == minimap.BACKGROUND
    assert minimap.block_color("   ") == minimap.BACKGROUND
    assert minimap.block_color("# comentario") == minimap.COMMENT_COLOR
    assert minimap.block_color("    # indentado") == minimap.COMMENT_COLOR
    assert minimap.block_color('"""docstring"""') == minimap.STRING_COLOR
    assert minimap.block_color("'texto'") == minimap.STRING_COLOR
    assert minimap.block_color("def f():") == minimap.KEYWORD_COLOR
    assert minimap.block_color("class A:") == minimap.KEYWORD_COLOR
    assert minimap.block_color("import os") == minimap.KEYWORD_COLOR
    assert minimap.block_color("@decorador") == minimap.KEYWORD_COLOR
    assert minimap.block_color("x = 1") == minimap.DEFAULT_COLOR


@pytest.fixture
def editor_with_minimap(qtbot):
    editor = base.BaseTextEditor()
    qtbot.addWidget(editor)
    editor.setPlainText("\n".join("línea %d" % i for i in range(100)))
    manager = SideWidgetManager(editor)
    editor.side_widgets = manager
    widget = manager.add_right(minimap.MiniMap)
    editor.resize(600, 300)
    editor.show()
    widget.setVisible(True)
    qtbot.addWidget(widget)
    return editor, manager, widget


def test_margen_derecho_sigue_la_visibilidad(editor_with_minimap):
    editor, _manager, widget = editor_with_minimap
    assert editor.viewportMargins().right() == minimap.WIDTH

    widget.setVisible(False)
    assert editor.viewportMargins().right() == 0

    widget.setVisible(True)
    assert editor.viewportMargins().right() == minimap.WIDTH


def test_mapeo_click_a_linea(editor_with_minimap):
    _editor, _manager, widget = editor_with_minimap
    widget.resize(minimap.WIDTH, 300)
    # 100 bloques en 300 px → 3 px por bloque
    assert widget._pixels_per_block() == pytest.approx(3.0)
    assert widget._block_at_y(0) == 0
    assert widget._block_at_y(150) == 50
    assert widget._block_at_y(10000) == 99  # se acota al final


def test_jump_mueve_el_cursor(editor_with_minimap):
    editor, _manager, widget = editor_with_minimap
    widget.resize(minimap.WIDTH, 300)
    widget._jump(150)
    assert editor.textCursor().blockNumber() == 50


def test_manager_get_y_len_con_ambos_lados(editor_with_minimap):
    editor, manager, widget = editor_with_minimap
    assert manager.get("MiniMap") is widget
    assert len(manager) == 1

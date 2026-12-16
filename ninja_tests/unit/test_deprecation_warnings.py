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

"""Regresion de los avisos DeprecationWarning de la oleada 4.

- ast.Str / ast.Num: introspection.py debe resolver literales con
  ast.Constant + isinstance (sin tocar los nodos deprecados).
- sre_constants: editor.py debe usar re.error (la misma clase).
"""

import ast
import importlib
import warnings

from ninja_ide.tools import introspection
from ninja_ide.gui.editor import editor


def _value_node(expr):
    """Nodo de valor de una asignacion 'x = <expr>'."""
    module = ast.parse('x = ' + expr)
    return module.body[0].value


def test_map_type_of_literales_modernos():
    assert introspection._map_type_of(_value_node("'texto'")) == 'str'
    assert introspection._map_type_of(_value_node('42')) == 'int'
    # comportamiento historico: ast.Num cubria int, float y complex -> 'int'
    assert introspection._map_type_of(_value_node('3.14')) == 'int'
    assert introspection._map_type_of(_value_node('[1, 2]')) == 'list'
    assert introspection._map_type_of(_value_node('(1, 2)')) == 'tuple'
    assert introspection._map_type_of(_value_node('{}')) == 'dict'
    assert introspection._map_type_of(_value_node('llamada()')) == 'function()'


def test_map_type_of_lo_no_mapeado():
    # bool/None/bytes no eran ast.Str ni ast.Num: siguen sin mapear
    # (el llamador los resuelve como 'object')
    assert introspection._map_type_of(_value_node('True')) is None
    assert introspection._map_type_of(_value_node('None')) is None
    assert introspection._map_type_of(_value_node("b'bytes'")) is None


def test_introspection_sin_ast_deprecado():
    with warnings.catch_warnings():
        warnings.simplefilter('error', DeprecationWarning)
        importlib.reload(introspection)


def test_editor_sin_sre_constants():
    with warnings.catch_warnings():
        warnings.simplefilter('error', DeprecationWarning)
        importlib.reload(editor)
    assert 'sre_constants' not in editor.__dict__

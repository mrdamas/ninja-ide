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

"""Cada clave ``theme.X`` referenciada por los QML debe existir en TODOS
los temas empaquetados.

Regresión: los 4 temas no traían las claves Completer* (del
autocompletado) y el QML avisaba «Unable to assign [undefined] to
QColor» con colores por defecto rotos en los temas claros."""

import json
import os
import re

from ninja_ide import resources


def _qml_files():
    folder = os.path.join(resources.PRJ_PATH, "gui", "qml")
    return [os.path.join(folder, name)
            for name in os.listdir(folder) if name.endswith(".qml")]


def _theme_files():
    return [os.path.join(resources.NINJA_THEMES, name)
            for name in os.listdir(resources.NINJA_THEMES)
            if name.endswith(".ninjatheme")]


def test_cada_tema_tiene_todas_las_claves_qml():
    referenced = set()
    for path in _qml_files():
        with open(path, encoding="utf-8") as handle:
            referenced |= set(re.findall(r"theme\.(\w+)", handle.read()))
    assert referenced, "no se encontraron referencias theme.* en el QML"

    themes = _theme_files()
    assert themes, "no hay temas empaquetados"

    for theme_path in themes:
        with open(theme_path, encoding="utf-8") as handle:
            theme = json.load(handle)
        missing = sorted(referenced - set(theme.get("qml", {}).keys()))
        assert not missing, "%s no define: %s" % (
            os.path.basename(theme_path), missing)


def test_los_temas_son_json_valido_con_secciones_esperadas():
    for theme_path in _theme_files():
        with open(theme_path, encoding="utf-8") as handle:
            theme = json.load(handle)
        for section in ("name", "stylesheet", "palette", "qml"):
            assert section in theme, "%s sin sección %s" % (
                os.path.basename(theme_path), section)

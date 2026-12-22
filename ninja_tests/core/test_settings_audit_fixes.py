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

"""Regresiones de settings detectadas en la auditoría.

- ``HIGHLIGHT_CURRENT_LINE`` se leía con la clave camelCase
  ``editor/display/highlightCurrentLine`` mientras la página Display
  escribe ``editor/display/highlight_current_line``: el ajuste nunca
  persistía.
- ``MIN_OPACITY`` se usaba en ``IDE.wheelEvent`` pero no existía:
  Shift+rueda hacia abajo lanzaba AttributeError.
"""

from PyQt6.QtCore import QSettings

from ninja_ide import resources
from ninja_ide.core import settings


def test_min_opacity_existe_y_es_menor_que_max():
    assert hasattr(settings, "MIN_OPACITY")
    assert 0 < settings.MIN_OPACITY < settings.MAX_OPACITY


def test_highlight_current_line_se_carga_desde_clave_snake_case(
        tmp_path, monkeypatch):
    ini = tmp_path / "ninja_settings.ini"
    monkeypatch.setattr(resources, "SETTINGS_PATH", str(ini))
    monkeypatch.setattr(resources, "DATA_SETTINGS_PATH",
                        str(tmp_path / "data_settings.ini"))

    qsettings = QSettings(str(ini), QSettings.Format.IniFormat)
    qsettings.setValue("editor/display/highlight_current_line", False)

    original = settings.HIGHLIGHT_CURRENT_LINE
    try:
        settings.load_settings()
        assert settings.HIGHLIGHT_CURRENT_LINE is False
    finally:
        monkeypatch.setattr(settings, "HIGHLIGHT_CURRENT_LINE", original)

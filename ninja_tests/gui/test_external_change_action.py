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

"""La acción ante una modificación externa respeta la preferencia
General → «On external modification» (0 = ask, 1 = reload, 2 = ignore).

Antes el IDE preguntaba siempre, sin importar lo que dijera la
preferencia. Además, jamás se recarga en automático encima de cambios
sin guardar del editor."""

from ninja_ide.gui.main_panel import combo_editor


def test_ask_siempre_pregunta_con_modo_0():
    assert combo_editor._external_change_action(False, 0) == "ask"
    assert combo_editor._external_change_action(True, 0) == "ask"


def test_reload_recarga_solo_sin_cambios_del_editor():
    assert combo_editor._external_change_action(False, 1) == "reload"
    # Con cambios sin guardar, recargar en automático los perdería: preguntar.
    assert combo_editor._external_change_action(True, 1) == "ask"


def test_ignore_no_toca_nada_en_modo_2():
    assert combo_editor._external_change_action(False, 2) == "ignore"
    assert combo_editor._external_change_action(True, 2) == "ignore"


def test_modo_desconocido_pregunta_por_seguridad():
    assert combo_editor._external_change_action(False, 99) == "ask"

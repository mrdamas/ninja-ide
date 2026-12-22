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

"""Ctrl+rueda sobre la salida de ejecución debe hacer zoom sin TypeError.

Regresión: ``OutputWidget.wheelEvent`` pasaba ``angleDelta()/120`` (float)
a ``QPlainTextEdit.zoomIn``, que exige int en PyQt6.
"""

from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QWheelEvent

from ninja_ide.gui.tools_dock import run_widget


def _wheel(angle_y, modifiers=Qt.KeyboardModifier.ControlModifier):
    return QWheelEvent(
        QPointF(10, 10), QPointF(10, 10),
        QPoint(0, 0), QPoint(0, angle_y),
        Qt.MouseButton.NoButton, modifiers,
        Qt.ScrollPhase.NoScrollPhase, False)


def test_ctrl_rueda_arriba_hace_zoom(qtbot):
    output = run_widget.OutputWidget(None)
    qtbot.addWidget(output)
    initial = output.font().pointSize()
    output.wheelEvent(_wheel(120))
    assert output.font().pointSize() == initial + 1


def test_ctrl_rueda_abajo_reduce_sin_bajar_de_1(qtbot):
    output = run_widget.OutputWidget(None)
    qtbot.addWidget(output)
    initial = output.font().pointSize()
    output.wheelEvent(_wheel(-120))
    assert output.font().pointSize() == initial - 1

    font = output.font()
    font.setPointSize(1)
    output.setFont(font)
    output.wheelEvent(_wheel(-120))
    assert output.font().pointSize() == 1

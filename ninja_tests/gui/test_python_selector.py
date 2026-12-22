# -*- coding: utf-8 -*-
#
# This file is part of NINJA-IDE (http://ninja-ide.org).
#
# NINJA-IDE is free software: you can redistribute it and/or modify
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

"""El selector de Python no debe reventar si QML no carga o no hay
intérpretes todavía.

Regresión: ``rootObject()`` devolvía None cuando PythonChooser.qml fallaba
y el constructor hacía ``None.pythonSelected.connect(...)``; ``add_model``
desreferenciaba ``locator.current.display_name`` con current None.
"""

from PyQt6.QtGui import QHideEvent
from PyQt6.QtWidgets import QPushButton

from ninja_ide.core import interpreter_service
from ninja_ide.gui.tools_dock import python_selector


def test_selector_sin_root_qml_no_revienta(qtbot, monkeypatch):
    monkeypatch.setattr(
        python_selector.QQuickWidget, "rootObject", lambda self: None)
    monkeypatch.setattr(
        python_selector.IDE, "get_service", lambda name: None)
    btn = QPushButton("selector")
    selector = python_selector.PythonSelector(btn)
    qtbot.addWidget(selector)

    assert selector._root is None
    selector.hideEvent(QHideEvent())
    selector.add_model([])
    assert not btn.isEnabled()


def test_add_model_sin_current_usa_el_primero(qtbot, monkeypatch):
    btn = QPushButton("selector")
    selector = python_selector.PythonSelector(btn)
    qtbot.addWidget(selector)

    interpreter = interpreter_service.Interpreter("/usr/bin/python3")
    interpreter.version = (3, 12, 1, "final")

    class _Service:
        current = None

    monkeypatch.setattr(
        python_selector.IDE, "get_service", lambda name: _Service())
    selector.add_model([interpreter])
    assert btn.isEnabled()
    assert btn.text() == interpreter.display_name
    assert btn.toolTip() == interpreter.path


def test_add_model_vacio_deshabilita_boton(qtbot, monkeypatch):
    btn = QPushButton("selector")
    selector = python_selector.PythonSelector(btn)
    qtbot.addWidget(selector)

    class _Service:
        current = None

    monkeypatch.setattr(
        python_selector.IDE, "get_service", lambda name: _Service())
    selector.add_model([])
    assert not btn.isEnabled()

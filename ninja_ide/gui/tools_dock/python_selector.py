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

from PyQt6.QtWidgets import QWidget
from PyQt6.QtWidgets import QVBoxLayout

from PyQt6.QtQuickWidgets import QQuickWidget

from PyQt6.QtCore import Qt
from PyQt6.QtCore import QPoint

from ninja_ide.tools.logger import NinjaLogger
from ninja_ide.tools import ui_tools
from ninja_ide.gui.ide import IDE

logger = NinjaLogger(__name__)


class PythonSelector(QWidget):

    def __init__(self, btn, parent=None):
        super().__init__(parent, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Popup)
        self.btn_selector = btn
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        box = QVBoxLayout(self)
        self.view = QQuickWidget()
        self.view.setClearColor(Qt.GlobalColor.transparent)
        self.setFixedWidth(400)
        self.setFixedHeight(200)
        self.view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.view.setSource(ui_tools.get_qml_resource("PythonChooser.qml"))

        self._root = self.view.rootObject()
        box.addWidget(self.view)

        self._model = []
        if self._root is not None:
            self._root.pythonSelected.connect(self.set_python_interpreter)
        else:
            logger.warning(
                "No se pudo cargar PythonChooser.qml; el selector de Python "
                "quedará vacío")

    def setVisible(self, visible):
        super().setVisible(visible)
        self.btn_selector.setChecked(visible)

    def showEvent(self, event):
        ide = IDE.get_service("ide")
        move_to = ide.mapToGlobal(QPoint(0, 0))
        move_to -= QPoint(
            -ide.width() + self.width() - 5,
            -ide.height() + self.height() + 20)
        self.move(move_to)
        if self._root is not None:
            self._root.setModel(self._model)
        super().showEvent(event)

    def set_python_interpreter(self, path):
        ide = IDE.get_service("ide")
        if ide is None:
            return
        ide.set_interpreter(path)
        obj = ide.get_interpreter(path)
        service = IDE.get_service("interpreter")
        if obj is None and service is not None:
            obj = service.current
        if obj is None:
            return

        self.btn_selector.setText(obj.display_name)
        self.btn_selector.setToolTip(obj.path)

    def add_model(self, interpreters):
        self._model.clear()
        model = []
        for interpreter in interpreters:
            model.append([
                interpreter.display_name,
                interpreter.path,
                interpreter.exec_path
            ])
        self._model = model
        locator = IDE.get_service("interpreter")
        current = locator.current if locator is not None else None
        if current is None and interpreters:
            current = interpreters[0]
        if current is None:
            self.btn_selector.setEnabled(False)
            return
        self.btn_selector.setText(current.display_name)
        self.btn_selector.setToolTip(current.path)
        self.btn_selector.setEnabled(True)

    def hideEvent(self, event):
        super().hideEvent(event)
        if self._root is not None:
            self._root.clearModel()

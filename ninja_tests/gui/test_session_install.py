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

"""Las sesiones nombradas guardadas deben cargarse al arrancar el IDE.

Regresión: IDE creaba el SessionsManager pero nunca llamaba a install(),
así que el diálogo arrancaba vacío aunque hubiera sesiones en disco.
"""

from PyQt6.QtCore import QSettings
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget

from ninja_ide.gui.dialogs import session_manager


class _FakeIde(QWidget):
    goingDown = pyqtSignal()

    def __init__(self, data_settings):
        super().__init__()
        self._data_settings = data_settings

    def data_settings(self):
        return self._data_settings

    def change_window_title(self):
        pass


def test_install_carga_las_sesiones_guardadas(tmp_path):
    ini = tmp_path / "data_settings.ini"
    data_settings = QSettings(str(ini), QSettings.Format.IniFormat)
    data_settings.setValue("ide/sessions", {
        "mi-sesion": ([["/tmp/a.py", (0, 0), 0]], ["/tmp/proy"]),
    })

    ide = _FakeIde(data_settings)
    manager = session_manager.SessionsManager(ide)
    manager.install()

    assert manager._manager.get_session("mi-sesion") is not None
    assert manager._manager.sessions["mi-sesion"][0][0][0] == "/tmp/a.py"


def test_sin_sesiones_guardadas_instala_vacio(tmp_path):
    ini = tmp_path / "data_settings.ini"
    data_settings = QSettings(str(ini), QSettings.Format.IniFormat)

    ide = _FakeIde(data_settings)
    manager = session_manager.SessionsManager(ide)
    manager.install()

    assert len(manager._manager.sessions) == 0

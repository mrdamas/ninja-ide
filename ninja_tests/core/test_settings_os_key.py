# -*- coding: utf-8 -*-
#
# This file is part of NINJA-IDE (http://ninja-ide.org).
#
# NINJA-IDE is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# any later version.
#
# NINJA-IDE is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with NINJA-IDE; If not, see <http://www.gnu.org/licenses/>.

"""OS_KEY debe componerse sin PyQt6 roto en la rama darwin.

En PyQt6, QKeySequence(Qt.Modifier.CTRL) lanza TypeError, asi que la rama
darwin de settings.py no puede usar QKeySequence. Estos tests ejecutan el
codigo real de settings.py con sys.platform parcheado para verificar cada
rama sin importar el SO donde corra la suite.
"""

import sys

from ninja_ide.core import settings

SETTINGS_SOURCE = settings.__file__


def _exec_settings_for(platform, monkeypatch):
    """Ejecuta el cuerpo de settings.py como si corriera en 'platform'."""
    monkeypatch.setattr(sys, "platform", platform)
    namespace = {
        "__name__": "ninja_ide.core.settings_platform_probe",
        "__file__": SETTINGS_SOURCE,
    }
    with open(SETTINGS_SOURCE, encoding="utf-8") as handle:
        source = handle.read()
    exec(compile(source, SETTINGS_SOURCE, "exec"), namespace)
    return namespace


def test_os_key_for_labels():
    assert settings.os_key_for("darwin") == "Cmd"
    assert settings.os_key_for("win32") == "Ctrl"
    assert settings.os_key_for("linux") == "Ctrl"


def test_darwin_branch_uses_cmd(monkeypatch):
    namespace = _exec_settings_for("darwin", monkeypatch)
    assert namespace["IS_MAC_OS"] is True
    assert namespace["IS_WINDOWS"] is False
    assert namespace["OS_KEY"] == "Cmd"


def test_windows_branch_uses_ctrl(monkeypatch):
    namespace = _exec_settings_for("win32", monkeypatch)
    assert namespace["IS_WINDOWS"] is True
    assert namespace["IS_MAC_OS"] is False
    assert namespace["OS_KEY"] == "Ctrl"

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

"""CONFIRM_EXIT debe leerse de ide/confirmExit (la clave que escribe la
página General de Preferencias). Antes la carga estaba comentada y el
checkbox «Confirm Exit» no tenía efecto alguno al salir del IDE."""

from PyQt6.QtCore import QSettings

from ninja_ide import resources
from ninja_ide.core import settings


def test_confirm_exit_se_carga_desde_ide_confirmExit(tmp_path, monkeypatch):
    ini = tmp_path / "ninja_settings.ini"
    monkeypatch.setattr(resources, "SETTINGS_PATH", str(ini))
    monkeypatch.setattr(resources, "DATA_SETTINGS_PATH",
                        str(tmp_path / "data_settings.ini"))

    qsettings = QSettings(str(ini), QSettings.Format.IniFormat)
    qsettings.setValue("ide/confirmExit", False)

    original = settings.CONFIRM_EXIT
    try:
        settings.load_settings()
        assert settings.CONFIRM_EXIT is False
    finally:
        monkeypatch.setattr(settings, "CONFIRM_EXIT", original)


def test_confirm_exit_por_defecto_verdadero(tmp_path, monkeypatch):
    ini = tmp_path / "ninja_settings.ini"
    monkeypatch.setattr(resources, "SETTINGS_PATH", str(ini))
    monkeypatch.setattr(resources, "DATA_SETTINGS_PATH",
                        str(tmp_path / "data_settings.ini"))

    original = settings.CONFIRM_EXIT
    try:
        settings.load_settings()
        assert settings.CONFIRM_EXIT is True
    finally:
        monkeypatch.setattr(settings, "CONFIRM_EXIT", original)

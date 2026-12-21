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

"""El selector de Python debe encontrar intérpretes.

Regresión: refresh() reutiliza el locator y arrancaba el escaneo con el
_cancel que dejaba shutdown() — los bucles rompían al instante y el
selector quedaba en 0 intérpretes para siempre.
"""

from ninja_ide.core import interpreter_service as svc


def test_reset_limpia_cancel_despues_de_shutdown():
    locator = svc._IntepreterLocator()
    locator.cancel()
    assert locator._cancel is True
    locator.reset()
    assert locator._cancel is False


def test_pyregex_linux_matchea_python3_y_python312(monkeypatch):
    # Compila la rama linux del módulo explícitamente: el test debe pasar
    # igual corriendo la suite en Windows (donde svc._PYREGEX es el patrón
    # .exe). El runner de Windows de CI detectó esta regresión.
    import sys

    source_path = svc.__file__
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(svc.settings, "IS_WINDOWS", False)
    namespace = {
        "__name__": "ninja_ide.core.interpreter_service_linux_probe",
        "__file__": source_path,
    }
    with open(source_path, encoding="utf-8") as handle:
        source = handle.read()
    exec(compile(source, source_path, "exec"), namespace)
    pattern = namespace["_PYREGEX"]
    assert pattern.match("python3")
    assert pattern.match("python3.12")
    assert not pattern.match("python3.12.exe")
    assert not pattern.match("python3-config")


def test_pyregex_windows_sin_barra_inicial(monkeypatch):
    # Regresión: el patrón original traía una '/' inicial de JavaScript
    # (/^python.../) y nunca matcheaba en Windows.
    import sys

    source_path = svc.__file__
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(svc.settings, "IS_WINDOWS", True)
    namespace = {
        "__name__": "ninja_ide.core.interpreter_service_win_probe",
        "__file__": source_path,
    }
    with open(source_path, encoding="utf-8") as handle:
        source = handle.read()
    exec(compile(source, source_path, "exec"), namespace)
    pattern = namespace["_PYREGEX"]
    assert pattern.match("python.exe")
    assert pattern.match("python3.exe")
    assert pattern.match("python3.12.exe")
    assert not pattern.match("python.exe.bak")
    assert not pattern.match("python3-config")


def test_refresh_llama_reset_antes_de_escanear(monkeypatch):
    service = svc.InterpreterService()
    calls = []
    monkeypatch.setattr(
        svc._IntepreterLocator, "load_suggestions", lambda self: None)
    monkeypatch.setattr(
        svc._IntepreterLocator, "reset",
        lambda self: calls.append("reset"))
    try:
        service.refresh()
        assert calls == ["reset"]
    finally:
        service.shutdown()

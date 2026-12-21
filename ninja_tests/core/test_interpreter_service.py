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

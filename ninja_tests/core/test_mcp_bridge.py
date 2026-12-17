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

"""Pruebas del puente MCP del IDE (BridgeServer con ejecutor falso)."""

import json
import socket
import threading

from ninja_ide.core import mcp_bridge


class FakeDispatcher:
    """Duck-type de Dispatcher: ejecuta en el mismo hilo."""

    KNOWN = ("ide_status", "list_editors", "create_project", "open_file",
             "type_text", "read_file", "save_file", "run_file")

    def __init__(self):
        self.calls = []

    def submit(self, method, params, timeout=mcp_bridge.CALL_TIMEOUT):
        self.calls.append((method, params))
        if method == "boom":
            raise RuntimeError("exploto")
        if method not in self.KNOWN:
            raise ValueError("método desconocido: %s" % method)
        return {"method": method, "params": params}


def _start_server(tmp_path, token="secreto"):
    dispatcher = FakeDispatcher()
    server = mcp_bridge.BridgeServer(dispatcher, port=0, token=token)
    server._write_token_file = lambda: None  # no tocar el home en pruebas
    server.start()
    return server, dispatcher


def _request(server, payload):
    with socket.create_connection(("127.0.0.1", server.port),
                                  timeout=5) as sock:
        sock.sendall(json.dumps(payload).encode("utf-8") + b"\n")
        buffer = b""
        while b"\n" not in buffer:
            data = sock.recv(65536)
            if not data:
                break
            buffer += data
    return json.loads(buffer.split(b"\n", 1)[0])


def test_respuesta_ok(tmp_path):
    server, dispatcher = _start_server(tmp_path)
    try:
        response = _request(server, {"id": 1, "token": "secreto",
                                     "method": "ide_status", "params": {}})
        assert response["ok"] is True
        assert response["id"] == 1
        assert response["result"]["method"] == "ide_status"
        assert dispatcher.calls == [("ide_status", {})]
    finally:
        server.stop()


def test_token_incorrecto_rechazado(tmp_path):
    server, _dispatcher = _start_server(tmp_path)
    try:
        response = _request(server, {"id": 2, "token": "malo",
                                     "method": "ide_status", "params": {}})
        assert response["ok"] is False
        assert "token" in response["error"]
    finally:
        server.stop()


def test_error_del_ejecutor_viaja_en_respuesta(tmp_path):
    server, _dispatcher = _start_server(tmp_path)
    try:
        response = _request(server, {"id": 3, "token": "secreto",
                                     "method": "boom", "params": {}})
        assert response["ok"] is False
        assert "exploto" in response["error"]
    finally:
        server.stop()


def test_metodo_desconocido(tmp_path):
    server, _dispatcher = _start_server(tmp_path)
    try:
        response = _request(server, {"id": 4, "token": "secreto",
                                     "method": "no_existe", "params": {}})
        assert response["ok"] is False
        assert "desconocido" in response["error"]
    finally:
        server.stop()


def test_ide_executor_rechaza_metodo_desconocido():
    executor = mcp_bridge.IdeExecutor()
    try:
        executor.execute("no_existe", {})
    except ValueError as exc:
        assert "desconocido" in str(exc)
    else:
        raise AssertionError("debió rechazar el método desconocido")


def test_resolve_port_distingue_flag_de_puerto():
    # NINJA_MCP=1 significa "activo", NO el puerto 1 (privilegiado)
    assert mcp_bridge._resolve_port("1") == mcp_bridge.DEFAULT_PORT
    assert mcp_bridge._resolve_port("on") == mcp_bridge.DEFAULT_PORT
    assert mcp_bridge._resolve_port("18901") == 18901
    for bad in ("0", "80", "puerto", "99999x"):
        try:
            mcp_bridge._resolve_port(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("debió rechazar %r" % bad)


def test_varias_peticiones_en_la_misma_conexion(tmp_path):
    server, _dispatcher = _start_server(tmp_path)
    try:
        with socket.create_connection(("127.0.0.1", server.port),
                                      timeout=5) as sock:
            for index in range(3):
                payload = {"id": index, "token": "secreto",
                           "method": "ide_status", "params": {}}
                sock.sendall(json.dumps(payload).encode("utf-8") + b"\n")
                buffer = b""
                while b"\n" not in buffer:
                    buffer += sock.recv(65536)
                response = json.loads(buffer.split(b"\n", 1)[0])
                assert response["id"] == index
                assert response["ok"] is True
    finally:
        server.stop()

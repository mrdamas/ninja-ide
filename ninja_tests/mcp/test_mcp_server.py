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

"""Pruebas del protocolo MCP del servidor stdio (con puente falso)."""

from ninja_ide_mcp import server as mcp_server
from ninja_ide_mcp.bridge_client import BridgeError


class FakeBridge:
    def __init__(self):
        self.calls = []

    def call(self, method, params):
        self.calls.append((method, params))
        if method == "boom":
            raise BridgeError("el IDE no está")
        return {"echo": method, "params": params}


def test_initialize_ecoa_la_version_del_cliente():
    bridge = FakeBridge()
    response = mcp_server.handle(
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05"}}, bridge)
    assert response["result"]["protocolVersion"] == "2024-11-05"
    assert response["result"]["serverInfo"]["name"] == "ninja-ide-mcp"
    assert "tools" in response["result"]["capabilities"]


def test_notificacion_sin_respuesta():
    assert mcp_server.handle(
        {"jsonrpc": "2.0", "method": "notifications/initialized"}, None) is None


def test_tools_list_todas_las_herramientas():
    response = mcp_server.handle(
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, FakeBridge())
    names = [tool["name"] for tool in response["result"]["tools"]]
    for expected in ("ide_status", "create_project", "open_file", "type_text",
                     "read_file", "save_file", "list_editors", "run_file"):
        assert expected in names
    for tool in response["result"]["tools"]:
        assert tool["inputSchema"]["type"] == "object"


def test_tools_call_reenvia_al_puente():
    bridge = FakeBridge()
    response = mcp_server.handle(
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "type_text",
                    "arguments": {"text": "hola", "replace_all": True,
                                  "invalido": "se ignora"}}}, bridge)
    assert bridge.calls == [("type_text", {"text": "hola",
                                           "replace_all": True})]
    assert response["result"]["isError"] is False
    assert response["result"]["content"][0]["type"] == "text"


def test_tools_call_error_del_puente_es_iserror():
    bridge = FakeBridge()
    response = mcp_server.handle(
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "run_file", "arguments": {"path": "/x"}}}, bridge)
    # run_file viaja bien; ahora forzamos el error con un método roto
    bridge.calls = []
    response = mcp_server.handle(
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
         "params": {"name": "save_file", "arguments": {}}}, bridge)
    assert response["result"]["isError"] is False

    class BoomBridge(FakeBridge):
        def call(self, method, params):
            raise BridgeError("el IDE no está")

    response = mcp_server.handle(
        {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
         "params": {"name": "ide_status", "arguments": {}}}, BoomBridge())
    assert response["result"]["isError"] is True
    assert "el IDE no está" in response["result"]["content"][0]["text"]


def test_herramienta_desconocida():
    response = mcp_server.handle(
        {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
         "params": {"name": "no_existe", "arguments": {}}}, FakeBridge())
    assert "error" in response
    assert response["error"]["code"] == -32602


def test_metodo_desconocido():
    response = mcp_server.handle(
        {"jsonrpc": "2.0", "id": 8, "method": "otra/cosa"}, FakeBridge())
    assert response["error"]["code"] == -32601

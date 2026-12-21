# -*- coding: utf-8 -*-
"""Servidor MCP (stdio) para controlar NINJA-IDE desde una IA.

Protocolo MCP a mano (JSON-RPC 2.0 por líneas): initialize, tools/list,
tools/call y ping. Sin dependencias externas — solo stdlib — para que
``pip install ninja-ide`` deje el conector listo para cualquier cliente MCP.
"""

import argparse
import json
import sys

from ninja_ide_mcp import __version__
from ninja_ide_mcp.bridge_client import BridgeClient, BridgeError

SERVER_INFO = {"name": "ninja-ide-mcp", "version": __version__}
PROTOCOL_FALLBACK = "2025-03-26"

TOOLS = [
    {
        "name": "ide_status",
        "description": "Estado del NINJA-IDE conectado: versión, archivos "
                       "abiertos y archivo activo.",
        "inputSchema": {"type": "object", "properties": {},
                        "additionalProperties": False},
    },
    {
        "name": "create_project",
        "description": "Crea un proyecto Python nuevo dentro del IDE "
                       "(carpeta + .nja + main.py/setup.py/__init__.py) y lo "
                       "abre en el explorador.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string",
                         "description": "Nombre del proyecto (sin separadores)"},
                "base_path": {"type": "string",
                              "description": "Carpeta donde se crea el "
                                             "proyecto (default ~/Documentos)"},
                "description": {"type": "string"},
                "license": {"type": "string",
                            "description": "Texto corto de licencia para los "
                                           "encabezados (opcional)"},
            },
            "required": ["name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "open_file",
        "description": "Abre un archivo en el editor del IDE.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Ruta absoluta"},
                "line": {"type": "integer",
                         "description": "Línea a la que ir (opcional)"},
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "type_text",
        "description": "Escribe texto en el editor activo, como si se tecleara "
                       "(se ve en pantalla). Con replace_all=true sustituye "
                       "todo el contenido.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "replace_all": {"type": "boolean", "default": False},
                "chunk_chars": {"type": "integer", "default": 120,
                                "description": "Caracteres por tanda de tecleo"},
                "delay_ms": {"type": "number", "default": 25,
                             "description": "Pausa entre tandas (0 = rápido)"},
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "read_file",
        "description": "Lee el contenido de un archivo (del editor si está "
                       "abierto, del disco si no). Sin path: editor activo.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "save_file",
        "description": "Guarda el editor activo en disco.",
        "inputSchema": {"type": "object", "properties": {},
                        "additionalProperties": False},
    },
    {
        "name": "list_editors",
        "description": "Lista los archivos abiertos en el IDE.",
        "inputSchema": {"type": "object", "properties": {},
                        "additionalProperties": False},
    },
    {
        "name": "run_file",
        "description": "Ejecuta un archivo Python con el mecanismo Run del IDE.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string",
                                    "description": "Ruta absoluta (default: "
                                                   "editor activo)"}},
            "additionalProperties": False,
        },
    },
]

TOOL_TO_BRIDGE = {
    "ide_status": ("ide_status", []),
    "list_editors": ("list_editors", []),
    "save_file": ("save_file", []),
    "create_project": ("create_project",
                       ["name", "base_path", "description", "license"]),
    "open_file": ("open_file", ["path", "line"]),
    "type_text": ("type_text",
                  ["text", "replace_all", "chunk_chars", "delay_ms"]),
    "read_file": ("read_file", ["path"]),
    "run_file": ("run_file", ["path"]),
}


def handle(message, bridge):
    """Procesa un mensaje JSON-RPC y devuelve la respuesta (o None)."""
    method = message.get("method")
    request_id = message.get("id")

    if method == "initialize":
        return _result(request_id, {
            "protocolVersion": message.get("params", {}).get(
                "protocolVersion", PROTOCOL_FALLBACK),
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
        })

    if method in ("notifications/initialized", "initialized"):
        return None

    if request_id is None:
        return None

    if method == "ping":
        return _result(request_id, {})

    if method == "tools/list":
        return _result(request_id, {"tools": TOOLS})

    if method == "tools/call":
        return _tools_call(request_id, message.get("params") or {}, bridge)

    return _error(request_id, -32601, "método no soportado: %s" % method)


def _tools_call(request_id, params, bridge):
    name = params.get("name")
    arguments = params.get("arguments") or {}
    mapping = TOOL_TO_BRIDGE.get(name)
    if mapping is None:
        return _error(request_id, -32602, "herramienta desconocida: %s" % name)
    method, allowed = mapping
    payload = {key: arguments[key] for key in allowed if key in arguments}
    try:
        result = bridge.call(method, payload)
    except BridgeError as exc:
        return _result(request_id, {
            "content": [{"type": "text", "text": str(exc)}],
            "isError": True,
        })
    except Exception as exc:  # noqa: BLE001 - el error viaja como contenido
        return _result(request_id, {
            "content": [{"type": "text",
                         "text": "%s: %s" % (type(exc).__name__, exc)}],
            "isError": True,
        })
    return _result(request_id, {
        "content": [{"type": "text",
                     "text": json.dumps(result, ensure_ascii=False)}],
        "isError": False,
        "structuredContent": (
            result if isinstance(result, dict) else {"result": result}),
    })


def _result(request_id, result):
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def _error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id,
            "error": {"code": code, "message": message}}


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="ninja-ide-mcp",
        description="Servidor MCP (stdio) para controlar NINJA-IDE")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--token", default=None,
                        help="Token del puente (default: ~/.ninja_ide/mcp_token)")
    args, _unknown = parser.parse_known_args(argv)

    bridge = BridgeClient(host=args.host, port=args.port, token=args.token)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except ValueError:
            continue
        response = handle(message, bridge)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())

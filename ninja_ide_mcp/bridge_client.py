# -*- coding: utf-8 -*-
"""Cliente del puente MCP del IDE (socket local, JSON por líneas)."""

import json
import os
import socket

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8901
TOKEN_PATH = os.path.join(os.path.expanduser("~"), ".ninja_ide", "mcp_token")


class BridgeError(RuntimeError):
    """Error devuelto por el puente del IDE."""


class BridgeClient:
    """Habla con el puente de ``ninja_ide.core.mcp_bridge``.

    Cada ``call()`` abre una conexión, manda una petición y lee una respuesta.
    Simple y robusto: la tasa de llamadas de un asistente es baja.
    """

    def __init__(self, host=None, port=None, token=None, timeout=60.0):
        self.host = host or os.environ.get("NINJA_MCP_HOST", DEFAULT_HOST)
        env_port = os.environ.get("NINJA_MCP_PORT", "")
        self.port = int(port or (env_port if env_port.isdigit()
                                 else DEFAULT_PORT))
        # Token fijo solo si viene explícito; si no, se releé por llamada
        # (el IDE puede regenerar el archivo al reiniciar).
        self.token = token or os.environ.get("NINJA_MCP_TOKEN") or ""
        self.timeout = timeout
        self._next_id = 0

    @staticmethod
    def _read_token_file():
        try:
            with open(TOKEN_PATH, encoding="utf-8") as handle:
                return handle.read().strip()
        except OSError:
            return ""

    def call(self, method, params=None):
        self._next_id += 1
        token = self.token or self._read_token_file()
        request = {"id": self._next_id, "token": token,
                   "method": method, "params": params or {}}
        with socket.create_connection((self.host, self.port),
                                      timeout=self.timeout) as sock:
            sock.sendall(json.dumps(request).encode("utf-8") + b"\n")
            raw = self._recv_line(sock)
        try:
            response = json.loads(raw)
        except ValueError:
            raise BridgeError("respuesta ilegible del puente: %r" % raw[:200])
        if not response.get("ok"):
            raise BridgeError(response.get("error", "error sin detalle"))
        return response.get("result")

    @staticmethod
    def _recv_line(sock):
        buffer = b""
        while b"\n" not in buffer:
            data = sock.recv(65536)
            if not data:
                raise BridgeError(
                    "el puente cerró la conexión (¿está el IDE con NINJA_MCP?)")
            buffer += data
        return buffer.split(b"\n", 1)[0]

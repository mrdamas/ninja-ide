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

"""Puente de control MCP dentro de NINJA-IDE.

Expone el IDE por TCP en 127.0.0.1 para que un servidor MCP (el paquete
``ninja_ide_mcp``, entry point ``ninja-ide-mcp``) lo controle: crear proyectos,
abrir archivos, teclear en el editor, ejecutar, etc.

* Solo escucha en localhost.
* Cada petición lleva el token de ``~/.ninja_ide/mcp_token`` (se crea con 600).
* Se activa SOLO con la variable de entorno ``NINJA_MCP=1`` (o
  ``NINJA_MCP=<puerto>``). Sin esa variable el IDE arranca normal y este
  módulo no abre ningún socket.

Protocolo (JSON por líneas, una petición/respuesta por línea):

    -> {"id": 1, "token": "...", "method": "ide_status", "params": {}}
    <- {"id": 1, "ok": true, "result": {...}}
    <- {"id": 1, "ok": false, "error": "..."}

Ver ``docs/MCP.md`` para conectar una IA.
"""

import hmac
import json
import os
import secrets
import socket
import threading
import time

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from ninja_ide import resources

DEFAULT_PORT = 8901
TOKEN_PATH = os.path.join(resources.HOME_NINJA_PATH, "mcp_token")
RECV_TIMEOUT = 120.0
CALL_TIMEOUT = 60.0

_server_instance = None


def _read_token_file():
    try:
        with open(TOKEN_PATH, encoding="utf-8") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def _resolve_port(flag):
    """Interpreta NINJA_MCP: '1'/'on' = puerto por defecto; número = puerto."""
    if flag in ("1", "on", "true", "yes"):
        return DEFAULT_PORT
    if flag.isdigit() and int(flag) >= 1024:
        return int(flag)
    raise ValueError(
        "NINJA_MCP inválido: %r (usa 1/on o un puerto >= 1024)" % flag)


def maybe_start():
    """Arranca el puente solo si NINJA_MCP está activo. Devuelve el servidor.

    Un fallo del puente jamás tumba el IDE: se avisa y se sigue sin él.
    """
    global _server_instance
    flag = os.environ.get("NINJA_MCP", "").strip().lower()
    if flag in ("", "0", "off", "false", "no"):
        return None
    try:
        port = _resolve_port(flag)
        token = (os.environ.get("NINJA_MCP_TOKEN")
                 or _read_token_file()
                 or secrets.token_hex(16))
        dispatcher = Dispatcher(IdeExecutor())
        server = BridgeServer(dispatcher, port=port, token=token)
        server.start()
    except Exception as exc:  # noqa: BLE001 - el IDE sigue sin puente
        print("[NINJA-MCP] puente NO iniciado: %s" % exc)
        return None
    _server_instance = server
    return server


def shutdown():
    """Detiene el puente (llamar al apagar el IDE)."""
    global _server_instance
    if _server_instance is not None:
        _server_instance.stop()
        _server_instance = None


class Dispatcher(QObject):
    """Ejecuta comandos en el hilo principal de Qt.

    ``submit()`` puede llamarse desde cualquier hilo: el trabajo viaja por una
    señal con conexión encolada (lo único seguro entre hilos con Qt) y el hilo
    que llama espera el resultado con un Event.
    """

    _request = pyqtSignal("PyQt_PyObject")

    def __init__(self, executor):
        super().__init__()
        self._executor = executor
        self._request.connect(self._run)

    def submit(self, method, params, timeout=CALL_TIMEOUT):
        box = {"done": threading.Event(), "ok": False, "result": None,
               "error": None}
        self._request.emit((method, params or {}, box))
        if not box["done"].wait(timeout):
            raise TimeoutError(
                "el IDE no respondió en %.0fs: %s" % (timeout, method))
        if not box["ok"]:
            raise RuntimeError(box["error"])
        return box["result"]

    def _run(self, payload):
        method, params, box = payload
        try:
            box["result"] = self._executor.execute(method, params)
            box["ok"] = True
        except Exception as exc:  # noqa: BLE001 - el error viaja al cliente
            box["error"] = "%s: %s" % (type(exc).__name__, exc)
            box["ok"] = False
        box["done"].set()


class IdeExecutor:
    """Implementación de cada comando contra los servicios del IDE."""

    def execute(self, method, params):
        handler = getattr(self, "cmd_" + method, None)
        if handler is None:
            raise ValueError("método desconocido: %s" % method)
        return handler(params)

    # ── comandos ──────────────────────────────────────────────────────────

    def cmd_ide_status(self, params):
        from ninja_ide.gui.ide import IDE
        main_container = IDE.get_service("main_container")
        editors = self._list_editors()
        return {
            "ide": "NINJA-IDE",
            "version": _ide_version(),
            "open_files": editors,
            "active_file": (
                main_container.get_current_editor().neditable.file_path
                if main_container and main_container.get_current_editor()
                else None),
        }

    def cmd_list_editors(self, params):
        return {"open_files": self._list_editors()}

    def cmd_create_project(self, params):
        name = (params.get("name") or "").strip()
        base_path = os.path.expanduser(
            params.get("base_path") or os.path.join("~", "Documentos"))
        description = params.get("description") or ""
        license_text = params.get("license") or ""
        if not name:
            raise ValueError("falta el nombre del proyecto")
        if any(sep in name for sep in ("/", "\\")):
            raise ValueError("el nombre no puede contener separadores")

        # Asegura que los tipos empaquetados estén registrados
        from ninja_ide.core.template_registry.bundled_project_types import (  # noqa: F401
            python_project_type,
        )
        from ninja_ide.gui.ide import IDE
        registry = IDE.get_service("template_registry")
        project_type = registry.get_project_type(
            python_project_type.PythonProject.compound_name())
        if project_type is None:
            raise RuntimeError("el tipo de proyecto Python no está registrado")

        class FakeWizard:
            def field(self, field_name, default=""):
                if field_name == "description":
                    return description
                return default

        project = project_type(name, base_path, license_text)
        project.create_layout(FakeWizard())
        project_path = os.path.join(base_path, name)
        files = sorted(
            os.path.relpath(os.path.join(root, f), project_path)
            for root, _, fs in os.walk(project_path) for f in fs)
        return {"path": project_path, "files": files}

    def cmd_open_file(self, params):
        path = os.path.abspath(os.path.expanduser(params.get("path") or ""))
        if not os.path.exists(path):
            raise FileNotFoundError(path)
        from ninja_ide.gui.ide import IDE
        main_container = IDE.get_service("main_container")
        main_container.open_file(path, line=int(params.get("line", -1)))
        return {"opened": path}

    def cmd_type_text(self, params):
        text = params.get("text")
        if text is None:
            raise ValueError("falta el texto")
        replace_all = bool(params.get("replace_all", False))
        chunk_chars = max(1, int(params.get("chunk_chars", 120)))
        delay_ms = max(0.0, float(params.get("delay_ms", 25)))

        editor = self._current_editor()
        if replace_all:
            editor.setPlainText("")
        cursor = editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        editor.setTextCursor(cursor)

        written = 0
        for start in range(0, len(text), chunk_chars):
            chunk = text[start:start + chunk_chars]
            editor.textCursor().insertText(chunk)
            written += len(chunk)
            app = QApplication.instance()
            if app is not None:
                app.processEvents()
            if delay_ms:
                time.sleep(delay_ms / 1000.0)
        return {"chars_written": written}

    def cmd_read_file(self, params):
        path = os.path.abspath(os.path.expanduser(params.get("path") or ""))
        if path:
            for item in self._iter_editors():
                if item["path"] == path:
                    return {"path": path, "content": item["content"],
                            "source": "editor"}
            with open(path, encoding="utf-8", errors="replace") as handle:
                return {"path": path, "content": handle.read(),
                        "source": "disk"}
        editor = self._current_editor()
        return {"path": editor.neditable.file_path or "",
                "content": editor.toPlainText(), "source": "editor"}

    def cmd_save_file(self, params):
        from ninja_ide.gui.ide import IDE
        main_container = IDE.get_service("main_container")
        editor = self._current_editor()
        main_container.save_file(editor)
        return {"saved": editor.neditable.file_path or ""}

    def cmd_run_file(self, params):
        path = os.path.abspath(os.path.expanduser(params.get("path") or ""))
        if path and not os.path.exists(path):
            raise FileNotFoundError(path)
        from ninja_ide.gui.ide import IDE
        main_container = IDE.get_service("main_container")
        if path:
            editor = main_container.get_current_editor()
            current = editor.neditable.file_path if editor else None
            if current != path:
                main_container.open_file(path)
        # La misma puerta del botón Play verde: tools_dock -> run_widget.
        # (main_container.runFile es una señal sin oyentes: no ejecuta nada.)
        tools_dock = IDE.get_service("tools_dock")
        if tools_dock is None:
            raise RuntimeError("el dock de herramientas no está disponible")
        tools_dock.execute_file()
        return {"running": path or "editor activo"}

    # ── utilidades ────────────────────────────────────────────────────────

    def _current_editor(self):
        from ninja_ide.gui.ide import IDE
        main_container = IDE.get_service("main_container")
        editor = main_container.get_current_editor() if main_container else None
        if editor is None:
            raise RuntimeError("no hay editor abierto")
        return editor

    def _iter_editors(self):
        from ninja_ide.gui.ide import IDE
        main_container = IDE.get_service("main_container")
        combo_area = getattr(main_container, "combo_area", None)
        stacked = getattr(combo_area, "stacked", None)
        if stacked is None:
            return
        for index in range(stacked.count()):
            editor = stacked.widget(index)
            neditable = getattr(editor, "neditable", None)
            if neditable is None:
                continue
            yield {
                "path": neditable.file_path or "",
                "name": neditable.display_name or "",
                "content": editor.toPlainText(),
            }

    def _list_editors(self):
        return [
            {"path": item["path"], "name": item["name"]}
            for item in self._iter_editors()
        ]


def _ide_version():
    try:
        from ninja_ide import __version__
        return __version__
    except Exception:  # pragma: no cover
        return "desconocida"


class BridgeServer:
    """Servidor TCP mínimo (JSON por líneas) en 127.0.0.1."""

    def __init__(self, dispatcher, host="127.0.0.1", port=DEFAULT_PORT,
                 token=""):
        self._dispatcher = dispatcher
        self._host = host
        self._port = port
        self._token = token
        self._sock = None
        self._thread = None
        self._running = False

    @property
    def port(self):
        return self._port

    def start(self):
        self._write_token_file()
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self._host, self._port))
        self._port = self._sock.getsockname()[1]
        self._sock.listen(4)
        self._running = True
        self._thread = threading.Thread(target=self._serve, daemon=True,
                                        name="ninja-mcp-bridge")
        self._thread.start()
        print("[NINJA-MCP] puente escuchando en %s:%s (token: %s)"
              % (self._host, self._port, TOKEN_PATH))

    def stop(self):
        self._running = False
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def _write_token_file(self):
        os.makedirs(os.path.dirname(TOKEN_PATH), exist_ok=True)
        with open(TOKEN_PATH, "w", encoding="utf-8") as handle:
            handle.write(self._token)
        try:
            os.chmod(TOKEN_PATH, 0o600)
        except OSError:
            pass

    def _serve(self):
        while self._running:
            sock = self._sock
            if sock is None:
                break
            try:
                conn, _addr = sock.accept()
            except OSError:
                break
            threading.Thread(target=self._handle_conn, args=(conn,),
                             daemon=True).start()

    def _handle_conn(self, conn):
        conn.settimeout(RECV_TIMEOUT)
        buffer = b""
        try:
            while self._running:
                data = conn.recv(65536)
                if not data:
                    break
                buffer += data
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    response = self._handle_line(line)
                    if response is not None:
                        conn.sendall(json.dumps(response).encode("utf-8")
                                     + b"\n")
        except (OSError, socket.timeout):
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def _handle_line(self, line):
        try:
            request = json.loads(line.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {"id": None, "ok": False, "error": "JSON inválido"}
        request_id = request.get("id")
        if not hmac.compare_digest(str(request.get("token", "")),
                                   str(self._token)):
            return {"id": request_id, "ok": False,
                    "error": "token incorrecto"}
        method = request.get("method")
        if not method:
            return {"id": request_id, "ok": False, "error": "falta method"}
        try:
            result = self._dispatcher.submit(method, request.get("params"))
            return {"id": request_id, "ok": True, "result": result}
        except Exception as exc:  # noqa: BLE001 - el error viaja al cliente
            return {"id": request_id, "ok": False,
                    "error": "%s: %s" % (type(exc).__name__, exc)}

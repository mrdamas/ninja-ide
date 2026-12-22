# -*- coding: utf-8 -*-
#
# This file is part of NINJA-IDE (http://ninja-ide.org).
#
# NINJA-IDE is free software: you can redistribute it and/or modify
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

"""La señal main_container.runFile debe ejecutar el archivo indicado.

Regresión: la conexión que esistía en el original (main_container.runFile →
tools_dock.execute_file) se perdió en el port y la señal no tenía oyentes.
"""

from ninja_ide.gui.ide import IDE
from ninja_ide.gui.tools_dock import run_widget


def _make_runner(qtbot, monkeypatch, current_editor=None):
    calls = []
    emitted = []

    class _FakeMain:
        def get_current_editor(self):
            return current_editor

        def save_file(self, editor):
            calls.append("save")

    monkeypatch.setattr(
        run_widget.IDE, "get_service",
        lambda name: _FakeMain() if name == "main_container" else None)
    monkeypatch.setattr(
        run_widget.IDE, "register_service", lambda *a, **k: None)
    monkeypatch.setattr(
        run_widget.IDE, "register_signals", lambda *a, **k: None)
    monkeypatch.setattr(
        run_widget._ToolsDock, "register_widget",
        classmethod(lambda cls, *a, **k: None))

    runner = run_widget.RunWidget()
    qtbot.addWidget(runner)
    monkeypatch.setattr(
        runner, "start_process",
        lambda **kw: calls.append(("start", kw)))
    runner.fileExecuted.connect(emitted.append)
    return runner, calls, emitted


def test_runfile_py_inicia_proceso_y_emite_senal(qtbot, monkeypatch):
    runner, calls, emitted = _make_runner(qtbot, monkeypatch)
    runner.execute_file_path("/tmp/demo.py")
    assert emitted == ["/tmp/demo.py"]
    assert calls == [("start", {"filename": "/tmp/demo.py"})]


def test_runfile_txt_emite_pero_no_lanza_python(qtbot, monkeypatch):
    runner, calls, emitted = _make_runner(qtbot, monkeypatch)
    runner.execute_file_path("/tmp/demo.txt")
    assert emitted == ["/tmp/demo.txt"]
    assert calls == []


def test_runfile_vacio_no_hace_nada(qtbot, monkeypatch):
    runner, calls, emitted = _make_runner(qtbot, monkeypatch)
    runner.execute_file_path("")
    assert emitted == []
    assert calls == []


def test_runfile_guarda_editor_modificado_del_mismo_archivo(
        qtbot, monkeypatch):
    class _Editor:
        file_path = "/tmp/demo.py"
        is_modified = True

    runner, calls, emitted = _make_runner(
        qtbot, monkeypatch, current_editor=_Editor())
    runner.execute_file_path("/tmp/demo.py")
    assert calls[0] == "save"
    assert ("start", {"filename": "/tmp/demo.py"}) in calls
    assert emitted == ["/tmp/demo.py"]


def test_tools_dock_registra_conexion_runfile():
    connections = IDE._IDE__IDECONNECTIONS.get("tools_dock_runfile", [])
    assert any(
        item["target"] == "main_container" and
        item["signal_name"] == "runFile"
        for item in connections)

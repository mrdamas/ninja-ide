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

"""Find in Files debe buscar en un QThread real, no en el hilo GUI.

Regresión: ``install_widget`` creaba un QThread local, movía el worker a él
y nunca llamaba a ``start()`` (además el hilo se destruía al salir del
método). ``_on_search_requested`` invocaba el worker directamente, así que
el escaneo de archivos corría síncrono y congelaba la interfaz.
"""

from PyQt6.QtCore import QModelIndex, QObject, pyqtSignal

from ninja_ide.gui.tools_dock import find_in_files


class _FakeIDE(QObject):
    filesAndProjectsLoaded = pyqtSignal()
    goingDown = pyqtSignal()

    def get_projects(self):
        return {}


def _make_widget(qtbot, monkeypatch, tmp_path):
    fake_ide = _FakeIDE()
    monkeypatch.setattr(
        find_in_files.IDE, "get_service", lambda name: fake_ide)
    monkeypatch.setattr(
        find_in_files.IDE, "register_service", lambda *a, **k: None)
    monkeypatch.setattr(
        find_in_files._ToolsDock, "register_widget",
        classmethod(lambda cls, *a, **k: None))

    widget = find_in_files.FindInFilesWidget()
    qtbot.addWidget(widget)
    widget.install_widget()
    widget._actions._scope.addItem("proyecto", str(tmp_path))
    return widget


def test_worker_corre_en_su_propio_qthread(qtbot, monkeypatch, tmp_path):
    widget = _make_widget(qtbot, monkeypatch, tmp_path)
    try:
        assert widget._search_thread.isRunning()
        assert widget._search_worker.thread() is widget._search_thread
    finally:
        widget.shutdown_search_thread()


def test_busqueda_encuentra_coincidencias_en_hilo_worker(
        qtbot, monkeypatch, tmp_path):
    (tmp_path / "a.py").write_text(
        "primera linea\nneedle aqui\n", encoding="utf-8")
    widget = _make_widget(qtbot, monkeypatch, tmp_path)
    try:
        widget._on_search_requested("needle", True, False, False)
        model = widget._tree_results.model()
        qtbot.waitUntil(
            lambda: model.rowCount(QModelIndex()) > 0, timeout=5000)
        assert model.rowCount(QModelIndex()) == 1
        assert "1" in widget._message_label.text()
    finally:
        widget.shutdown_search_thread()


def test_shutdown_detiene_el_hilo(qtbot, monkeypatch, tmp_path):
    widget = _make_widget(qtbot, monkeypatch, tmp_path)
    widget.shutdown_search_thread()
    assert not widget._search_thread.isRunning()

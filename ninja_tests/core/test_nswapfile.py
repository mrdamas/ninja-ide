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

"""Swap file (hot-exit / autosave): las preferencias de General mandan.

Regresión: NSwapFile usaba AUTOSAVE/AUTOSAVE_DELAY hardcodeados y las
preferencias SWAP_FILE (habilitar) y SWAP_FILE_INTERVAL (segundos)
nunca se consultaban: el toggle y el intervalo no hacían nada.
"""

import hashlib
import os

import pytest

from PyQt6.QtCore import QObject
from PyQt6.QtCore import pyqtSignal

from ninja_ide import resources
from ninja_ide.core import settings
from ninja_ide.core.file_handling import nswapfile


class _FakeDocument:
    def __init__(self):
        self.modified = False

    def setModified(self, value):
        self.modified = value


class _FakeEditor(QObject):
    textChanged = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.text = ""
        self.document = _FakeDocument()

    @property
    def is_modified(self):
        return self.document.modified


class _FakeNeditable(QObject):
    fileLoaded = pyqtSignal()
    fileSaved = pyqtSignal()
    fileClosing = pyqtSignal()

    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path
        self.new_document = file_path is None
        self.editor = _FakeEditor()

    @property
    def document(self):
        return self.editor.document


class _FakeIde(QObject):
    goingDown = pyqtSignal()


@pytest.fixture
def swap_env(qtbot, tmp_path, monkeypatch):
    fake_ide = _FakeIde()
    monkeypatch.setattr(nswapfile.IDE, "get_service",
                        classmethod(lambda cls, name: fake_ide))
    monkeypatch.setattr(resources, "BACKUP_FILES", str(tmp_path))

    neditable = _FakeNeditable(str(tmp_path / "archivo.py"))
    swap = nswapfile.NSwapFile(neditable)
    return neditable, swap


def test_hot_exit_escribe_el_swap(swap_env, monkeypatch):
    neditable, swap = swap_env
    monkeypatch.setattr(settings, "SWAP_FILE", 1)
    neditable.editor.document.setModified(True)
    neditable.editor.text = "contenido sin guardar"

    swap._on_ide_going_down()

    swap_path = swap.filename()
    assert os.path.exists(swap_path), "el hot-exit no escribió el swap"
    with open(swap_path, encoding="utf-8") as handle:
        assert handle.read() == "contenido sin guardar"


def test_swap_deshabilitado_no_escribe(swap_env, monkeypatch):
    neditable, swap = swap_env
    monkeypatch.setattr(settings, "SWAP_FILE", 0)
    neditable.editor.document.setModified(True)
    neditable.editor.text = "no se debe guardar"

    swap._on_ide_going_down()

    assert not os.path.exists(swap.filename())


def test_recovery_carga_el_swap_y_marca_modificado(swap_env, monkeypatch):
    neditable, swap = swap_env
    monkeypatch.setattr(settings, "SWAP_FILE", 1)
    with open(swap.filename(), "w", encoding="utf-8") as handle:
        handle.write("restaurado desde el swap")

    swap._on_file_loaded()

    assert neditable.editor.text == "restaurado desde el swap"
    assert neditable.editor.is_modified, "debe quedar marcado modificado"


def test_el_timer_respeta_el_intervalo_en_segundos(swap_env, monkeypatch):
    neditable, swap = swap_env
    monkeypatch.setattr(settings, "SWAP_FILE", 1)
    monkeypatch.setattr(settings, "SWAP_FILE_INTERVAL", 30)
    neditable.editor.document.setModified(True)

    swap._on_text_changed()

    timer = swap._NSwapFile__timer
    assert timer.isActive()
    assert timer.interval() == 30000


def test_sin_cambios_no_programa_autosave(swap_env, monkeypatch):
    neditable, swap = swap_env
    monkeypatch.setattr(settings, "SWAP_FILE", 1)

    swap._on_text_changed()

    assert not swap._NSwapFile__timer.isActive()


def test_el_nombre_es_md5_de_la_ruta(swap_env, tmp_path):
    neditable, swap = swap_env
    expected = hashlib.md5(neditable.file_path.encode()).hexdigest()
    assert swap.filename() == os.path.join(str(tmp_path), expected)

# -*- coding: utf-8 -*-
#
# This file is part of NINJA-IDE (http://ninja-ide.org).
#
# NINJA-IDE is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# any later version.
#
# NINJA-IDE is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with NINJA-IDE; If not, see <http://www.gnu.org/licenses/>.

"""La lectura de archivos debe ser UTF-8 explicita en los 3 SO.

Sin encoding explicito, open() usa la codificacion por defecto del sistema
(cp1252 en Windows) y un archivo UTF-8 con 'ñandú' se lee con mojibake.
"""

import builtins

import pytest

from ninja_ide.core.file_handling import file_manager
from ninja_ide.core.file_handling import nfile

CONTENT = "print('ñandú testing')\n"


@pytest.fixture
def utf8_path(tmp_path):
    """Ruta de un archivo con bytes UTF-8 (independiente del locale)."""
    path = tmp_path / "sample.py"
    path.write_bytes(CONTENT.encode("utf-8"))
    return str(path)


@pytest.fixture
def open_spy(monkeypatch):
    """Registra file/mode/encoding de cada open() hecho durante el test."""
    calls = []
    real_open = builtins.open

    def spy_open(file, mode="r", *args, **kwargs):
        calls.append({"file": str(file), "mode": mode,
                      "encoding": kwargs.get("encoding")})
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", spy_open)
    return calls


def test_read_file_content_is_utf8_explicit(utf8_path, open_spy):
    content = file_manager.read_file_content(utf8_path)
    assert content == CONTENT
    reads = [c for c in open_spy if c["file"] == utf8_path]
    assert reads
    assert all(c["encoding"] == "utf-8" for c in reads)


def test_nfile_read_is_utf8_explicit(utf8_path, open_spy):
    content = nfile.NFile(utf8_path).read()
    assert content == CONTENT
    reads = [c for c in open_spy if c["file"] == utf8_path]
    assert reads
    assert all(c["encoding"] == "utf-8" for c in reads)


def test_nfile_save_read_roundtrip_non_ascii(tmp_path):
    path = str(tmp_path / "roundtrip.py")
    a_nfile = nfile.NFile(path)
    a_nfile.save(CONTENT)
    assert a_nfile.read() == CONTENT

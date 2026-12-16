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

"""Verificacion real del provider de intellisense (jedi 0.20).

Cada prueba crea archivos temporales con codigo Python real, llama al
provider y comprueba lo que devuelve. La ultima prueba teclea en el editor
real (offscreen) y activa el autocompletado.
"""

import sys
import time
from unittest import mock

import pytest

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest

from ninja_ide import resources
from ninja_ide.core.file_handling import nfile
from ninja_ide.gui.editor import neditable
from ninja_ide.gui.editor.editor import NEditor
from ninja_ide.gui.ide import IDE
from ninja_ide.gui.syntax_registry import syntax_registry  # noqa
from ninja_ide.intellisensei import intellisense_registry
from ninja_ide.intellisensei import python_intellisense  # noqa
from ninja_ide.intellisensei.intellisense_registry import CodeInfo
from ninja_ide.intellisensei.python_intellisense import PythonProvider
from ninja_ide.tools import json_manager


@pytest.fixture
def provider():
    provider = PythonProvider()
    provider.load()
    return provider


def _code_info(tmp_path, name, source, line, col):
    sample = tmp_path / name
    sample.write_text(source)
    return CodeInfo("completions", sample.read_text(), line, col, str(sample))


def test_completions_os_dot_pa(provider, tmp_path):
    """'import os; os.pa' -> 'path' aparece entre las completions"""
    provider._code_info = _code_info(
        tmp_path, "completar.py", "import os\nos.pa", 2, 5)
    completions = provider.completions()
    names = [completion["text"] for completion in completions]
    assert "path" in names
    for completion in completions:
        assert set(completion) == {"text", "type", "detail"}


def test_definitions_funcion_propia(provider, tmp_path):
    """ida a definicion encuentra la funcion definida por el usuario"""
    provider._code_info = _code_info(
        tmp_path, "definir.py",
        "def mi_funcion(x):\n    return x\n\ny = mi_funcion\n", 4, 5)
    definitions = provider.definitions()
    assert definitions
    definition = definitions[0]
    assert definition["text"] == "mi_funcion"
    assert definition["line"] == 1
    assert definition["column"] == 4
    assert definition["filename"] == str(tmp_path / "definir.py")


def test_definitions_sigue_imports(provider, tmp_path):
    """la cadena de imports se resuelve hasta la definicion real"""
    provider._code_info = _code_info(
        tmp_path, "importada.py",
        "from math import sqrt\nprint(sqrt(2))\n", 2, 8)
    definitions = provider.definitions()
    assert definitions
    definition = definitions[0]
    assert definition["text"] == "sqrt"
    assert definition["filename"].endswith(("math.py", "math.pyi"))
    assert definition["line"] is not None


def test_calltips_funcion_con_argumentos(provider, tmp_path):
    """la firma de una funcion con argumentos llega completa"""
    provider._code_info = _code_info(
        tmp_path, "firmas.py",
        "def suma(a, b, c=3):\n    return a + b\n\nsuma(", 4, 5)
    calltips = provider.calltips()
    assert calltips["signature.name"] == "suma"
    assert calltips["signature.params"] == ["a", "b", "c"]
    assert calltips["signature.index"] == 0


def test_calltips_omite_self(provider, tmp_path):
    """'self' no se muestra en la firma de un metodo"""
    provider._code_info = _code_info(
        tmp_path, "metodos.py",
        "class A:\n    def bar(self, x):\n        pass\n\nA().bar(", 5, 8)
    calltips = provider.calltips()
    assert calltips["signature.name"] == "bar"
    assert calltips["signature.params"] == ["x"]


def test_tipado_editor_real_activa_autocompletado(monkeypatch):
    """(d) teclear en el editor real y activar autocompletado no lanza
    excepciones. Harness offscreen con el entorno de QApplication
    monkeypatcheado (sys.excepthook, servicios IDE y COLOR_SCHEME)."""
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    # Captura de excepciones que Qt oculta en las ranuras (sys.excepthook)
    slot_errors = []
    monkeypatch.setattr(sys, "excepthook",
                        lambda etype, value, tb: slot_errors.append(
                            "%s: %s" % (etype.__name__, value)))
    # Servicios de IDE que el editor usa solo para mensajeria/marcadores
    bookmarks = mock.Mock()
    bookmarks.bookmarks.return_value = []
    monkeypatch.setitem(IDE._IDE__IDESERVICES, "ide", mock.Mock())
    monkeypatch.setitem(IDE._IDE__IDESERVICES, "bookmarks", bookmarks)

    json_manager.load_syntax()
    themes = json_manager.load_editor_schemes()
    monkeypatch.setattr(resources, "COLOR_SCHEME", themes["Ninja Dark"])

    app = QApplication.instance() or QApplication([])
    editor = NEditor(neditable=neditable.NEditable(nfile.NFile()))
    editor.register_syntax_for()
    editor.resize(800, 600)
    editor.show()
    editor.moveCursor(QTextCursor.MoveOperation.End)

    assistant = editor._iassistant
    assert assistant is not None
    assert editor.neditable.language() == "python"

    # Flujo de tipado real: 'import os' + salto + 'os.'
    QTest.keyClicks(editor, "import os")
    QTest.keyClick(editor, Qt.Key.Key_Return)
    QTest.keyClicks(editor, "os")
    QTest.keyClicks(editor, ".")

    # Esperar a que el worker de intellisense entregue el resultado
    deadline = time.time() + 30
    while time.time() < deadline:
        app.processEvents()
        if assistant._proposal_widget is not None:
            break
        time.sleep(0.01)

    assert assistant._proposal_widget is not None
    model = assistant._proposal_widget._model
    assert model.has_proposals()
    assert editor.text.endswith("os.")
    assert slot_errors == []

    # Dejar correr el event loop para cubrir el timer de info (100ms) y el
    # pintado del delegado del popup de autocompletado
    info_deadline = time.time() + 0.5
    while time.time() < info_deadline:
        app.processEvents()
        time.sleep(0.01)
    assert slot_errors == []

    # Teardown determinista: cerrar el popup con el editor aun vivo
    assistant._proposal_widget.abort()
    editor.close()
    editor.deleteLater()
    app.processEvents()
    assert slot_errors == []

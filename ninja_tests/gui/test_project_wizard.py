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

"""Construcción de las páginas de "Proyecto nuevo" y Propiedades.

Regresión del crash Qt6: los enums de QStyle se accedían por la instancia
(self.style().SP_DirIcon) y en PyQt6 van con scope
(QStyle.StandardPixmap.SP_DirIcon). El camino real (Dámaso: crear un proyecto)
crasheaba al construir InitialPage.
"""

from types import SimpleNamespace

from ninja_ide.core.template_registry.bundled_project_types import (
    python_project_type,
    pyqt_project_type,
)
from ninja_ide.gui.dialogs import project_properties_widget


def test_wizard_pages_python(qtbot):
    pages = python_project_type.PythonProject.wizard_pages()
    assert pages
    for page in pages:
        qtbot.addWidget(page)
        assert page is not None


def test_wizard_pages_pyqt(qtbot):
    pages = pyqt_project_type.PyQtWidgetsProject.wizard_pages()
    assert pages
    for page in pages:
        qtbot.addWidget(page)
        assert page is not None


def test_project_execution_page(qtbot):
    project = SimpleNamespace(
        main_file="",
        python_exec="",
        python_path="",
        additional_builtins=[],
        pre_exec_script="",
        post_exec_script="",
        program_params="",
        extensions=[],
        venv="",
    )
    parent = SimpleNamespace(project=project)
    widget = project_properties_widget.ProjectExecution(parent)
    qtbot.addWidget(widget)
    assert widget is not None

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

"""Tests del diálogo de salida con archivos sin guardar.

En el IDE original este diálogo existía pero nunca se mostraba: cerrar la
aplicación descartaba los cambios en silencio. Aquí se cubre el
comportamiento del port PyQt6 conectado desde ``IDE.closeEvent``.
"""

from PyQt6.QtWidgets import QDialog

from ninja_ide.gui.dialogs import unsaved_files


def _make_dialog(qtbot, count=3):
    items = [("archivo_%d.py" % i, "nfile-%d" % i) for i in range(count)]
    dialog = unsaved_files.UnsavedFilesDialog(items)
    qtbot.addWidget(dialog)
    return dialog


def test_estado_inicial_todos_seleccionados(qtbot):
    dialog = _make_dialog(qtbot)
    assert dialog._list.count() == 3
    assert len(dialog._list.selectedItems()) == 3
    assert dialog._btn_save_selected.isEnabled()
    assert not dialog.discard_all


def test_cancelar_rechaza_la_salida(qtbot):
    dialog = _make_dialog(qtbot)
    dialog._btn_cancel.click()
    assert dialog.result() == QDialog.DialogCode.Rejected
    assert not dialog.discard_all


def test_no_guardar_acepta_y_marca_discard(qtbot):
    dialog = _make_dialog(qtbot)
    dialog._btn_donot_save.click()
    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.discard_all


def test_guardar_seleccionados_devuelve_solo_la_seleccion(qtbot):
    dialog = _make_dialog(qtbot)
    # Deselecciona todo y elige solo el segundo archivo.
    dialog._list.clearSelection()
    assert not dialog._btn_save_selected.isEnabled()
    dialog._list.item(1).setSelected(True)
    assert dialog._btn_save_selected.isEnabled()
    dialog._btn_save_selected.click()
    assert dialog.result() == QDialog.DialogCode.Accepted
    assert not dialog.discard_all
    assert dialog.files_to_save() == ["nfile-1"]


def test_guardar_todo_selecciona_todos(qtbot):
    dialog = _make_dialog(qtbot)
    dialog._list.clearSelection()
    dialog._list.item(0).setSelected(True)
    # «Guardar todo» se conecta al slot interno _save_all.
    dialog._save_all()
    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.files_to_save() == ["nfile-0", "nfile-1", "nfile-2"]


def test_lista_vacia_no_rompe(qtbot):
    dialog = unsaved_files.UnsavedFilesDialog([])
    qtbot.addWidget(dialog)
    assert dialog._list.count() == 0
    assert not dialog._btn_save_selected.isEnabled()

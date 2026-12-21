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

"""Diálogo de confirmación de salida con archivos sin guardar.

El original (PyQt5) definía este diálogo pero nunca lo instanciaba:
``check_for_unsaved_files`` y ``get_unsaved_files`` eran stubs vacíos, así
que cerrar el IDE descartaba los cambios en silencio. Aquí vive el port a
PyQt6, conectado de verdad desde ``IDE.closeEvent``.

Uso (desde ``IDE.closeEvent``)::

    dialog = UnsavedFilesDialog([(nfile.display_name, nfile), ...], self)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        event.ignore()          # el usuario canceló la salida
        return
    if not dialog.discard_all:  # el usuario eligió guardar
        self._save_unsaved_files(dialog.files_to_save())
"""

from PyQt6.QtWidgets import QAbstractItemView
from PyQt6.QtWidgets import QDialog
from PyQt6.QtWidgets import QVBoxLayout
from PyQt6.QtWidgets import QListWidget
from PyQt6.QtWidgets import QListWidgetItem
from PyQt6.QtWidgets import QDialogButtonBox
from PyQt6.QtWidgets import QLabel
from PyQt6.QtWidgets import QStyle

from PyQt6.QtCore import Qt

from ninja_ide import translations
from ninja_ide.tools.logger import NinjaLogger

logger = NinjaLogger(__name__)


class UnsavedFilesDialog(QDialog):
    """Lista los archivos con cambios sin guardar y pregunta qué hacer.

    ``exec()`` devuelve:

    * ``Rejected``: el usuario canceló (no salir del IDE).
    * ``Accepted``: el usuario eligió salir; entonces ``discard_all`` es
      ``True`` si pulsó «No guardar» o ``False`` si eligió guardar — en ese
      caso ``files_to_save()`` devuelve los datos de los ítems
      seleccionados.
    """

    def __init__(self, unsaved_files, parent=None):
        """*unsaved_files*: iterable de tuplas ``(etiqueta, dato)``."""
        super().__init__(parent)
        self.setWindowTitle(translations.TR_IDE_CONFIRM_EXIT_TITLE)
        self.setMinimumWidth(420)

        self._discard_all = False
        vbox = QVBoxLayout(self)

        self._list = QListWidget()
        self._list.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection)
        vbox.addWidget(QLabel(translations.TR_IDE_CONFIRM_EXIT_BODY))
        vbox.addWidget(self._list)

        for label, data in unsaved_files:
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, data)
            item.setToolTip(label)
            self._list.addItem(item)

        button_box = QDialogButtonBox(self)
        standard_icon = self.style().standardIcon

        self._btn_cancel = button_box.addButton(
            translations.TR_CANCEL, QDialogButtonBox.ButtonRole.RejectRole)
        self._btn_cancel.setIcon(standard_icon(
            QStyle.StandardPixmap.SP_DialogCloseButton))
        self._btn_save_selected = button_box.addButton(
            translations.TR_SAVE_SELECTED,
            QDialogButtonBox.ButtonRole.AcceptRole)
        self._btn_save_selected.setIcon(standard_icon(
            QStyle.StandardPixmap.SP_DialogSaveButton))
        btn_save_all = button_box.addButton(
            translations.TR_SAVE_ALL, QDialogButtonBox.ButtonRole.AcceptRole)
        btn_save_all.setIcon(standard_icon(
            QStyle.StandardPixmap.SP_DialogApplyButton))
        self._btn_donot_save = button_box.addButton(
            translations.TR_DONOT_SAVE,
            QDialogButtonBox.ButtonRole.DestructiveRole)
        self._btn_donot_save.setIcon(standard_icon(
            QStyle.StandardPixmap.SP_DialogNoButton))

        vbox.addWidget(button_box)

        # Conexiones: cada botón decide el resultado del diálogo por su
        # cuenta (sin depender del accepted() del button box, que dispara
        # para TODOS los botones con AcceptRole y causaba dobles guardados).
        self._btn_cancel.clicked.connect(self.reject)
        self._btn_save_selected.clicked.connect(self._save_selected)
        btn_save_all.clicked.connect(self._save_all)
        self._btn_donot_save.clicked.connect(self._discard)
        self._list.itemSelectionChanged.connect(self._on_selection_changed)

        self._list.selectAll()
        # Sincroniza el estado inicial del botón (con lista vacía queda
        # deshabilitado: no hay nada que guardar).
        self._on_selection_changed()

    @property
    def discard_all(self):
        """True si el usuario eligió «No guardar» (salir descartando)."""
        return self._discard_all

    def files_to_save(self):
        """Datos de los ítems seleccionados para guardar (nfiles)."""
        return [item.data(Qt.ItemDataRole.UserRole)
                for item in self._list.selectedItems()]

    def _on_selection_changed(self):
        self._btn_save_selected.setEnabled(
            bool(self._list.selectedItems()))

    def _save_selected(self):
        logger.debug("Salir guardando los archivos seleccionados")
        self.accept()

    def _save_all(self):
        logger.debug("Salir guardando todos los archivos")
        self._list.selectAll()
        self.accept()

    def _discard(self):
        logger.debug("Salir descartando los cambios sin guardar")
        self._discard_all = True
        self.accept()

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


from __future__ import absolute_import
from __future__ import unicode_literals

import copy

from PyQt6.QtWidgets import (
    QWidget,
    QComboBox,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QCheckBox,
    QGridLayout,
    QMessageBox,
    QListWidget,
    QListView,
    QLabel,
    QSizePolicy,
    QSpacerItem,
    QSpinBox,
    QFontDialog,
    QFontComboBox,
    QPushButton
)
from PyQt6.QtGui import QIcon, QColor
from PyQt6.QtCore import (
    QAbstractListModel,
    Qt,
    QSize
)

from ninja_ide import resources
from ninja_ide import translations
from ninja_ide.core import settings
from ninja_ide.core.file_handling import file_manager
from ninja_ide.gui.ide import IDE
from ninja_ide.gui.dialogs.preferences import preferences
from ninja_ide.tools import json_manager


class ListModelScheme(QAbstractListModel):

    def __init__(self, schemes):
        super().__init__()
        self.__schemes = schemes
        self._font = None

    def rowCount(self, index):
        return len(self.__schemes)

    def data(self, index, role):
        if role == Qt.ItemDataRole.DisplayRole:
            return self.__schemes[index.row()].name
        elif role == Qt.ItemDataRole.BackgroundRole:
            return QColor(self.__schemes[index.row()].color)
        elif role == Qt.ItemDataRole.ForegroundRole:
            return QColor(self.__schemes[0].color)
        elif role == Qt.ItemDataRole.FontRole:
            return self._font

    def set_font(self, font):
        self._font = font


class EditorGeneral(QWidget):

    def __init__(self, parent):
        super().__init__(parent)
        self._preferences = parent
        vbox = QVBoxLayout(self)
        self._font = settings.FONT

        # Group widgets
        group_typo = QGroupBox(
            translations.TR_PREFERENCES_EDITOR_GENERAL_TYPOGRAPHY)
        group_scheme = QGroupBox("Editor Color Scheme")

        # Font settings
        grid_typo = QGridLayout(group_typo)
        self._btn_editor_font = QPushButton('')
        grid_typo.addWidget(QLabel(
            translations.TR_PREFERENCES_EDITOR_GENERAL_EDITOR_FONT), 0, 0)
        grid_typo.addWidget(self._btn_editor_font, 0, 1)
        self._check_font_antialiasing = QCheckBox("Antialiasing")
        grid_typo.addWidget(self._check_font_antialiasing, 1, 0)

        # Scheme settings
        box = QVBoxLayout(group_scheme)
        self._combo_themes = QComboBox()
        box.addWidget(self._combo_themes)
        schemes = json_manager.load_editor_schemes()
        for scheme_name, colors in schemes.items():
            self._combo_themes.addItem(scheme_name, colors)
        self.__current_scheme = settings.EDITOR_SCHEME

        #             category_name,

        # Add group widgets
        vbox.addWidget(group_typo)
        vbox.addWidget(group_scheme)
        vbox.addItem(
            QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding))
        # Initial Settings
        btn_text = ', '.join(self._font.toString().split(',')[0:2])
        self._btn_editor_font.setText(btn_text)
        self._check_font_antialiasing.setChecked(settings.FONT_ANTIALIASING)
        self._combo_themes.setCurrentText(settings.EDITOR_SCHEME)
        # Connections
        self._btn_editor_font.clicked.connect(self._load_editor_font)
        self._preferences.savePreferences.connect(self._save)

    def _load_editor_font(self):
        font, ok = QFontDialog.getFont(self._font, self)
        if ok:
            self._font = font
            btn_text = ', '.join(self._font.toString().split(',')[0:2])
            self._btn_editor_font.setText(btn_text)

    def _save(self):
        qsettings = IDE.editor_settings()

        settings.FONT = self._font
        qsettings.setValue("editor/general/default_font", settings.FONT)
        settings.FONT_ANTIALIASING = self._check_font_antialiasing.isChecked()
        qsettings.setValue("editor/general/font_antialiasing",
                           settings.FONT_ANTIALIASING)
        settings.EDITOR_SCHEME = self._combo_themes.currentText()
        qsettings.setValue("editor/general/scheme",
                           settings.EDITOR_SCHEME)

        scheme = self._combo_themes.currentText()
        if scheme != self.__current_scheme:
            index = self._combo_themes.currentIndex()
            colors = self._combo_themes.itemData(index)
            resources.COLOR_SCHEME = colors
            main = IDE.get_service("main_container")
            main.restyle_editor()


preferences.Preferences.register_configuration(
    'EDITOR',
    EditorGeneral,
    translations.TR_PREFERENCES_EDITOR_GENERAL,
    preferences.SECTIONS['EDITOR'])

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

from PyQt6.QtWidgets import QVBoxLayout
from PyQt6.QtWidgets import QHBoxLayout
from PyQt6.QtWidgets import QPushButton
from PyQt6.QtWidgets import QTreeWidget
from PyQt6.QtWidgets import QTreeWidgetItem
from PyQt6.QtWidgets import QDialog
from PyQt6.QtWidgets import QWidget
from PyQt6.QtWidgets import QLabel
from PyQt6.QtWidgets import QLineEdit
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QMessageBox

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtCore import Qt
from PyQt6.QtCore import QEvent

from ninja_ide import resources
from ninja_ide.gui import actions
from ninja_ide import translations
from ninja_ide.gui.ide import IDE
from ninja_ide.gui.dialogs.preferences import preferences


class TreeResult(QTreeWidget):
    """Tree Results widget Class"""

    def __init__(self):
        QTreeWidget.__init__(self)
        self.setHeaderLabels((translations.TR_PROJECT_DESCRIPTION,
                              translations.TR_SHORTCUT))
        # columns width
        self.setColumnWidth(0, 175)
        self.header().setStretchLastSection(True)
        self.setSortingEnabled(True)
        self.sortByColumn(0, Qt.SortOrder.AscendingOrder)


class ShortcutDialog(QDialog):
    """
    Dialog to set a shortcut for an action
    this class emit the follow signals:
        shortcutChanged(QKeySequence)
    """
    shortcutChanged = pyqtSignal('PyQt_PyObject')

    def __init__(self, parent):
        super(ShortcutDialog, self).__init__()
        self.keys = 0
        # Keyword modifiers!
        self.keyword_modifiers = (Qt.Key.Key_Control, Qt.Key.Key_Meta, Qt.Key.Key_Shift,
                                  Qt.Key.Key_Alt, Qt.Key.Key_Menu)
        # main layout
        main_vbox = QVBoxLayout(self)
        self.line_edit = QLineEdit()
        self.line_edit.setReadOnly(True)
        # layout for buttons
        buttons_layout = QHBoxLayout()
        ok_button = QPushButton(translations.TR_ACCEPT)
        cancel_button = QPushButton(translations.TR_CANCEL)
        # add widgets
        main_vbox.addWidget(self.line_edit)
        buttons_layout.addWidget(ok_button)
        buttons_layout.addWidget(cancel_button)
        main_vbox.addLayout(buttons_layout)
        self.line_edit.installEventFilter(self)
        # buttons signals
        ok_button.clicked.connect(self.save_shortcut)
        cancel_button.clicked.connect(self.close)

    def save_shortcut(self):
        """Save a new Shortcut"""
        self.hide()
        shortcut = QKeySequence(self.line_edit.text())
        self.shortcutChanged.emit(shortcut)

    def set_shortcut(self, txt):
        """Setup a shortcut"""
        self.line_edit.setText(txt)

    def eventFilter(self, watched, event):
        """Event Filter handling"""
        if event.type() == QEvent.Type.KeyPress:
            self.keyPressEvent(event)
            return True

        return False

    def keyPressEvent(self, evt):
        """Key Press handling"""
        # modifier can not be used as shortcut
        if evt.key() in self.keyword_modifiers:
            return

        # save the key
        if evt.key() == Qt.Key.Key_Backtab and evt.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.keys = Qt.Key.Key_Tab
        else:
            self.keys = evt.key()

        if evt.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.keys |= Qt.Modifier.SHIFT
        if evt.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.keys |= Qt.Modifier.CTRL
        if evt.modifiers() & Qt.KeyboardModifier.AltModifier:
            self.keys |= Qt.Modifier.ALT
        if evt.modifiers() & Qt.KeyboardModifier.MetaModifier:
            self.keys |= Qt.Modifier.META
        # set the keys
        self.set_shortcut(QKeySequence(self.keys).toString())


class ShortcutConfiguration(QWidget):
    """
    Dialog to manage ALL shortcuts
    """

    def __init__(self, parent):
        super(ShortcutConfiguration, self).__init__()
        self._preferences = parent
        self.shortcuts_text = {
            "duplicate-line": translations.TR_DUPLICATE_SELECTION,
            "remove-line": translations.TR_REMOVE_LINE_SELECTION,
            "move-up": translations.TR_MOVE_LINE_SELECTION_UP,
            "move-down": translations.TR_MOVE_LINE_SELECTION_DOWN,
            "close-file": translations.TR_CLOSE_CURRENT_TAB,
            "new-file": translations.TR_NEW_TAB,
            "new-project": translations.TR_NEW_PROJECT,
            "open-file": translations.TR_OPEN_A_FILE,
            "openproject": translations.TR_OPEN_PROJECT,
            "save-file": translations.TR_SAVE_FILE,
            "save-project": translations.TR_SAVE_OPENED_FILES,
            "print-file": translations.TR_PRINT_FILE,
            "redo": translations.TR_REDO,
            "comment": translations.TR_COMMENT_SELECTION,
            "horizontal-line": translations.TR_INSERT_HORIZONTAL_LINE,
            "title-comment": translations.TR_INSERT_TITLE_COMMENT,
            "indent-less": translations.TR_INDENT_LESS,
            "hide-misc": translations.TR_HIDE_MISC,
            "hide-editor": translations.TR_HIDE_EDITOR,
            "hide-explorer": translations.TR_HIDE_EXPLORER,
            "run-file": translations.TR_RUN_FILE,
            "run-selection": translations.TR_RUN_SELECTION,
            "run-project": translations.TR_RUN_PROJECT,
            "debug": translations.TR_DEBUG,
            "show-selector": translations.TR_SHOW_SELECTOR,
            "stop-execution": translations.TR_STOP_EXECUTION,
            "hide-all": translations.TR_HIDE_ALL,
            "full-screen": translations.TR_FULLSCREEN,
            "zoom-in": translations.TR_ZOOM_IN,
            "zoom-out": translations.TR_ZOOM_OUT,
            "zoom-reset": translations.TR_ZOOM_RESET,
            "find": translations.TR_FIND,
            "find-replace": translations.TR_FIND_REPLACE,
            "find-with-word": translations.TR_FIND_WORD_UNDER_CURSOR,
            "find-next": translations.TR_FIND_NEXT,
            "find-previous": translations.TR_FIND_PREVIOUS,
            "help": translations.TR_SHOW_PYTHON_HELP,
            "split-horizontal": translations.TR_SPLIT_TABS_HORIZONTAL,
            "split-vertical": translations.TR_SPLIT_TABS_VERTICAL,
            "close-Split": translations.TR_CLOSE_SPLIT,
            "split-assistance": translations.TR_SHOW_SPLIT_ASSISTANCE,
            "follow-mode": translations.TR_ACTIVATE_FOLLOW_MODE,
            "reload-file": translations.TR_RELOAD_FILE,
            "find-in-files": translations.TR_FIND_IN_FILES,
            "import": translations.TR_IMPORT_FROM_EVERYWHERE,
            "go-to-definition": translations.TR_GO_TO_DEFINITION,
            "complete-declarations": translations.TR_COMPLETE_DECLARATIONS,
            "locator": translations.TR_SHOW_CODE_LOCATOR,
            "show-completions": translations.TR_SHOW_COMPLETIONS,
            "file-Opener": translations.TR_SHOW_FILE_OPENER,
            "navigate-back": translations.TR_NAVIGATE_BACK,
            "navigate-forward": translations.TR_NAVIGATE_FORWARD,
            "open-recent-closed": translations.TR_OPEN_RECENT_CLOSED_FILE,
            "change-Tab": translations.TR_CHANGE_TO_NEXT_TAB,
            "change-Tab-Reverse": translations.TR_CHANGE_TO_PREVIOUS_TAB,
            "show-Code-Nav": translations.TR_ACTIVATE_HISTORY_NAVIGATION,
            "show-Paste-History": translations.TR_SHOW_COPYPASTE_HISTORY,
            "history-Copy": translations.TR_COPY_TO_HISTORY,
            "history-Paste": translations.TR_PASTE_FROM_HISTORY,
            "add-bookmark-or-breakpoint": translations.TR_INSERT_BREAKPOINT,
            "move-tab-to-right": translations.TR_MOVE_TAB_TO_RIGHT,
            "move-tab-to-left": translations.TR_MOVE_TAB_TO_LEFT,
            "change-tab-visibility": translations.TR_SHOW_TABS_IN_EDITOR,
            "undo": translations.TR_UNDO,
            "indent-more": translations.TR_INDENT_MORE,
            "cut": translations.TR_CUT,
            "copy": translations.TR_COPY,
            "paste": translations.TR_PASTE,
            "expand-symbol-combo": translations.TR_EXPAND_SYMBOL_COMBO,
            "expand-file-combo": translations.TR_EXPAND_FILE_COMBO,
        }

        self.shortcut_dialog = ShortcutDialog(self)
        # main layout
        main_vbox = QVBoxLayout(self)
        # layout for buttons
        buttons_layout = QVBoxLayout()
        # widgets
        self.result_widget = TreeResult()
        load_defaults_button = QPushButton(translations.TR_LOAD_DEFAULTS)
        # add widgets
        main_vbox.addWidget(self.result_widget)
        buttons_layout.addWidget(load_defaults_button)
        main_vbox.addLayout(buttons_layout)
        main_vbox.addWidget(QLabel(
            translations.TR_SHORTCUTS_ARE_GOING_TO_BE_REFRESH))
        # load data!
        self.result_widget.setColumnWidth(0, 400)
        self._load_shortcuts()
        # signals
        # open the set shortcut dialog
        self.result_widget.itemDoubleClicked.connect(
            self._open_shortcut_dialog)
        # load defaults shortcuts
        load_defaults_button.clicked.connect(self._load_defaults_shortcuts)
        # one shortcut has changed
        self.shortcut_dialog.shortcutChanged.connect(self._shortcut_changed)

        self._preferences.savePreferences.connect(self.save)

    def _shortcut_changed(self, keysequence):
        """
        Validate and set a new shortcut
        """
        if self.__validate_shortcut(keysequence):
            self.result_widget.currentItem().setText(1, keysequence.toString())

    def __validate_shortcut(self, keysequence):
        """
        Validate a shortcut
        """
        if keysequence.isEmpty():
            return True

        keyname = self.result_widget.currentItem().text(0)
        keystr = keysequence

        for top_index in range(self.result_widget.topLevelItemCount()):
            top_item = self.result_widget.topLevelItem(top_index)

            if top_item.text(0) != keyname:
                itmseq = top_item.text(1)
                if keystr == itmseq:
                    val = QMessageBox.warning(self,
                                              translations.TR_SHORTCUT_ALREADY_ON_USE,
                                              translations.TR_DO_YOU_WANT_TO_REMOVE,
                                              QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No)
                    if val == QMessageBox.StandardButton.Yes:
                        top_item.setText(1, "")
                        return True
                    else:
                        return False
                if not itmseq:
                    continue

        return True

    def _open_shortcut_dialog(self, item, column):
        """
        Open the dialog to set a shortcut
        """
        if item.childCount():
            return

        self.shortcut_dialog.set_shortcut(
            QKeySequence(item.text(1)).toString())
        self.shortcut_dialog.exec()

    def save(self):
        """
        Save all shortcuts to settings
        """
        settings = IDE.ninja_settings()
        settings.beginGroup("shortcuts")
        for index in range(self.result_widget.topLevelItemCount()):
            item = self.result_widget.topLevelItem(index)
            shortcut_keys = item.text(1)
            shortcut_name = item.text(2)
            settings.setValue(shortcut_name, shortcut_keys)
        settings.endGroup()

    def _load_shortcuts(self):
        """Method to load all custom shortcuts"""
        for action in resources.CUSTOM_SHORTCUTS:
            shortcut_action = resources.get_shortcut(action)
            # populate the tree widget
            tree_data = [self.shortcuts_text[action],
                         shortcut_action.toString(QKeySequence.SequenceFormat.NativeText), action]
            item = QTreeWidgetItem(self.result_widget, tree_data)
            item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

    def _load_defaults_shortcuts(self):
        """Method to load the default builtin shortcuts"""
        # clean custom shortcuts and UI widget
        resources.clean_custom_shortcuts()
        self.result_widget.clear()
        for name, action in list(resources.SHORTCUTS.items()):
            shortcut_action = action
            # populate the tree widget
            tree_data = [self.shortcuts_text[name],
                         shortcut_action.toString(QKeySequence.SequenceFormat.NativeText), name]
            item = QTreeWidgetItem(self.result_widget, tree_data)
            item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)


preferences.Preferences.register_configuration('GENERAL', ShortcutConfiguration,
                                               translations.TR_PREFERENCES_SHORTCUTS,
                                               weight=2, subsection='SHORTCUTS')

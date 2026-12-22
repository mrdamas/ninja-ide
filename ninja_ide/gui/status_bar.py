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

from PyQt6.QtWidgets import QLabel
from PyQt6.QtWidgets import QWidget
from PyQt6.QtWidgets import QVBoxLayout
from PyQt6.QtWidgets import QHBoxLayout
from PyQt6.QtWidgets import QLineEdit
from PyQt6.QtWidgets import QPushButton
from PyQt6.QtGui import QShortcut

from PyQt6.QtGui import QKeySequence

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtCore import QEvent
from PyQt6.QtCore import pyqtSlot
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor

from ninja_ide import translations
from ninja_ide.core import settings
from ninja_ide.tools import ui_tools
from ninja_ide.gui import actions
from ninja_ide.gui.ide import IDE
from ninja_ide.tools.logger import NinjaLogger

logger = NinjaLogger('ninja_ide.gui.status_bar')
DEBUG = logger.debug


_STATUSBAR_STATE_SEARCH = "SEARCH"
_STATUSBAR_STATE_REPLACE = "REPLACE"
_STATUSBAR_STATE_LOCATOR = "LOCATOR"
_STATUSBAR_STATE_FILEOPENER = "FILEOPENER"

# FIXME: translations


class _StatusBar(QWidget):
    """StatusBar widget to used in the IDE for several purposes"""

    def __init__(self):
        super().__init__()
        self.current_status = _STATUSBAR_STATE_SEARCH
        vbox = QVBoxLayout(self)
        title = QLabel(translations.TR_SEARCH_TITLE)
        font = title.font()
        font.setPointSize(9)
        title.setFont(font)
        vbox.addWidget(title)
        spacing = 3
        if settings.IS_MAC_OS:
            spacing = 0
        vbox.setSpacing(spacing)
        # Search Layout
        self._search_widget = SearchWidget()
        vbox.addWidget(self._search_widget)
        # Replace Layout
        self._replace_widget = ReplaceWidget()
        self._replace_widget.hide()
        vbox.addWidget(self._replace_widget)
        # Not configurable shortcuts
        short_esc_status = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        short_esc_status.activated.connect(self.hide_status_bar)

        IDE.register_service("status_bar", self)

    def install(self):
        """Install StatusBar as a service"""

        self.hide()
        ide = IDE.get_service("ide")
        ui_tools.install_shortcuts(self, actions.ACTIONS_STATUS, ide)

    def hide_status_bar(self):
        """Hide the Status Bar and its widgets"""

        self.hide()
        self._search_widget.setVisible(False)
        main_container = IDE.get_service("main_container")
        editor = main_container.get_current_editor()
        if editor is not None:
            editor.extra_selections.remove("find")
            editor.scrollbar().remove_marker("find")

    def show_search(self):
        """Show the status bar with search widget"""

        main_container = IDE.get_service("main_container")
        editor = main_container.get_current_editor()
        if editor is not None:
            self.current_status = _STATUSBAR_STATE_SEARCH
            self._search_widget.setVisible(True)
            self.show()
            text = editor.selected_text()
            if not text:
                text = editor.word_under_cursor().selectedText()
            self._search_widget._line_search.setText(text)
            self._search_widget.find()
        self._search_widget._line_search.setFocus()
        self._search_widget._line_search.selectAll()

    def show_replace(self):
        """Show the status bar with search/replace widget"""
        self.current_status = _STATUSBAR_STATE_REPLACE
        self._replace_widget.setVisible(True)
        self.show_search()
        if self._search_widget._line_search.text():
            self._replace_widget._line_replace.setFocus()


class SearchWidget(QWidget):
    """Search widget component, search for text inside the editor"""

    highlightResultsRequested = pyqtSignal("PyQt_PyObject")

    def __init__(self, parent=None):
        super().__init__(parent)
        hbox = QHBoxLayout(self)
        hbox.setContentsMargins(5, 0, 5, 0)
        # Toggle Buttons
        self._btn_case_sensitive = QPushButton("Aa")
        self._btn_case_sensitive.setToolTip(
            translations.TR_SEARCH_CASE_SENSITIVE)
        self._btn_case_sensitive.setCheckable(True)
        self._btn_case_sensitive.setObjectName("status")
        self._btn_whole_word = QPushButton("WO")
        self._btn_whole_word.setToolTip(translations.TR_SEARCH_WHOLE_WORDS)
        self._btn_whole_word.setCheckable(True)
        self._btn_whole_word.setObjectName("status")
        self._btn_regex = QPushButton(".*")
        self._btn_regex.setToolTip(translations.TR_SEARCH_REGEX)
        self._btn_regex.setCheckable(True)
        self._btn_regex.setObjectName("status")
        self._btn_highlight = QPushButton("\u25A3")
        self._btn_highlight.setCheckable(True)
        self._btn_highlight.setChecked(True)
        self._btn_highlight.setObjectName("status")
        hbox.addWidget(self._btn_case_sensitive)
        hbox.addWidget(self._btn_whole_word)
        hbox.addWidget(self._btn_regex)
        hbox.addWidget(self._btn_highlight)
        # Search line
        self._line_search = TextLine(self)
        self._line_search.setPlaceholderText(translations.TR_LINE_FIND)
        hbox.addWidget(self._line_search)
        # Previous and next search buttons
        self._btn_find_previous = QPushButton(translations.TR_FIND_PREVIOUS)
        hbox.addWidget(self._btn_find_previous)
        self._btn_find_next = QPushButton(translations.TR_FIND_NEXT)
        hbox.addWidget(self._btn_find_next)
        # Connections
        self._line_search.textChanged.connect(self.find)
        self._line_search.returnPressed.connect(self.find_next)
        self._btn_case_sensitive.toggled.connect(self.find)
        self._btn_whole_word.toggled.connect(self.find)
        self._btn_find_next.clicked.connect(self.find_next)
        self._btn_highlight.toggled.connect(self._toggle_highlighting)
        self._btn_find_previous.clicked.connect(self.find_previous)

        IDE.register_service("status_search", self)

    def install(self):
        """Instala los atajos de búsqueda siguiente/anterior."""
        ide = IDE.get_service("ide")
        ui_tools.install_shortcuts(
            self, actions.ACTIONS_STATUS_SEARCH, ide)

    @property
    def search_text(self):
        """Return the text entered by the user"""

        return self._line_search.text()

    @property
    def search_flags(self):
        return (
            self._btn_case_sensitive.isChecked(),
            self._btn_whole_word.isChecked(),
            self._btn_highlight.isChecked()
        )

    def find_next(self):
        self.find(forward=True, rehighlight=False)

    def find_previous(self):
        self.find(backward=True, rehighlight=False)

    def _toggle_highlighting(self, state):
        main_container = IDE.get_service("main_container")
        editor = main_container.get_current_editor()
        if editor is not None:
            cs, wo, _ = self.search_flags
            if state:
                editor.highlight_found_results(self.search_text, cs, wo)
            else:
                editor.clear_found_results()

    @pyqtSlot()
    def find(self, backward=False, forward=False, rehighlight=True):
        """Collect flags and execute search in the editor"""
        main_container = IDE.get_service("main_container")
        editor = main_container.get_current_editor()
        if editor is None:
            return
        cs, wo, highlight = self.search_flags
        index, matches = 0, 0
        found = editor.find_match(self.search_text, cs, wo, backward, forward)
        if found:
            if rehighlight:
                editor.clear_found_results()
                index, matches = editor.highlight_found_results(
                    self.search_text, cs, wo)
        else:
            editor.clear_found_results()
        if matches == 0 and found:
            index, matches = editor._get_find_index_results(
                self.search_text, cs, wo)
            matches = len(matches)
            if index == 1:
                ide = IDE.get_service("ide")
                ide.show_message(translations.TR_SEARCH_FROM_TOP)
        self._line_search.counter.update_count(
            index, matches, len(self.search_text) > 0)


class ReplaceWidget(QWidget):
    """Replace widget to find and replace occurrences of words in editor"""

    def __init__(self, parent=None):
        QWidget.__init__(self, parent)
        hbox = QHBoxLayout(self)
        hbox.setContentsMargins(5, 0, 5, 0)
        self._line_replace = TextLine()
        self._line_replace.setPlaceholderText(translations.TR_LINE_REPLACE)
        self._line_replace._mode = _STATUSBAR_STATE_REPLACE
        hbox.addWidget(self._line_replace)
        self._btn_replace = QPushButton(translations.TR_LINE_REPLACE)
        hbox.addWidget(self._btn_replace)
        self._btn_replace_all = QPushButton(translations.TR_REPLACE_ALL)
        hbox.addWidget(self._btn_replace_all)
        self._btn_replace_selection = QPushButton(
            translations.TR_REPLACE_SELECTION)
        hbox.addWidget(self._btn_replace_selection)

        self._btn_replace.clicked.connect(self._replace)
        self._btn_replace_all.clicked.connect(self._replace_all)
        self._btn_replace_selection.clicked.connect(self._replace_selection)
        self._line_replace.returnPressed.connect(self._replace)

        IDE.register_service("status_replace", self)

    def _replace(self):
        """Replace one occurrence of the word"""

        status_search = IDE.get_service("status_search")
        cs, wo, highlight = status_search.search_flags
        main_container = IDE.get_service("main_container")
        editor_widget = main_container.get_current_editor()
        editor_widget.replace_match(
            status_search.search_text, self._line_replace.text(), cs, wo)

    def _replace_selection(self):
        """Replace the occurrences of the word in the selected blocks"""
        self._replace_all(selected=True)

    def _replace_all(self, selected=False):
        """Replace all the occurrences of the word"""

        status_search = IDE.get_service("status_search")
        cs, wo, highlight = status_search.search_flags
        main_container = IDE.get_service("main_container")
        editor_widget = main_container.get_current_editor()
        editor_widget.replace_all(
            status_search.search_text, self._line_replace.text(), cs, wo)
        editor_widget.extra_selections.remove("find")


class TextLine(QLineEdit):
    """ Special Line Edit component for handle searches """

    def __init__(self, parent=None):
        QLineEdit.__init__(self, parent)
        self.counter = ui_tools.LineEditCount(self)
        self._mode = _STATUSBAR_STATE_SEARCH
        self.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress:
            if self._mode == _STATUSBAR_STATE_SEARCH:
                status_replace = IDE.get_service("status_replace")
                if event.key() == Qt.Key.Key_Tab and status_replace.isVisible():
                    status_replace._line_replace.setFocus()
                    return True
        return super().eventFilter(obj, event)


# Register StatusBar
status_bar = _StatusBar()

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

"""Minimapa del editor.

El original dibujaba un QScintilla con zoom -10 sobre el borde derecho;
este editor es QPlainTextEdit, así que el minimapa es un widget lateral
(derecho) del sistema de side widgets: una barra por línea coloreada por
su contenido y un indicador del área visible. Clic o arrastre salta a
esa parte del documento.
"""

from PyQt6.QtWidgets import QSizePolicy

from PyQt6.QtGui import QPainter
from PyQt6.QtGui import QColor

from PyQt6.QtCore import QSize
from PyQt6.QtCore import Qt
from PyQt6.QtCore import QRectF

from ninja_ide.gui.editor.side_area import SideWidget

WIDTH = 90
# Con documentos enormes el mapa pierde sentido y pintar bloque a bloque
# se vuelve caro: por encima de este límite se dibujan barras uniformes.
MAX_DETAILED_BLOCKS = 5000

# Colores por tipo de línea (se derivan del tema en el primer paint).
COMMENT_COLOR = QColor("#6a737d")
STRING_COLOR = QColor("#98c379")
KEYWORD_COLOR = QColor("#e06c75")
DEFAULT_COLOR = QColor("#9da5b4")
BACKGROUND = QColor("#1a1c22")


def block_color(text):
    """Color de la barra de una línea según su contenido (función pura)."""
    stripped = text.lstrip()
    if not stripped:
        return BACKGROUND
    if stripped.startswith("#"):
        return COMMENT_COLOR
    if stripped[0] in ('"', "'"):
        return STRING_COLOR
    if stripped.startswith(("@", "def ", "class ", "import ", "from ",
                            "async def ")):
        return KEYWORD_COLOR
    return DEFAULT_COLOR


class MiniMap(SideWidget):
    """Vista reducida del documento, anclada al borde derecho del editor."""

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

    def on_register(self):
        editor = self._neditor
        editor.updateRequest.connect(self.update)
        editor.verticalScrollBar().valueChanged.connect(
            lambda _value: self.update())
        editor.blockCountChanged.connect(self.update)

    def sizeHint(self):
        return QSize(WIDTH, 0)

    def _pixels_per_block(self):
        blocks = max(1, self._neditor.blockCount())
        return max(1.0, self.height() / blocks)

    def _viewport_rect(self):
        """Rectángulo del área visible del editor en coordenadas del mapa."""
        editor = self._neditor
        first = editor.firstVisibleBlock()
        block_number = first.blockNumber()
        visible_blocks = editor.height() / max(
            1.0, editor.fontMetrics().lineSpacing())
        ppl = self._pixels_per_block()
        y = block_number * ppl
        height = visible_blocks * ppl
        return QRectF(1.5, y, WIDTH - 4, height)

    def _block_at_y(self, y):
        blocks = self._neditor.blockCount()
        index = int(y / self._pixels_per_block())
        return max(0, min(blocks - 1, index))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), BACKGROUND)

        document = self._neditor.document()
        blocks = document.blockCount()
        ppl = self._pixels_per_block()

        detailed = blocks <= MAX_DETAILED_BLOCKS
        block = document.firstBlock()
        y = 0.0
        while block.isValid():
            if y > event.rect().bottom():
                break
            if y + ppl >= event.rect().top():
                color = block_color(block.text()) if detailed \
                    else DEFAULT_COLOR
                painter.fillRect(QRectF(3.0, y, WIDTH - 8.0, ppl), color)
            block = block.next()
            y += ppl

        # Indicador del área visible
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 46))
        painter.drawRoundedRect(self._viewport_rect(), 3.0, 3.0)
        painter.end()

    def mousePressEvent(self, event):
        self._jump(event.position().y())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._jump(event.position().y())

    def _jump(self, y):
        """Lleva el cursor a la línea del mapa pulsada y la centra."""
        editor = self._neditor
        document = editor.document()
        block = document.findBlockByNumber(self._block_at_y(y))
        if block.isValid():
            cursor = editor.textCursor()
            cursor.setPosition(block.position())
            editor.setTextCursor(cursor)
            editor.centerCursor()

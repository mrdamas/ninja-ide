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

from collections import OrderedDict


class SideWidgetManager(object):
    """Manages side widgets"""

    def __init__(self, neditor):
        self.__widgets = OrderedDict()
        self.__right_widgets = OrderedDict()
        self._neditor = neditor
        self.__width = 0

        neditor.blockCountChanged.connect(self.update_viewport)
        neditor.updateRequest.connect(self._update)

    def add(self, Widget):
        """Installs a widget on left area of the editor"""

        widget_obj = Widget()
        self.__widgets[widget_obj.object_name] = widget_obj
        widget_obj.register(self._neditor)
        self.update_viewport()
        return widget_obj

    def add_right(self, Widget):
        """Installs a widget on the right area of the editor (minimap)."""

        widget_obj = Widget()
        self.__right_widgets[widget_obj.object_name] = widget_obj
        widget_obj.register(self._neditor)
        self.update_viewport()
        return widget_obj

    def get(self, object_name):
        """Returns a side widget instance"""

        widget = self.__widgets.get(object_name)
        if widget is None:
            widget = self.__right_widgets.get(object_name)
        return widget

    def remove(self, object_name):
        widget = self.get(object_name)
        if widget is None:
            return
        self.__widgets.pop(object_name, None)
        self.__right_widgets.pop(object_name, None)
        widget.setParent(None)
        widget.deleteLater()

    def _update(self):
        for widget in self:
            widget.update()

    def __iter__(self):
        for widget in self.__widgets.values():
            yield widget
        for widget in self.__right_widgets.values():
            yield widget

    def __len__(self):
        return len(self.__widgets) + len(self.__right_widgets)

    def update_viewport(self):
        """Recalculates geometry for all the side widgets"""

        total_width = 0
        for widget in self.__widgets.values():
            if not widget.isVisible():
                continue
            total_width += widget.sizeHint().width()
        right_width = 0
        for widget in self.__right_widgets.values():
            if not widget.isVisible():
                continue
            right_width += widget.sizeHint().width()
        self._neditor.setViewportMargins(total_width, 0, right_width, 0)

    def resize(self):
        """Resize all side widgets"""

        cr = self._neditor.contentsRect()
        current_x = cr.left()
        top = cr.top()
        height = cr.height()
        left = 0
        for widget in self.__widgets.values():
            size_hint = widget.sizeHint()
            width = size_hint.width()
            widget.setGeometry(current_x + left, top, width, height)
            left += size_hint.width()
        # Widgets del lado derecho: apilados desde el borde derecho
        # hacia la izquierda (el minimapa pegado al borde del editor).
        right = 0
        for widget in self.__right_widgets.values():
            width = widget.sizeHint().width()
            widget.setGeometry(cr.right() - right - width, top,
                               width, height)
            right += width
        self.__width = left

    @property
    def width(self):
        return self.__width

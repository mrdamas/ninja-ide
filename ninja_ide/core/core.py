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

import sys
import os
import signal

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtCore import QCoreApplication
from PyQt6.QtGui import QGuiApplication

from ninja_ide.core import cliparser

PR_SET_NAME = 15
PROCNAME = b"ninja-ide"


def run_ninja():
    """First obtain the execution args and create the resources folder."""
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    # Change the process name only for linux yet
    is_linux = sys.platform == "darwin" or sys.platform == "win32"
    if is_linux:
        try:
            import ctypes
            libc = ctypes.cdll.LoadLibrary('libc.so.6')
            # Set the application name
            libc.prctl(PR_SET_NAME, b"%s\0" % PROCNAME, 0, 0, 0)
        except OSError:
            print("The process couldn't be renamed'")
    filenames, projects_path, extra_plugins, linenos, log_level, log_file = \
        cliparser.parse()

    # Create the QApplication object before using the
    # Qt modules to avoid warnings
    from ninja_ide.core import settings
    # Qt6 always enables high-DPI scaling; Qt.AA_EnableHighDpiScaling and
    # settings.HDPI no longer have an effect (attribute removed in Qt6).
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)

    app = QApplication(sys.argv)
    from ninja_ide import resources
    resources.create_home_dir_structure()
    # Registrar los recursos Qt compilados (nresources.qrc): sin esto, las
    # entradas que no pasan por ninja_ide.setup_and_run() dejan el qrc vacio
    # y el QML no puede abrir qrc:/help/locator (imagen de ayuda del locator).
    from ninja_ide import nresources  # noqa

    # Load Logger
    from ninja_ide.tools.logger import NinjaLogger
    NinjaLogger.argparse(log_level, log_file)

    # Load Settings
    settings.load_settings()
    if settings.CUSTOM_SCREEN_RESOLUTION:
        os.environ["QT_SCALE_FACTOR"] = settings.CUSTOM_SCREEN_RESOLUTION
    from ninja_ide import ninja_style
    from PyQt6.QtCore import QSettings as _QSettings
    _theme_name = _QSettings().value(
        'preferences/interface/theme', 'Ninja Rojo', type=str)
    app.setStyle(ninja_style.NinjaStyle(resources.load_theme(_theme_name)))

    # Load icon font
    from ninja_ide.gui.icon_manager import icon  # noqa

    from ninja_ide import gui
    # Start the UI
    gui.start_ide(app, filenames, projects_path, extra_plugins, linenos)

    # Puente MCP (control del IDE por IA): solo con NINJA_MCP activo.
    # Ver docs/MCP.md
    from ninja_ide.core import mcp_bridge
    mcp_bridge.maybe_start()

    exit_code = app.exec()
    # Destruir widgets e hilos con la aplicacion aun viva: si quedan vivos,
    # PyQt6 los destruye en Py_FinalizeEx en orden arbitrario y ahi la
    # destruccion de un QQuickWidget revienta dentro de Qt (SIGSEGV en
    # QQuickRenderControlPrivate::windowDestroyed).
    _shutdown(app)
    sys.exit(exit_code)


def _shutdown(app):
    """Apaga hilos y widgets de forma determinista antes de salir."""
    from PyQt6.QtCore import QUrl
    from PyQt6.QtQuickWidgets import QQuickWidget

    # 0. El puente MCP (si está activo) antes que nada.
    from ninja_ide.core import mcp_bridge
    mcp_bridge.shutdown()

    # 1. El escaneo de interpretes corre en un QThread; debe terminar
    #    antes de destruir cualquier cosa.
    from ninja_ide.gui.ide import IDE
    interpreter = IDE.get_service("interpreter")
    shutdown = getattr(interpreter, "shutdown", None)
    if callable(shutdown):
        shutdown()

    # 2. Destruir primero las vistas QML (QQuickWidget: ventana offscreen
    #    + QQuickRenderControl) y solo despues sus padres, con Qt sano.
    tops = list(app.topLevelWidgets())
    views = []
    for top in tops:
        if isinstance(top, QQuickWidget):
            views.append(top)
        views.extend(top.findChildren(QQuickWidget))
    for view in views:
        view.setSource(QUrl())
        view.deleteLater()
    app.processEvents()

    for top in tops:
        top.close()
        top.deleteLater()
    app.processEvents()

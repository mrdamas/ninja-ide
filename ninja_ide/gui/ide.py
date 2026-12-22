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

from collections.abc import Callable

from PyQt6.QtWidgets import QDialog
from PyQt6.QtWidgets import QMainWindow
from PyQt6.QtWidgets import QMessageBox
from PyQt6.QtWidgets import QToolTip

from PyQt6.QtGui import QFont

from PyQt6.QtCore import QSettings
from PyQt6.QtCore import Qt
from PyQt6.QtCore import QPointF
from PyQt6.QtCore import QSizeF
from PyQt6.QtCore import pyqtSignal

from PyQt6.QtNetwork import QLocalServer

from ninja_ide import resources
from ninja_ide import translations
from ninja_ide.core.file_handling import nfilesystem
from ninja_ide.core import settings
from ninja_ide.core import nsettings
from ninja_ide.core import ipc
from ninja_ide.core import interpreter_service

from ninja_ide.gui import actions
from ninja_ide.gui import notification
from ninja_ide.gui.editor import neditable
from ninja_ide.gui.explorer import nproject
from ninja_ide.gui.dialogs import about_ninja
from ninja_ide.gui.dialogs import session_manager
from ninja_ide.gui.dialogs import unsaved_files
from ninja_ide.gui.dialogs.preferences import preferences
from ninja_ide.tools import ui_tools

###############################################################################
# LOGGER INITIALIZE
###############################################################################

from ninja_ide.tools.logger import NinjaLogger

logger = NinjaLogger('ninja_ide.gui.ide')

###############################################################################
# IDE: MAIN CONTAINER
###############################################################################


class IDE(QMainWindow):
    """This class is like the Sauron's Ring:
    One ring to rule them all, One ring to find them,
    One ring to bring them all and in the darkness bind them.

    This Class knows all the containers, and its know by all the containers,
    but the containers don't need to know between each other, in this way we
    can keep a better api without the need to tie the behaviour between
    the widgets, and let them just consume the 'actions' they need."""

###############################################################################
# SIGNALS
###############################################################################
    goingDown = pyqtSignal()
    filesAndProjectsLoaded = pyqtSignal()

    __IDESERVICES = {}
    __IDECONNECTIONS = {}
    __IDESHORTCUTS = {}
    __IDEBARCATEGORIES = {}
    __IDEMENUS = {}
    __IDETOOLBAR = {}
    # CONNECTIONS structure:
    # On modify add: {connected: True}
    __instance = None
    __created = False

    def __init__(self, start_server=False):
        QMainWindow.__init__(self)
        self.setWindowTitle('NINJA-IDE {Ninja-IDE Is Not Just Another IDE}')
        self.setMinimumSize(750, 500)
        QToolTip.setFont(QFont(settings.FONT.family(), 10))
        # Load the size and the position of the main window
        self.load_window_geometry()
        # Editables
        self.__neditables = {}
        # Filesystem
        self.filesystem = nfilesystem.NVirtualFileSystem()
        # Interpreter service
        self.interpreter = interpreter_service.InterpreterService()
        # Sessions handler
        self._session_manager = session_manager.SessionsManager(self)
        # Cargar las sesiones nombradas guardadas: sin esto el diálogo
        # arrancaba vacío aunque hubiera sesiones persistidas en disco.
        self._session_manager.install()
        IDE.register_service("session_manager", self._session_manager)
        self._session = None
        # Opacity
        self.opacity = settings.MAX_OPACITY
        # ToolBar
        # # Set toggleViewAction text and tooltip
        # Notificator
        self.notification = notification.Notification(self)

        # Plugin Manager
        # CHECK ACTIVATE PLUGINS SETTING
        #    'misc': plugin_services.MiscContainerService(self.misc)}
        # self.plugin_manager = plugin_manager.PluginManager(resources.PLUGINS,
        #                                                   serviceLocator)
        # load all plugins!

        # Tray Icon

        # TODO:
        #            QKeySequence(Qt.CTRL + Qt.ALT + key), self, i)
        #            QKeySequence(Qt.ALT + key), self, i)
        #       QKeySequence(Qt.ALT + Qt.Key_0), self, 10)

        # Register menu categories
        IDE.register_bar_category(translations.TR_MENU_FILE, 100)
        IDE.register_bar_category(translations.TR_MENU_EDIT, 110)
        IDE.register_bar_category(translations.TR_MENU_VIEW, 120)
        IDE.register_bar_category(translations.TR_MENU_SOURCE, 130)
        IDE.register_bar_category(translations.TR_MENU_PROJECT, 140)
        IDE.register_bar_category(translations.TR_MENU_EXTENSIONS, 150)
        IDE.register_bar_category(translations.TR_MENU_ABOUT, 160)
        # Register General Menu Items
        ui_tools.install_shortcuts(self, actions.ACTIONS_GENERAL, self)
        self._build_top_bar()
        self._build_status_bar_v4()
        self.register_service("ide", self)
        self.register_service("interpreter", self.interpreter)
        self.register_service("filesystem", self.filesystem)
        self.toolbar = IDE.get_service("toolbar")
        # Register signals connections
        connections = (
            {
                "target": "main_container",
                "signal_name": "fileSaved",
                "slot": self.show_message
            },
            {
                "target": "main_container",
                "signal_name": "currentEditorChanged",
                "slot": self.change_window_title
            },
            {
                "target": "main_container",
                "signal_name": "openPreferences",
                "slot": self.show_preferences
            },
            {
                "target": "main_container",
                "signal_name": "currentEditorChanged",
                "slot": self._change_item_in_project
            },
            {
                "target": "main_container",
                "signal_name": "allFilesClosed",
                "slot": self.change_window_title
            },
            {
                "target": "projects_explorer",
                "signal_name": "activeProjectChanged",
                "slot": self.change_window_title
            }
        )
        self.register_signals('ide', connections)
        #    {'target': 'main_container',
        #    {'target': 'main_container',
        #    {'target': 'explorer_container',
        #    {'target': 'explorer_container',
        # Central Widget MUST always exists
        self.central = IDE.get_service('central_container')
        self.setCentralWidget(self.central)
        # Install Services
        for service_name in self.__IDESERVICES:
            self.install_service(service_name)
        IDE.__created = True
        # Place Status Bar
        main_container = IDE.get_service('main_container')
        status_bar = IDE.get_service('status_bar')
        self._apply_statusbar_theme(status_bar)
        self._build_activity_bar()
        self._build_ai_panel()
        main_container.add_status_bar(status_bar)
        # Load Menu Bar
        menu_bar = IDE.get_service('menu_bar')
        if menu_bar:
            # These two are the same service, I think that's ok
            menu_bar.load_menu(self)
            menu_bar.load_toolbar(self)
        # Submenú Theme (Extensions) con los temas vivos (base + usuario)
        self.refresh_theme_menu()

        # Start server if needed
        self.s_listener = None
        if start_server:
            self.s_listener = QLocalServer()
            self.s_listener.listen("ninja_ide")
            self.s_listener.newConnection.connect(self._process_connection)

        # Load interpreters
        self.load_interpreters()

        IDE.__instance = self

    def _change_item_in_project(self, filename):
        project_explorer = IDE.get_service("projects_explorer")
        if project_explorer is not None:
            project_explorer.set_current_item(filename)

    @classmethod
    def get_service(cls, service_name):
        """Return the instance of a registered service."""

        service = cls.__IDESERVICES.get(service_name, None)
        if service is None:
            logger.debug("Service '{}' unregistered".format(service_name))
        return service

    def get_menuitems(self):
        """Return a dictionary with the registered menu items."""
        return IDE.__IDEMENUS  #

    def get_bar_categories(self):
        """Get the registered Categories for the Application menus."""
        return IDE.__IDEBARCATEGORIES

    def get_toolbaritems(self):
        """Return a dictionary with the registered menu items."""
        return IDE.__IDETOOLBAR

    @classmethod
    def register_service(cls, service_name, obj):
        """Register a service providing the service name and the instance."""
        cls.__IDESERVICES[service_name] = obj
        if cls.__created:
            cls.__instance.install_service(service_name)

    def install_service(self, service_name):
        """ Activate the registered service """

        obj = IDE.__IDESERVICES.get(service_name, None)
        func = getattr(obj, 'install', None)
        if isinstance(func, Callable):
            func()
        self._connect_signals()

    def place_me_on(self, name, obj, region="central", top=False):
        """Place a widget in some of the areas in the IDE.
        @name: id to access to that widget later if needed.
        @obj: the instance of the widget to be placed.
        @region: the area where to put the widget [central, lateral]
        @top: place the widget as the first item in the split."""
        self.central.add_to_region(name, obj, region, top)

    @classmethod
    def register_signals(cls, service_name, connections):
        """Register all the signals that a particular service wants to be
        attached of.
        @service_name: id of the service
        @connections: list of dictionaries for the connection with:
            - 'target': 'the_other_service_name',
            - 'signal_name': 'name of the signal in the other service',
            - 'slot': function object in this service"""
        cls.__IDECONNECTIONS[service_name] = connections
        if cls.__created:
            cls.__instance._connect_signals()

    def _connect_signals(self):
        """Connect the signals between the different services."""
        for service_name in IDE.__IDECONNECTIONS:
            connections = IDE.__IDECONNECTIONS[service_name]
            for connection in connections:
                if connection.get('connected', False):
                    continue
                target = IDE.__IDESERVICES.get(
                    connection['target'], None)
                slot = connection['slot']
                signal_name = connection['signal_name']
                if target and isinstance(slot, Callable):
                    # FIXME:
                    sl = getattr(target, signal_name, None)

                    if sl is not None:
                        sl.connect(slot)
                        connection['connected'] = True

                    # print("Falta conectar {} a {}".format(signal_name,
                    #                                      slot.__name__))

    @classmethod
    def register_shortcut(cls, shortcut_name, shortcut, action=None):
        """ Register a shortcut and action """

        cls.__IDESHORTCUTS[shortcut_name] = (shortcut, action)

    @classmethod
    def register_menuitem(cls, menu_action, section, weight):
        """Register a QAction or QMenu in the IDE to be loaded later in the
        menubar using the section(string) to define where is going to be
        contained, and the weight define the order where is going to be
        placed.
        @menu_action: QAction or QMenu
        @section: String (name)
        @weight: int"""
        cls.__IDEMENUS[menu_action] = (section, weight)

    @classmethod
    def register_toolbar(cls, action, section, weight):
        """Register a QAction in the IDE to be loaded later in the
        toolbar using the section(string) to define where is going to be
        contained, and the weight define the order where is going to be
        placed.
        @action: QAction
        @section: String (name)
        @weight: int"""
        cls.__IDETOOLBAR[action] = (section, weight)

    @classmethod
    def register_bar_category(cls, category_name, weight):
        """Register a Menu Category to be created with the proper weight.
        @category_name: string
        @weight: int"""
        cls.__IDEBARCATEGORIES[category_name] = weight

    @classmethod
    def update_shortcut(cls, shortcut_name):
        """Update all the shortcuts of the application."""
        short = resources.get_shortcut
        shortcut, action = cls.__IDESHORTCUTS.get(shortcut_name)
        if shortcut:
            shortcut.setKey(short(shortcut_name))
        if action:
            action.setShortcut(short(shortcut_name))

    def get_or_create_nfile(self, filename):
        """For convenience access to files from ide"""
        return self.filesystem.get_file(nfile_path=filename)

    def get_editable(self, nfile=None):
        return self.__neditables.get(nfile)

    def get_or_create_editable(self, filename="", nfile=None):
        if nfile is None:
            nfile = self.filesystem.get_file(nfile_path=filename)
        editable = self.__neditables.get(nfile)
        if editable is None:
            editable = neditable.NEditable(nfile)
            editable.fileClosing['PyQt_PyObject'].connect(
                self._unload_neditable)
            self.__neditables[nfile] = editable
        return editable

    def _unload_neditable(self, editable):
        self.__neditables.pop(editable.nfile)
        editable.nfile.deleteLater()
        editable.editor.deleteLater()
        editable.deleteLater()

    @property
    def opened_files(self):
        return tuple(self.__neditables.keys())

    def get_project_for_file(self, filename):
        project = None
        if filename:
            project = self.filesystem.get_project_for_file(filename)
        return project

    def create_project(self, path):
        nproj = nproject.NProject(path)
        self.filesystem.open_project(nproj)
        return nproj

    def close_project(self, project_path):
        self.filesystem.close_project(project_path)

    def get_projects(self):
        return self.filesystem.get_projects()

    def get_current_project(self):
        current_project = None
        projects = self.filesystem.get_projects()
        for project in projects:
            if projects[project].is_current:
                current_project = projects[project]
                break
        return current_project

    def get_interpreters(self):
        return self.interpreter.get_interpreters()

    def get_interpreter(self, path):
        return self.interpreter.get_interpreter(path)

    def set_interpreter(self, path):
        self.interpreter.set_interpreter(path)

    def load_interpreters(self):
        self.interpreter.load()

    @classmethod
    def select_current(cls, widget):
        """Show the widget with a 4px lightblue border line."""
        widget.setProperty("highlight", True)
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    @classmethod
    def unselect_current(cls, widget):
        """Remove the 4px lightblue border line from the widget."""
        widget.setProperty("highlight", False)
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    def _close_tray_icon(self):
        """Close the System Tray Icon."""
        self.trayIcon.hide()
        self.trayIcon.deleteLater()

    #    """Change the tabs of the current TabWidget using alt+numbers."""

    def _process_connection(self):
        """Read the ipc input from another instance of ninja."""
        connection = self.s_listener.nextPendingConnection()
        connection.waitForReadyRead()
        data = connection.readAll()
        connection.close()
        if data:
            files, projects = str(data).split(ipc.project_delimiter, 1)
            files = [(x.split(':')[0], int(x.split(':')[1]))
                     for x in files.split(ipc.file_delimiter)]
            projects = projects.split(ipc.project_delimiter)
            self.load_session_files_projects(files, [], projects, None)

    def fullscreen_mode(self):
        """Change to fullscreen mode."""
        if self.isFullScreen():
            self.showMaximized()
        else:
            self.showFullScreen()

    def change_toolbar_visibility(self):
        """Switch the toolbar visibility"""
        if self.toolbar.isVisible():
            self.toolbar.hide()
        else:
            self.toolbar.show()

    def change_toolsdock_visibility(self):
        """Switch the tools dock visibility"""
        tools_dock = IDE.get_service("tools_dock").buttons_widget
        if tools_dock.isVisible():
            tools_dock.hide()
        else:
            tools_dock.show()

    def load_external_plugins(self, paths):
        """Carga plugins externos pasados por línea de comandos (--plugin).

        El motor de plugins está diferido (ver 07.8 del backlog): el
        PluginManager no se instancia en el IDE todavía. El método existe
        para el día que se reviva, sin reventar si alguien lo invoca.
        """
        if getattr(self, "plugin_manager", None) is None:
            logger.warning("El motor de plugins no está activo todavía: "
                           "ignorando %s", paths)
            return
        for path in paths:
            self.plugin_manager.add_plugin_dir(path)
        # load all plugins!
        self.plugin_manager.discover()
        self.plugin_manager.load_all()

    def _last_tab_closed(self):
        """
        Called when the last tasb is closed
        """
        self.explorer.cleanup_tabs()

    def show_preferences(self):
        """Open the Preferences Dialog."""
        pref = preferences.Preferences(self)
        pref.setModal(True)
        # Delete the dialog once closed so it does not linger (as a child of
        # the main window) until application teardown, which can crash while
        # Qt tears down its widgets in a bad order.
        pref.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        pref.show()

    def load_session_files_projects(self, files, projects, current_file):
        """Load the files and projects from previous session."""
        # Load projects
        projects_explorer = IDE.get_service('projects_explorer')
        if projects_explorer is not None:
            projects_explorer.load_session_projects(projects)
        # Load files
        main_container = IDE.get_service('main_container')
        for path, cursor_pos in files:
            line, col = cursor_pos
            main_container.open_file(path, line, col)
        if current_file:
            main_container.open_file(current_file)
        self.filesAndProjectsLoaded.emit()
        #            main_container.open_file(fileData[0], line, col,
        #                                     ignore_checkers=ignore_checkers)

    #         self.disconnect(self.explorer, SIGNAL("projectOpened(QString)"),
    #             self._set_editors_project_data)

    def __get_session(self):
        return self._session

    def __set_session(self, sessionName):
        self._session = sessionName
        if self._session is not None:
            self.setWindowTitle(translations.TR_SESSION_IDE_HEADER %
                                {'session': self._session})
        else:
            self.setWindowTitle(
                'NINJA-IDE {Ninja-IDE Is Not Just Another IDE}')

    Session = property(__get_session, __set_session)

    def change_window_title(self, text=""):
        """Change the title of the Application

        display_name - [project] - {session} - NINJA-IDE
        """
        title = []
        main_container = self.get_service("main_container")
        neditor = main_container.get_current_editor()
        if neditor is not None:
            nfile = neditor.nfile
            title.append(nfile.display_name)
        nproject = self.get_current_project()
        if nproject is not None:
            title.append("[" + nproject.name + "]")

        session = self._session_manager.current_session
        if session is not None:
            title.append(translations.TR_SESSION_IDE_HEADER.format(session))

        title.append("NINJA-IDE")
        formated_list = ["{}" for _ in title]
        self.setWindowTitle(" - ".join(formated_list).format(*title))

    def wheelEvent(self, event):
        """Change the opacity of the application."""
        if event.modifiers() == Qt.KeyboardModifier.ShiftModifier:
            if event.angleDelta().y() == 120 and self.opacity < settings.MAX_OPACITY:
                self.opacity += 0.1
            elif event.angleDelta().y() == -120 and self.opacity > settings.MIN_OPACITY:
                self.opacity -= 0.1
            self.setWindowOpacity(self.opacity)
            event.ignore()
        else:
            QMainWindow.wheelEvent(self, event)

    @classmethod
    def ninja_settings(cls):
        qsettings = QSettings(resources.SETTINGS_PATH, QSettings.Format.IniFormat)
        return qsettings

    @classmethod
    def editor_settings(cls):
        qsettings = nsettings.NSettings(resources.SETTINGS_PATH)
        main_container = cls.get_service("main_container")
        # Connect valueChanged signal to _editor_settings_changed slot
        qsettings.valueChanged.connect(main_container._editor_settings_changed)
        return qsettings

    @classmethod
    def data_settings(cls):
        qsettings = QSettings(
            resources.DATA_SETTINGS_PATH, QSettings.Format.IniFormat)
        return qsettings

    # @classmethod
    #    qsettings = nsettings.NSettings(resources.SETTINGS_PATH, qobject,
    #                                    prefix="ns")
    #        qsettings.valueChanged['PyQt_PyObject',
    #                               'QString',
    #                               'PyQt_PyObject'].connect(
    #                                   cls.__instance._settings_value_changed)

    # @classmethod
    #    qsettings = nsettings.NSettings(resources.DATA_SETTINGS_PATH,
    #                                    prefix="ds")
    #        qsettings.valueChanged['PyQt_PyObject',
    #                               'QString',
    #                               'PyQt_PyObject'].connect(
    #                                   cls.__instance._settings_value_changed)

    def save_settings(self):
        """
        Save the settings before the application is closed with QSettings.

        Info saved: files and projects opened,
        windows state(size and position).
        """

        data_settings = IDE.data_settings()
        ninja_settings = IDE.ninja_settings()
        # Remove swap files
        #         # A new file does not have a swap file

        # Misma clave que escribe la página General de Preferencias
        # (ide/loadFiles en ninja_settings): antes se leía de data_settings,
        # donde nada escribe, y el toggle de «cargar última sesión» no tenía
        # efecto alguno.
        if IDE.ninja_settings().value("ide/loadFiles", True, type=bool):
            # Get opened projects
            projects_obj = self.filesystem.get_projects()
            projects = [projects_obj[project].path for project in projects_obj]
            data_settings.setValue("lastSession/projects", projects)
            # Opened files
            files_info = []
            if self.opened_files:
                for nfile in self.opened_files:
                    if nfile.is_new_file:
                        continue
                    editable = self.get_editable(nfile)
                    files_info.append((
                        nfile.file_path, editable.editor.cursor_position))
            data_settings.setValue("lastSession/openedFiles", files_info)

        main_container = self.get_service("main_container")
        neditor = main_container.get_current_editor()
        # Current opened file
        current_file = ''
        if neditor is not None:
            current_file = neditor.file_path
        data_settings.setValue('lastSession/currentFile', current_file)
        # Save toolbar visibility
        # ninja_settings.setValue('window/hide_toolbar',
        #                         not self.toolbar.isVisible())
        # Save window state
        if self.isMaximized():
            ninja_settings.setValue("window/maximized", True)
        else:
            ninja_settings.setValue("window/maximized", False)
            ninja_settings.setValue("window/size", self.size())
            ninja_settings.setValue("window/pos", self.pos())
        #        files_info.append([path,
        #                          editable.editor.cursor_position,
        #                          stat_value])
        #        data_qsettings.setValue(
        # 'lastSession/currentFile', current_file)
        recent_files = main_container.last_opened_files
        data_settings.setValue("lastSession/recentFiles", recent_files)
        #     "lastSession/recentFiles", list(main_container.last_opened_files))
        #    data_qsettings.setValue('lastSession/recentFiles',
        #                            settings.LAST_OPENED_FILES)
        # qsettings.setValue('preferences/editor/bookmarks',
        #                   settings.BOOKMARKS)
        # qsettings.setValue('preferences/editor/breakpoints',
        #                   settings.BREAKPOINTS)

        # Session
        #         self,
        #         translations.TR_SESSION_ACTIVE_IDE_CLOSING_TITLE,
        #         (translations.TR_SESSION_ACTIVE_IDE_CLOSING_BODY %
        #             {'session': self.Session}),
        #         QMessageBox.Yes, QMessageBox.No)
        #         session_manager.SessionsManager.save_session_data(
        #             self.Session, self)
        # qsettings.setValue('preferences/general/toolbarArea',
        # self.toolBarArea(self.toolbar))
        interpreter = self.interpreter.current.exec_path
        data_settings.setValue("ide/interpreter", interpreter)

    def activate_profile(self):
        """Show the Session Manager dialog."""
        # pass
        self._session_manager.show()

    def deactivate_profile(self):
        """Close the Session Session."""
        pass

    def load_window_geometry(self):
        """Load from QSettings the window size of Ninja IDE"""
        qsettings = QSettings(resources.SETTINGS_PATH, QSettings.Format.IniFormat)
        if qsettings.value("window/maximized", True, type=bool):
            self.setWindowState(Qt.WindowState.WindowMaximized)
        else:
            self.resize(qsettings.value("window/size", QSizeF(800, 600)))
            self.move(qsettings.value("window/pos", QPointF(100, 100)))

    def _get_unsaved_files(self):
        """Return a list with the nfiles modified but not saved yet."""
        unsaved = []
        files = self.opened_files
        for f in files:
            editable = self.__neditables.get(f)
            if editable is not None and editable.editor.is_modified:
                unsaved.append(f)
        return unsaved

    def _save_unsaved_files(self, files):
        """Save the files from the paths in the array."""
        for f in files:
            editable = self.get_or_create_editable(nfile=f)
            editable.ignore_checkers = True
            editable.save_content()

    def closeEvent(self, event):
        """Pregunta por los archivos sin guardar antes de cerrar.

        El original tenía este diálogo definido pero desconectado: cerrar
        el IDE descartaba los cambios en silencio. Si el usuario cancela
        la salida se ignora el evento y el IDE sigue abierto.
        """
        unsaved = self._get_unsaved_files()
        if unsaved:
            dialog = unsaved_files.UnsavedFilesDialog(
                [(nfile.display_name, nfile) for nfile in unsaved], self)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                event.ignore()
                return
            if not dialog.discard_all:
                try:
                    self._save_unsaved_files(dialog.files_to_save())
                except Exception as reason:
                    logger.error("No se pudieron guardar los archivos al "
                                 "salir: %s", reason)
                    QMessageBox.warning(
                        self,
                        translations.TR_SAVE_FILE_ERROR_TITLE,
                        translations.TR_SAVE_FILE_ERROR_BODY)
                    event.ignore()
                    return
        elif settings.CONFIRM_EXIT:
            # Preferencias General → «Confirm Exit»: sin cambios pendientes
            # se pregunta antes de salir (con cambios, el diálogo anterior
            # ya pide confirmación).
            answer = QMessageBox.question(
                self, translations.TR_EXIT, translations.TR_QUIT_CONFIRM,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes)
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        # Saves some global settings before closing.
        self.save_settings()
        self.goingDown.emit()
        # close python documentation server (if running)
        # Shutdown PluginManager
        super(IDE, self).closeEvent(event)

    #     # TODO: Check if the Plugin Error dialog can be improved
    #         # show the dialog

    def show_message(self, message, duration=1800):
        """Show status message."""
        self.notification.set_message(message, duration)
        self.notification.show()

    #     """Open the Plugins Manager to install/uninstall plugins."""

    #     """Open the Language Manager to install/uninstall languages."""

    #     """Open the Schemes Manager to install/uninstall schemes."""

    # --- Chrome variante 4 (ADR-006): barra superior + píldora ninja ---

    def _shuriken_pixmap(self, angle=0, size=22, color="#E00000"):
        """Draw the ninja shuriken (same figure as the design mockup)."""
        from PyQt6.QtGui import QPixmap, QPainter, QPainterPath, QColor
        from PyQt6.QtCore import Qt, QPointF
        pm = QPixmap(size, size)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        k = size / 24.0
        p.translate(size / 2.0, size / 2.0)
        p.rotate(angle)
        p.translate(-size / 2.0, -size / 2.0)
        p.scale(k, k)
        path = QPainterPath(QPointF(12, 1))
        path.cubicTo(13.2, 5.2, 14.6, 7.4, 17.2, 8.3)
        path.cubicTo(20, 9.2, 22.8, 9.6, 23, 12)
        path.cubicTo(18.8, 13.2, 16.6, 14.6, 15.7, 17.2)
        path.cubicTo(14.8, 20, 14.4, 22.8, 12, 23)
        path.cubicTo(10.8, 18.8, 9.4, 16.6, 6.8, 15.7)
        path.cubicTo(4, 14.8, 1.2, 14.4, 1, 12)
        path.cubicTo(5.2, 10.8, 7.4, 9.4, 8.3, 6.8)
        path.cubicTo(9.2, 4, 9.6, 1.2, 12, 1)
        p.fillPath(path, QColor(color))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#0c0d10"))
        p.drawEllipse(QPointF(12, 12), 2.4, 2.4)
        p.end()
        return pm

    def _build_top_bar(self):
        """Theme selector lives in Extensions (menu); here only the ninja
        pill (ADR-006) inside the menu bar row (corner widget)."""
        from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QPushButton)
        from PyQt6.QtGui import QIcon
        from PyQt6.QtCore import QTimer, Qt
        corner = QWidget()
        corner.setObjectName('topCorner')
        hlay = QHBoxLayout(corner)
        hlay.setContentsMargins(6, 3, 10, 3)
        hlay.setSpacing(9)
        self._ai_pill = QPushButton("  Pregúntale al ninja")
        self._ai_pill.setObjectName("aiPill")
        self._ai_pill.setIcon(QIcon(self._shuriken_pixmap()))
        self._ai_pill.clicked.connect(self._ask_the_ninja)
        hlay.addWidget(self._ai_pill)
        self.menuBar().setCornerWidget(corner, Qt.Corner.TopRightCorner)
        self._shuriken_angle = 0
        self._shuriken_timer = QTimer(self)
        self._shuriken_timer.setInterval(80)
        self._shuriken_timer.timeout.connect(self._spin_shuriken)

    def _spin_shuriken(self):
        from PyQt6.QtGui import QIcon
        self._shuriken_angle = (self._shuriken_angle + 24) % 360
        self._ai_pill.setIcon(QIcon(self._shuriken_pixmap(self._shuriken_angle)))

    def _ask_the_ninja(self):
        """Pill/logo click: abre (o cierra) el panel «Pregúntale al ninja».

        Antes solo giraba el shuriken: con la X del dock no había forma de
        volver a traer el panel. Ahora la píldora con el logo es la puerta.
        """
        from PyQt6.QtCore import QTimer
        self._shuriken_timer.start()
        bar = self.statusBar()
        panel = getattr(self, "_ai_panel", None)
        if panel is not None and panel.isVisible():
            panel.hide()
            if bar is not None:
                bar.showMessage(
                    "» ninja guardado — clic en el logo para traerlo", 2400)
        else:
            if panel is not None:
                panel.show()
                panel.raise_()
            if bar is not None:
                bar.showMessage("» ninja pensando…", 2400)
        QTimer.singleShot(2400, self._shuriken_timer.stop)

    # --- Chrome variante 4 (ADR-006): barra de actividad + panel IA ---

    def _activity_icon(self, kind, color):
        """Modern line icons drawn in code (Lucide-style, no assets needed)."""
        import math
        from PyQt6.QtGui import QPixmap, QPainter, QPainterPath, QColor, QPen
        from PyQt6.QtCore import Qt, QPointF, QRectF
        pm = QPixmap(22, 22)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(color))
        pen.setWidthF(1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        if kind == 'folder':
            path = QPainterPath(QPointF(3, 7))
            path.lineTo(9, 7)
            path.lineTo(11, 9)
            path.lineTo(19, 9)
            path.lineTo(19, 17)
            path.lineTo(3, 17)
            path.closeSubpath()
            p.drawPath(path)
        elif kind == 'search':
            p.drawEllipse(QRectF(4, 4, 11, 11))
            p.drawLine(QPointF(13.5, 13.5), QPointF(19, 19))
        elif kind == 'git':
            p.drawEllipse(QRectF(4.5, 3.5, 4, 4))
            p.drawEllipse(QRectF(4.5, 14.5, 4, 4))
            p.drawEllipse(QRectF(13.5, 3.5, 4, 4))
            p.drawLine(QPointF(6.5, 7.5), QPointF(6.5, 14.5))
            p.drawLine(QPointF(15.5, 7.5), QPointF(15.5, 9))
            p.drawLine(QPointF(15.5, 9), QPointF(8, 11.5))
        elif kind == 'terminal':
            p.drawRoundedRect(QRectF(3, 4, 16, 14), 2, 2)
            p.drawLine(QPointF(7, 9), QPointF(10, 11.5))
            p.drawLine(QPointF(10, 11.5), QPointF(7, 14))
            p.drawLine(QPointF(11, 14), QPointF(15, 14))
        elif kind == 'gear':
            p.drawEllipse(QRectF(7.5, 7.5, 7, 7))
            p.drawEllipse(QRectF(9.5, 9.5, 3, 3))
            for a in range(8):
                ang = a * math.pi / 4
                p.drawLine(QPointF(11 + 5.8 * math.cos(ang), 11 + 5.8 * math.sin(ang)),
                           QPointF(11 + 8.2 * math.cos(ang), 11 + 8.2 * math.sin(ang)))
        p.end()
        return pm

    def _act_explorer(self):
        explorer = IDE.get_service('explorer_container')
        if explorer is not None:
            explorer.setVisible(not explorer.isVisible())

    def _act_search(self):
        tools_dock = IDE.get_service('tools_dock')
        if tools_dock is not None:
            tools_dock.show_find_in_files_widget()

    def _act_git(self):
        bar = self.statusBar()
        if bar is not None:
            bar.showMessage("» git: la integración llega en la Fase 3", 4000)

    def _act_terminal(self):
        tools_dock = IDE.get_service('tools_dock')
        if tools_dock is not None:
            tools_dock.setVisible(not tools_dock.isVisible())

    def _act_settings(self):
        for name in ('show_preferences', '_show_preferences'):
            func = getattr(self, name, None)
            if callable(func):
                func()
                return

    def _build_activity_bar(self):
        """Left icon column (variant 4)."""
        from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QToolButton,
                                     QHBoxLayout, QSizePolicy)
        from PyQt6.QtGui import QIcon
        from PyQt6.QtCore import QSize
        bar = QWidget()
        bar.setObjectName('activityBar')
        bar.setFixedWidth(48)
        lay = QVBoxLayout(bar)
        lay.setContentsMargins(4, 8, 4, 8)
        lay.setSpacing(4)
        for kind, slot in (('folder', self._act_explorer),
                           ('search', self._act_search),
                           ('git', self._act_git),
                           ('terminal', self._act_terminal)):
            b = QToolButton()
            b.setIcon(QIcon(self._activity_icon(kind, '#8b8b95')))
            b.setIconSize(QSize(20, 20))
            b.setFixedSize(38, 38)
            b.clicked.connect(slot)
            lay.addWidget(b)
        lay.addStretch(1)
        gear = QToolButton()
        gear.setIcon(QIcon(self._activity_icon('gear', '#8b8b95')))
        gear.setIconSize(QSize(20, 20))
        gear.setFixedSize(38, 38)
        gear.clicked.connect(self._act_settings)
        lay.addWidget(gear)
        # envolver el central: [barra de actividad][central]
        central = self.centralWidget()
        wrapper = QWidget()
        hlay = QHBoxLayout(wrapper)
        hlay.setContentsMargins(0, 0, 0, 0)
        hlay.setSpacing(0)
        hlay.addWidget(bar)
        hlay.addWidget(central, 1)
        self.setCentralWidget(wrapper)
        self._activity_bar = bar

    def _ai_card(self, title, body, actions):
        """Suggestion card for the AI panel (variant 4)."""
        from PyQt6.QtWidgets import (QFrame, QVBoxLayout, QLabel, QHBoxLayout,
                                     QPushButton)
        from ninja_ide import resources as _res
        accent = _res.QML_COLORS.get('StatusBarBackground', '#C00000')
        card = QFrame()
        card.setObjectName('aiCard')
        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 10, 12, 10)
        lbl_t = QLabel(title)
        lbl_t.setStyleSheet(
            f"color: {accent}; font-size: 10.5px; font-weight: 700;")
        lay.addWidget(lbl_t)
        lbl_b = QLabel(body)
        lbl_b.setWordWrap(True)
        lay.addWidget(lbl_b)
        row = QHBoxLayout()
        row.setSpacing(6)
        for texto, primario in actions:
            b = QPushButton(texto)
            if primario:
                b.setStyleSheet(
                    f"background: {accent}; color: white; border: 0;"
                    "border-radius: 7px; padding: 5px 12px; font-weight: 600;")
                b.clicked.connect(lambda _=False, c=card, t=lbl_t: self._ai_apply(c, t))
            else:
                b.clicked.connect(lambda _=False, c=card: c.hide())
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        return card

    def _ai_apply(self, card, title):
        card.setStyleSheet(
            "QFrame#aiCard { border: 1px solid #37f499; border-radius: 10px; }")
        title.setText("✓ APLICADO")
        title.setStyleSheet(
            "color: #37f499; font-size: 10.5px; font-weight: 700;")
        for b in card.findChildren(object):
            try:
                if b.__class__.__name__ == 'QPushButton':
                    b.hide()
            except Exception:
                pass

    def _build_ai_panel(self):
        """Right AI panel with suggestion cards (variant 4)."""
        from PyQt6.QtWidgets import (QDockWidget, QWidget, QVBoxLayout,
                                     QScrollArea)
        from PyQt6.QtCore import Qt
        dock = QDockWidget("» Pregúntale al ninja", self)
        dock.setObjectName('aiPanel')
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(10)
        lay.addWidget(self._ai_card(
            "» SUGERENCIA DEL NINJA",
            "Decimal(\"1.16\")\" se recalcula en cada llamada. Muévelo a "
            "constante de módulo y usa quantize para el redondeo fiscal.",
            [("Aplicar", True), ("Descartar", False)]))
        lay.addWidget(self._ai_card(
            "» TESTS QUE FALTAN",
            "calcular_total no tiene prueba con descuento del 100% "
            "(total 0).",
            [("Generar test", True)]))
        lay.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(body)
        dock.setWidget(scroll)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        self._ai_panel = dock
        # Cerrado al arranque (decisión de Dámaso): se trae con la píldora
        # "Pregúntale al ninja" (el logo de la barra superior).
        dock.hide()

    # --- Temas (ADR-006: selector de temas) ---

    def _build_status_bar_v4(self):
        """Variant-4 red status bar (ADR-006): window status bar with live info."""
        import sys as _sys
        from PyQt6.QtWidgets import QLabel
        from ninja_ide import resources as _res
        qml = _res.QML_COLORS
        bg = qml.get('StatusBarBackground', '#C00000')
        fg = qml.get('StatusBarText', '#ffffff')
        sb = self.statusBar()
        if sb is None:
            return
        sb.setStyleSheet(f"background: {bg}; color: {fg};")
        self._sb_left = QLabel("  ⎇ develop*    » ninja conectado")
        self._sb_pos = QLabel("Ln 1, Col 1")
        self._sb_py = QLabel(f"Python {_sys.version.split()[0]}  ")
        for lbl in (self._sb_left, self._sb_pos, self._sb_py):
            lbl.setStyleSheet(f"color: {fg}; font-weight: 600;")
            sb.addPermanentWidget(lbl)
        self._sb_style = (bg, fg)
        sb.setVisible(True)
        # actualizacion de Ln/Col (ligera, sin atar cada editor)
        from PyQt6.QtCore import QTimer
        self._sb_timer = QTimer(self)
        self._sb_timer.setInterval(500)
        self._sb_timer.timeout.connect(self._update_sb_pos)
        self._sb_timer.start()

    def _update_sb_pos(self):
        try:
            container = IDE.get_service('main_container')
            editor = container.get_current_editor()
            if editor is not None:
                line, col = editor.cursor_position
                self._sb_pos.setText(f"Ln {line + 1}, Col {col + 1}")
        except Exception:
            pass

    def _apply_statusbar_theme(self, status_bar):
        """Paint the custom status bar with the active theme colors."""
        from ninja_ide import resources as _res
        qml = _res.QML_COLORS
        bg = qml.get('StatusBarBackground', '')
        fg = qml.get('StatusBarText', '#ffffff')
        if bg and status_bar is not None:
            from PyQt6.QtGui import QPalette, QColor
            status_bar.setAutoFillBackground(True)
            pal = status_bar.palette()
            pal.setColor(QPalette.ColorRole.Window, QColor(bg))
            pal.setColor(QPalette.ColorRole.WindowText, QColor(fg))
            status_bar.setPalette(pal)
            status_bar.setStyleSheet(
                f"background-color: {bg}; color: {fg};")
            for child in status_bar.findChildren(object):
                try:
                    child.setStyleSheet(f"color: {fg};")
                except Exception:
                    pass
        # tambien la barra roja variante 4 de la ventana
        sb2 = self.statusBar()
        if sb2 is not None and bg:
            sb2.setStyleSheet(f"background-color: {bg}; color: {fg};")
            for attr in ('_sb_left', '_sb_pos', '_sb_py'):
                lbl = getattr(self, attr, None)
                if lbl is not None:
                    lbl.setStyleSheet(f"color: {fg}; font-weight: 600;")

    def _set_theme(self, name):
        """Apply UI + editor theme live and remember the choice."""
        from PyQt6.QtCore import QSettings, QTimer
        from PyQt6.QtWidgets import QApplication
        from ninja_ide import ninja_style
        from ninja_ide import resources as _res
        from ninja_ide.tools import json_manager
        QSettings().setValue('preferences/interface/theme', name)
        app = QApplication.instance()
        app.setStyle(ninja_style.NinjaStyle(_res.load_theme(name)))
        app.setPalette(app.style().standardPalette())
        schemes = json_manager.load_editor_schemes()
        if name in schemes:
            _res.COLOR_SCHEME = schemes[name]
        self._apply_statusbar_theme(IDE.get_service('status_bar'))
        bar = self.statusBar()
        if bar is not None:
            bar.showMessage(translations.TR_THEME_MENU + ": " + name, 5000)
        # Refrescar el submenú fuera del turno del QAction que lo disparó
        # (clear() borraría la acción emisora en pleno callback)
        QTimer.singleShot(0, self.refresh_theme_menu)

    def set_theme_ninja_red(self):
        self._set_theme("Ninja Rojo")

    def set_theme_kitty_eldritch(self):
        self._set_theme("Kitty Eldritch")

    def set_theme_papel(self):
        self._set_theme("Papel")

    # --- Menú Extensions (estructura original restaurada) ---

    def apply_theme(self, name):
        """Aplica un tema por nombre (camino único de temas)."""
        self._set_theme(name)

    def refresh_theme_menu(self):
        """Reconstruye el submenú Theme de Extensions con los temas vivos
        (empaquetados + los del usuario) y el tema actual marcado."""
        menu_bar = IDE.get_service('menu_bar')
        submenu = getattr(menu_bar, '_submenu', None) or {}
        menu = submenu.get((translations.TR_MENU_EXTENSIONS,
                            translations.TR_THEME_MENU))
        if menu is None:
            return
        menu.clear()
        from PyQt6.QtCore import QSettings
        from ninja_ide.gui.dialogs.extensions_manager import theme_names
        current = QSettings().value(
            'preferences/interface/theme', 'Ninja Rojo', type=str)
        for name in theme_names():
            action = menu.addAction(name)
            action.setCheckable(True)
            action.setChecked(name == current)
            action.triggered.connect(
                lambda _checked=False, n=name: self._set_theme(n))
        menu.addSeparator()
        create = menu.addAction(translations.TR_CREATE_THEME)
        create.triggered.connect(self.show_theme_editor)

    def show_theme_editor(self):
        """Create Theme…: tu propio tema .ninjatheme (Extensions > Theme)."""
        from ninja_ide.gui.dialogs.extensions_manager import ThemeCreatorDialog
        dialog = ThemeCreatorDialog(self)
        dialog.exec()

    def show_schemes(self):
        """Editor Schemes: scheme de colores del editor (+ crear el tuyo)."""
        from ninja_ide.gui.dialogs.extensions_manager import SchemesDialog
        dialog = SchemesDialog(self)
        dialog.exec()

    def show_plugins_store(self):
        """Plugins Store: lo instalado en la carpeta de plugins."""
        from ninja_ide.gui.dialogs.extensions_manager import PluginsDialog
        dialog = PluginsDialog(self)
        dialog.exec()

    def show_languages(self):
        """Language Manager: lenguajes del editor (base + usuario)."""
        from ninja_ide.gui.dialogs.extensions_manager import LanguagesDialog
        dialog = LanguagesDialog(self)
        dialog.exec()

    def show_about_qt(self):
        """Show About Qt Dialog."""
        QMessageBox.aboutQt(self, translations.TR_ABOUT_QT)

    def show_about_ninja(self):
        """Show About NINJA-IDE Dialog."""
        about = about_ninja.AboutNinja(self)
        about.show()

    #     """Show Python detection dialog for windows."""
    #     # TODO: Notify the user when no python version could be found

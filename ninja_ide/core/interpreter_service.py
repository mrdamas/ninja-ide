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

import os
import re
import subprocess
import json
import sys

from PyQt6.QtCore import QObject
from PyQt6.QtCore import QTimer
from PyQt6.QtCore import QThread
from PyQt6.QtCore import pyqtSignal

from ninja_ide.tools.logger import NinjaLogger
from ninja_ide.tools import utils
from ninja_ide.core import settings

logger = NinjaLogger(__name__)

if settings.IS_WINDOWS:
    # El patrón original traía una '/' inicial estilo JavaScript que
    # nunca matchea un nombre de archivo: el selector de Python no
    # encontraba nada en Windows.
    _PYREGEX = re.compile(r"^python(\d+(\.\d+)?)?\.exe$")
else:
    _PYREGEX = re.compile(r"^python(\d+(\.\d+)?)?$")

# TODO: esto debería ser configurable
_VENV_PATHS = [".virtualenvs"]

# Tope por probe de subproceso: garantiza que el escaneo siempre termina
# y que shutdown() puede esperar al hilo en tiempo acotado.
PROBE_TIMEOUT = 5


class InterpreterService(QObject):

    foundInterpreters = pyqtSignal(list)
    currentInterpreterChanged = pyqtSignal()

    def __init__(self):
        QObject.__init__(self)
        self.__interpreters = {}
        self.__current_interpreter = None
        self.__locator = _IntepreterLocator()
        self.__thread = None
        self.__timer = None

    def refresh(self):
        # Nunca puede quedar mas de un escaneo vivo: un QThread corriendo
        # destruido al finalizar el interprete aborta el proceso.
        self.shutdown()
        # El locator se reutiliza: sin reset() el escaneo arranca con el
        # _cancel que dejó shutdown() y no encuentra ningún intérprete.
        self.__locator.reset()
        self.__interpreters.clear()
        # Search interpreters in background
        thread = QThread(self)
        self.__locator.moveToThread(thread)
        thread.started.connect(self.__locator.load_suggestions)
        self.__locator.finished.connect(thread.quit)
        self.__locator.finished.connect(self._on_finished)
        # El hilo NO se auto-destruye al terminar: su destruccion la
        # decide shutdown(), para que nunca muera corriendo ni quede un
        # wrapper PyQt apuntando a un QThread ya borrado.
        self.__thread = thread

        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(thread.start)
        self.__timer = timer
        timer.start(1000)

    def shutdown(self):
        """Cancela el escaneo de interpretes y espera a su hilo.

        Obligatorio antes de destruir la aplicacion: PyQt6 destruye un
        QThread todavia corriendo durante Py_FinalizeEx y Qt aborta el
        proceso (qFatal en ~QThread).
        """
        self.__locator.cancel()
        timer = self.__timer
        self.__timer = None
        if timer is not None:
            timer.stop()
            timer.deleteLater()
        thread = self.__thread
        self.__thread = None
        if thread is None:
            return
        if thread.isRunning():
            thread.quit()
            if not thread.wait(15000):
                # Ultimo recurso: el escaneo esta limitado por timeouts
                # de subprocess, no deberia llegar aqui.
                thread.terminate()
                thread.wait(2000)
        thread.deleteLater()

    def _on_finished(self, list_of_interpreters):
        for interpreter in list_of_interpreters:
            self.__interpreters[interpreter.exec_path] = interpreter
        if self.__current_interpreter is None and list_of_interpreters:
            # Si el intérprete guardado no era válido y ni siquiera
            # sys.executable respondió, al terminar el escaneo se elige
            # uno real para no dejar el IDE sin intérprete activo.
            self.__current_interpreter = list_of_interpreters[0]
            settings.PYTHON_EXEC = self.__current_interpreter.exec_path
            self.currentInterpreterChanged.emit()
        self.foundInterpreters.emit(self.get_interpreters())

    @property
    def current(self):
        return self.__current_interpreter

    def __build_interpreter(self, path):
        """Crea un Interpreter si ``path`` responde; None si no es válido."""
        if not path:
            return None
        try:
            version = self.__get_version(path)
        except (OSError, ValueError, KeyError, TypeError,
                subprocess.SubprocessError) as reason:
            logger.debug("No se pudo consultar el intérprete %s: %s",
                         path, reason)
            return None
        interpreter = Interpreter(path)
        try:
            interpreter.version = version
        except (TypeError, ValueError) as reason:
            logger.debug("Versión inválida para %s: %s", path, reason)
            return None
        return interpreter

    def set_interpreter(self, path):
        """Selecciona un intérprete sin permitir que uno inválido rompa el
        arranque.

        Si ``path`` está registrado se usa tal cual; si no, se sondea. Un
        valor obsoleto en ``settings.PYTHON_EXEC`` cae a ``sys.executable``.
        Devuelve True si quedó un intérprete activo.
        """
        interpreter = self.__interpreters.get(path)
        if interpreter is None:
            interpreter = self.__build_interpreter(path)
        if interpreter is None:
            fallback = sys.executable
            if path != fallback:
                logger.warning(
                    "Intérprete de Python no válido (%s); usando %s",
                    path, fallback)
                interpreter = self.__build_interpreter(fallback)
            if interpreter is None:
                logger.error(
                    "No se pudo cargar ningún intérprete de Python "
                    "(último intento: %s)", path)
                return False
        current = self.__current_interpreter
        if current is None or current.exec_path != interpreter.exec_path:
            self.__current_interpreter = interpreter
            self.currentInterpreterChanged.emit()
        settings.PYTHON_EXEC = interpreter.exec_path
        return True

    def get_interpreter(self, path):
        return self.__interpreters.get(path)

    def get_interpreters(self):
        return list(self.__interpreters.values())

    def __get_version(self, path):
        return self.__locator.get_info(path)["versionInfo"]

    def load(self):
        self.refresh()
        self.set_interpreter(settings.PYTHON_EXEC)


class Interpreter(object):

    def __init__(self, path):
        self._path = path
        self._venv = None
        self._version = None

    @property
    def path(self):
        return utils.path_with_tilde_homepath(self._path)

    @property
    def exec_path(self):
        return self._path

    @property
    def display_name(self):
        name = "Python {}".format(self.version)
        if self.venv is not None:
            name += " ({})".format(self.venv)
        return name

    @property
    def version(self):
        return self._version

    @version.setter
    def version(self, value):
        self._version = ".".join(map(str, value[:-1]))

    @property
    def venv(self):
        return self._venv

    @venv.setter
    def venv(self, value):
        self._venv = value

    def __str__(self):
        return "Python {} - {}".format(self.version, self.path)

    def __repr__(self):
        return self.__str__()

    def __eq__(self, other):
        return self.display_name == other.display_name

    def __hash__(self):
        return hash(
            ("display_name", self.display_name),
        )


class _IntepreterLocator(QObject):

    finished = pyqtSignal(list)

    def __init__(self):
        QObject.__init__(self)
        self._know_paths = []
        self._cancel = False
        if not settings.IS_WINDOWS:
            self._know_paths = [
                "/usr/local/bin", "/usr/bin", "/bin",
                "/usr/sbin", "/sbin", "/usr/local/sbin"
            ]

    def cancel(self):
        """Pide al escaneo que termine en el siguiente probe."""
        self._cancel = True

    def reset(self):
        """Prepara el locator para un escaneo nuevo.

        ``refresh()`` reutiliza la misma instancia: tras ``shutdown()``
        (que pide cancelar) hay que volver a poner ``_cancel`` en False,
        o el escaneo nuevo rompe todos sus bucles al instante y el
        selector de Python se queda sin intérpretes para siempre.
        """
        self._cancel = False

    @staticmethod
    def get_info(interp_exec):
        import sys as _sys
        # En modo empaquetado el propio ejecutable no es un interprete de
        # Python (no acepta -c): responder con la version propia.
        if getattr(_sys, 'frozen', False) and (
                os.path.abspath(interp_exec) ==
                os.path.abspath(_sys.executable)):
            return {"versionInfo": list(_sys.version_info[:4]),
                    "version": _sys.version}
        string = (
            "import sys\nimport json\ninfo = {}\n"
            "info['versionInfo'] = sys.version_info[:4]\n"
            "info['version'] = sys.version\n"
            "print(json.dumps(info))"
        )
        output = subprocess.check_output(
            [interp_exec, "-c", string],
            timeout=PROBE_TIMEOUT,
            stderr=subprocess.DEVNULL)
        return json.loads(output.decode())

    def load_suggestions(self):
        # FIXME: unify this
        interpreters, venvs = [], []
        for venv in _VENV_PATHS:
            venvdir = os.path.join(os.path.expanduser("~"), venv)
            if not os.path.exists(venvdir):
                continue
            subdirs = os.listdir(venvdir)
            for subdir in subdirs:
                if self._cancel:
                    break
                if os.path.isdir(os.path.join(venvdir, subdir)):
                    venvpath = os.path.join(venvdir, subdir, "bin")
                    files = os.listdir(venvpath)
                    for f in files:
                        if self._cancel:
                            break
                        if _PYREGEX.match(f):
                            path = os.path.join(venvpath, f)
                            info = self._probe(path)
                            if info is None:
                                continue
                            interpreter = Interpreter(path)
                            interpreter.version = info["versionInfo"]
                            interpreter.venv = subdir
                            venvs.append(interpreter)

        if self._know_paths:
            for path in self._know_paths:
                if self._cancel:
                    break
                if not os.path.exists(path):
                    continue
                files = os.listdir(path)
                for f in files:
                    if self._cancel:
                        break
                    if _PYREGEX.match(f):
                        python_path = os.path.join(path, f)
                        info = self._probe(python_path)
                        if info is None:
                            continue
                        interpreter = Interpreter(python_path)
                        interpreter.version = info["versionInfo"]
                        interpreters.append(interpreter)
        all_interpreters = list(set(interpreters + venvs))
        self.finished.emit(all_interpreters)

    def _probe(self, interp_exec):
        """Info de un interprete candidato; None si no se pudo sondear."""
        try:
            return self.get_info(interp_exec)
        except (OSError, ValueError, subprocess.SubprocessError) as reason:
            logger.debug("Interpreter probe failed for %s: %s",
                         interp_exec, reason)
            return None

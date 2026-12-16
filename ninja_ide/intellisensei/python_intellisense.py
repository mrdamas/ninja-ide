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
import sys

# FIXME: when LSP works, delete this
import jedi

from ninja_ide.intellisensei import intellisense_registry
from ninja_ide.tools.logger import NinjaLogger

logger = NinjaLogger(__name__)


class PythonProvider(intellisense_registry.Provider):

    def load(self):
        jedi.settings.case_insensitive_completion = False
        for module in ("PyQt6", "numpy"):
            jedi.preload_module(module)

    def __get_script(self):
        # jedi >= 0.18: Script(code, path=...) only; the cursor position is
        # passed to each query method instead of to the constructor.
        info = self._code_info
        project = jedi.Project(
            path=os.path.dirname(info.path) if info.path else None,
            added_sys_path=tuple(sys.path),
        )
        return jedi.Script(code=info.source, path=info.path, project=project)

    def __get_position(self):
        # CodeInfo stores the cursor as jedi expects it: 1-based line and
        # 0-based column.
        info = self._code_info
        return info.line, info.col

    def completions(self):
        script = self.__get_script()
        line, column = self.__get_position()
        completions = []
        append = completions.append
        for completion in script.complete(line, column):
            append({
                "text": completion.name,
                "type": completion.type,
                "detail": completion.docstring()
            })

        return completions

    def definitions(self):
        script = self.__get_script()
        line, column = self.__get_position()
        _definitions = []
        for definition in script.goto(line, column, follow_imports=True):
            definition = self.__get_top_definitions(definition)
            _definitions.append({
                "text": definition.name,
                "filename": self.__get_filename(definition),
                "line": definition.line,
                "column": definition.column,
            })
        return _definitions

    def __get_top_definitions(self, definition):
        # Follow chains of rebindings (e.g. aliases and imports) until the
        # real definition is reached; Name.goto() answers with the definition
        # itself once the chain is over.
        for _def in definition.goto():
            if _def == definition:
                continue
            return self.__get_top_definitions(_def)
        return definition

    def __get_filename(self, definition):
        # jedi >= 0.18 returns a pathlib.Path; the editor expects a str path
        module_path = definition.module_path
        if module_path is None:
            return None
        return os.fspath(module_path)

    def calltips(self):
        script = self.__get_script()
        line, column = self.__get_position()
        results = {}
        for signature in script.get_signatures(line, column):
            name = signature.name
            if not name:
                continue
            results["signature.name"] = name
            results["signature.params"] = self._get_params(signature.params)
            results["signature.index"] = signature.index
        return results

    def _get_params(self, params):
        params_list = []
        for pos, param in enumerate(params):
            # jedi >= 0.18: ParamName.full_name is None, the plain name
            # lives in ParamName.name
            name = param.name
            if not name:
                continue
            if name == "self" and pos == 0:
                continue
            if not name.startswith("..."):
                name = name.split(".")[-1]
            params_list.append(name)
        return params_list


PythonProvider.register()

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

"""Servidor MCP de NINJA-IDE (stdio, sin dependencias externas).

Conéctalo desde cualquier cliente MCP (Claude Desktop, Hermes, etc.):

    command: ninja-ide-mcp        (o: python -m ninja_ide_mcp)

Requiere un NINJA-IDE corriendo con el puente activo (``NINJA_MCP=1``).
Ver ``docs/MCP.md``.
"""

__version__ = "0.1.0"

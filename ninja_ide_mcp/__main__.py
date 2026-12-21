# -*- coding: utf-8 -*-
"""Permite ``python -m ninja_ide_mcp``."""

import sys

from ninja_ide_mcp.server import main

if __name__ == "__main__":
    sys.exit(main())

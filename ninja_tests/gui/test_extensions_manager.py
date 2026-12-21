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

"""Piezas puras del menú Extensions: creación de temas y schemes de usuario."""

import json
import os

import pytest

from ninja_ide import resources
from ninja_ide.gui.dialogs import extensions_manager as em
from ninja_ide.tools import json_manager


def test_theme_names_incluye_empaquetados():
    names = em.theme_names()
    for expected in ("Ninja Rojo", "Kitty Eldritch", "Papel"):
        assert expected in names


def test_create_theme_file_copia_base_con_nombre_nuevo(tmp_path):
    dest = em.create_theme_file("Mi Tema Ninja", "Ninja Rojo", str(tmp_path))
    assert os.path.exists(dest)
    assert dest.endswith("mi-tema-ninja.ninjatheme")
    with open(dest, encoding="utf-8") as handle:
        data = json.load(handle)
    assert data["name"] == "Mi Tema Ninja"
    # el resto del tema base viaja completo (colores qml, etc.)
    assert "qml" in data


def test_create_theme_file_base_desconocido(tmp_path):
    with pytest.raises(FileNotFoundError):
        em.create_theme_file("X", "tema que no existe", str(tmp_path))


def test_create_theme_file_rechaza_nombre_vacio_como_archivo(tmp_path):
    # el nombre vacío se convierte en un slug válido, no en ruta rota
    dest = em.create_theme_file("###", "Papel", str(tmp_path))
    assert os.path.exists(dest)


def test_load_editor_schemes_incluye_schemes_del_usuario(tmp_path,
                                                         monkeypatch):
    monkeypatch.setattr(resources, "EDITOR_SKINS", str(tmp_path))
    user_scheme = {"name": "Mi Scheme", "editor.background": "#000000"}
    with open(os.path.join(str(tmp_path), "mi-scheme.color"), "w",
              encoding="utf-8") as handle:
        json.dump(user_scheme, handle)
    schemes = json_manager.load_editor_schemes()
    assert "Mi Scheme" in schemes
    # los empaquetados siguen ahí
    assert "Ninja Rojo" in schemes


def test_load_editor_schemes_ignora_basura(tmp_path, monkeypatch):
    monkeypatch.setattr(resources, "EDITOR_SKINS", str(tmp_path))
    with open(os.path.join(str(tmp_path), "roto.color"), "w",
              encoding="utf-8") as handle:
        handle.write("{esto no es json")
    schemes = json_manager.load_editor_schemes()
    assert "roto" not in schemes


def _methods_of(path, class_name):
    """Nombres de def de una clase (y de sus bases definidas en el archivo).

    Por AST a propósito: importar central_widget y compañía INSTANCIA el
    singleton del IDE (central = CentralWidget() a nivel de módulo) y sin
    servicios vivos revienta. El código se lee, no se importa.
    """
    import ast
    with open(path, encoding="utf-8") as handle:
        tree = ast.parse(handle.read())
    classes = {node.name: node for node in tree.body
               if isinstance(node, ast.ClassDef)}
    wanted = [class_name]
    methods = set()
    seen = set()
    while wanted:
        name = wanted.pop()
        if name in seen or name not in classes:
            continue
        seen.add(name)
        node = classes[name]
        methods |= {item.name for item in node.body
                    if isinstance(item, ast.FunctionDef)}
        for base in node.bases:
            if isinstance(base, ast.Name):
                wanted.append(base.id)
    return methods


def test_ninguna_accion_del_menu_es_muda():
    """Regresión del menú: todo 'connect' de actions.py existe en su objeto.

    El síntoma de Dámaso era exactamente esto: ítems que no hacían nada
    porque el método destino nunca existió. Cada grupo de acciones se
    instala sobre un objeto distinto (ui_tools.install_shortcuts), así que
    aquí se comprueba contra el objeto correcto.
    """
    import os as _os
    from ninja_ide.gui import actions
    from ninja_ide.gui.ide import IDE
    from ninja_ide.gui.explorer import actions as explorer_actions
    from ninja_ide.gui.main_panel import actions as main_panel_actions
    from ninja_ide.gui.tools_dock import actions as tools_dock_actions

    root = _os.path.dirname(_os.path.dirname(_os.path.dirname(
        _os.path.abspath(__file__))))
    # módulo de acciones, grupo, archivo/clase donde se instala
    # (según ui_tools.install_shortcuts de cada módulo)
    group_targets = (
        (actions, "ACTIONS_GENERAL", None, None, (IDE,)),
        (actions, "ACTIONS_CENTRAL", "central_widget.py", "CentralWidget", ()),
        (actions, "ACTIONS_STATUS", "status_bar.py", "_StatusBar", ()),
        (explorer_actions, "PROJECTS_TREE_ACTIONS",
         "explorer/tabs/tree_projects_widget.py", "ProjectTreeColumn", ()),
        (main_panel_actions, "ACTIONS",
         "main_panel/main_container.py", "_MainContainer", ()),
        (tools_dock_actions, "ACTIONS",
         "tools_dock/tools_dock.py", "_ToolsDock", ()),
    )
    checked = 0
    for module, group_name, rel_path, class_name, live_classes in (
            group_targets):
        group = getattr(module, group_name)
        for entry in group:
            connect = entry.get("connect")
            if not connect:
                continue
            found = any(callable(getattr(cls, connect, None))
                        for cls in live_classes)
            if not found and rel_path:
                path = _os.path.join(root, "ninja_ide", "gui", rel_path)
                found = connect in _methods_of(path, class_name)
            assert found, (
                "la acción %r apunta a %r (%s) y ese método no existe en %s"
                % (entry.get("action", {}).get("text"), connect, group_name,
                   class_name or "IDE"))
            checked += 1
    assert checked >= 10


def test_temas_viven_en_extensions_no_en_la_barra():
    """La estructura del menú: temas y schemes bajo Extensions (ADR de
    Dámaso: nada de selectores de tema en la barra superior)."""
    from ninja_ide.gui import actions
    from ninja_ide import translations

    theme_entries = [
        entry for entry in actions.ACTIONS_GENERAL
        if entry.get("action", {}).get("section", (None,))[0] ==
        translations.TR_MENU_EXTENSIONS
    ]
    assert theme_entries, "Extensions debe tener entradas"
    # los tres temas base cuelgan del submenú Theme
    submenus = {entry["action"].get("section", (None, None))[1]
                for entry in theme_entries}
    assert translations.TR_THEME_MENU in submenus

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

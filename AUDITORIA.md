# Auditoría técnica — ninja-ide (fork mrdamas)

**Fecha:** 2026-12-15 · **Rama:** `develop` · **Último commit:** `b62dd64b` (2024-02-26) · **3224 commits** · **GPLv3**
**Estado:** fork limpio de `ninja-ide/ninja-ide` (upstream dormido desde feb/2024) · **Fase 1 aplicada y verificada 2026-12-15**: arranque en Python 3.12 sostenido + suite 85/85 en verde (ver §3 corregido y §7).
**Entorno de prueba:** Python 3.12.3 + PyQt5 5.15.11 (Qt 5.15.14) en `.venv/`, `QT_QPA_PLATFORM=offscreen`.

---

## 1. Mapa de arquitectura

- **231 archivos .py**: 207 en `ninja_ide/`, 22 en `ninja_tests/`, 2 en `ninja_profiling/` + 25 `.qml` en `ninja_ide/gui/qml/`.
- **Punto de entrada:** `ninja-ide.py` → `ninja_ide.setup_and_run()` → `core.run_ninja()` (`core/core.py`) → `gui.start_ide()` (`gui/__init__.py`) → `ide.IDE` (`gui/ide.py`, ventana principal "Sauron's Ring").

| Zona | Archivos | Rol |
|---|---|---|
| `core/` | 12 | Arranque, settings, CLI, IPC (instancia única), detección de intérpretes Python, sistema de plugins (**mayormente muerto**) |
| `core/file_handling/` | 11 | API de archivos/proyectos, `QFileSystemWatcher`, swaps; subpaquete `filesystem_notifications/` **huérfano (PyQt4)** |
| `gui/` | 11 | Ventana principal, acciones, status bar, notificaciones QML, icon manager |
| `gui/main_panel/` | 17 | Contenedor central, tabs de archivos, start page, bookmarks |
| `gui/editor/` | 54 | Editor `NEditor` (902 l.), highlighter, extensions, side areas, checkers, indenter; **~35 archivos PyQt4 muertos** |
| `gui/explorer/` | 9 | Explorador de proyectos, árbol de símbolos, bookmarks |
| `gui/dialogs/` | 32 | Preferencias (16 páginas), sesiones, asistentes |
| `gui/tools_dock/` | 11 | Dock inferior: run, consola, find-in-files, árbol de errores |
| `gui/qml/` | 25 `.qml` | UI híbrida vía `QQuickWidget` (~10 widgets vivos, resto legacy) |
| `intellisensei/` | 7 | Autocompletado vía **jedi**, worker QThread, analyzer (con `basestring` roto) |
| `tools/` | 14 | Utilidades visuales (`ui_tools.py` 1060 l.), JSON themes, logger, locator |
| `dependencies/` | 11 | **Vendored de 2016**: `pycodestyle.py` (2200 l.) y `pyflakes_mod/` (pyflakes 0.x) |

---

## 2. Dependencias reales

| Dependencia | Uso | ¿En requirements? | Estado |
|---|---|---|---|
| **jedi** | `intellisensei/python_intellisense.py:22` | ❌ | **Ruta viva — sin ella no arranca** |
| **pyflakes** | `dependencies/pyflakes_mod/api.py`, `scripts/pyflakes.py` | ❌ | A medio romper (vendored autocontenido pero api.py no) |
| pyinotify, pywin32, QScintilla/PyQt4 | varios | ❌ | Solo código muerto |
| **pytest-qt** (`qtbot`) | 42 usos en tests GUI | ❌ | **Falta — tests no corren** |
| **pytest-cov** | `run-tests.py` (CI) | ❌ | **Falta — CI rompe** |
| pyqt5 | todo | ✅ | único requisito declarado |

Submódulos PyQt5 activos: QtWidgets (248), QtCore (188), QtGui (121), QtQuickWidgets (10), QtPrintSupport (2), QtNetwork (2). QtWebEngine: 0.

---

## 3. Bloqueantes Python 3.12 (verificados empíricamente)

El IDE **no arranca** en Python ≥3.10. Seis bloqueantes (re-medicados con ejecución real el 2026-12-15):

0. **`gui/editor/highlighter.py:181`** → `re.error: global flags not at the start of the expression`
   (los `(?x)` de `gui/editor/syntaxes/python.json` se unen con `|`) — **este es el PRIMER crash de
   arranque**, medido en dos entornos distintos. Esta auditoría originalmente no lo listaba.
1. `gui/editor/extensions/__init__.py:18` → `import imp` (eliminado en 3.12) — segundo crash en el orden real.
2. `intellisensei/intellisense_registry.py:21` → `from collections import Callable` (moved en 3.10).
3. `intellisensei/python_intellisense.py:22` → `import jedi` (falta en requirements; sí se requiere para completar el arranque).
4. `dependencies/pycodestyle.py:1483` → `inspect.getargspec()` (eliminado en 3.11; vendored 2016).
5. `intellisensei/analyzer/model.py:28,200,267` → `basestring` (NameError en runtime al parsear código).

Extras:
- `tools/logger.py`: crea `FileHandler` en import-time; **cualquier import sin bootstrap previo falla** con `FileNotFoundError`.
- `distutils` en archivos muertos: `gui/dialogs/plugins_manager.py:24`, `gui/updates.py:20`.
- Sin errores de sintaxis en los 231 `.py` (verificado con `ast.parse`).

---

## 4. API Qt

- **Old-style signals en código vivo**: `tools/ui_tools.py:600,613,616,842` (`SIGNAL(...)`), `tools/locator/locator_widget.py:101-102` (`textChanged['QString']`).
- **`exec_()`**: ~12 llamadas en código vivo (core.py:75, ui_tools.py:699, tree_projects_widget.py, combo_editor.py:289, etc.).
- **QRegExp** vivo: `gui/tools_dock/find_in_files.py:47,212-220`.
- **`Qt.AA_EnableHighDpiScaling`**: `core/core.py:51` (deprecado desde 5.14).
- **QML activo**: 10 widgets cargan QML vía `QQuickWidget` (StartPage, Locator, Notification, BookmarkList, PythonChooser, ErrorsList, MainSelector, AddFileFolder, FilesHandler, SplitOrientation).
- Sin QDesktopWidget/QTextCodec/QMatrix en código vivo.

---

## 5. Pruebas y CI

- 82 funciones `test_*` en 13 archivos, pero **solo 6 archivos son recolectables** por pytest; **8 deshabilitados** con prefijo `_`/`__`.
- Mezcla pytest/unittest; tests GUI usan `qtbot` (pytest-qt ausente).
- Fixture roto: `side_areas/__test_marker_area.py` usa `editor.create_editor()` que **no existe**.
- Los tests de editor prueban `gui/editor/base.py` (experimental), **no** el editor real (`base_editor.py`).
- CI: `.github/workflows/linux.yml` con Python 3.7–3.9 (EOL), `actions/checkout@v2`/`setup-python@v2` (rotos), y el Makefile solo corre el dummy test.

---

## 6. Deuda técnica

- **~40% del código es PyQt4 muerto**: 277 líneas `from PyQt4...` en 37 archivos; ~37 módulos huérfanos (0 importadores), p. ej. `_editor.py` (1240 l.), `__main_container.py` (1160 l.), `minimap.py`, `web_render.py`, `core/plugin_manager.py`, `encapsulated_env/*`, `filesystem_notifications/*`.
- **Clases duplicadas dentro de archivos vivos** (la última definición gana): `status_bar.py` define `_StatusBar` 3×; `tools_dock.py` define `_ToolsDock` 2×; `preferences.py` define `Preferences` 2×; `main_panel/actions.py` define `ACTIONS` 2×.
- Pares casi idénticos: `highlighter.py`/`syntax_highlighter.py`, `base.py`/`base_editor.py`, `__main_container.py`/`main_container.py`.
- `nresources.py` generado (1,3 MB) commiteado.
- Sistema de plugins inexistente (URLs muertas de ninja-ide.org).

**Top 5 riesgos:** (1) no arranca en 3.12; (2) PyQt4 muerto entremezclado; (3) plugins inexistentes; (4) suite de pruebas rota (sin red de seguridad); (5) mezcla QWidgets+QML + APIs deprecadas para la futura migración Qt6.

---

## 7. Plan por fases

### Fase 1 — Correr en Python 3.12 con PyQt5 actual

> **Estado 2026-12-15:** ✅ la app arranca en Python 3.12 y la suite corre en verde (**117/117**). De esta
> lista ya quedaron: 2, 3, 4, 5, 8 (tests reactivados: 7 de 8 archivos) y 9 (CI verde en 3.10–3.13).
> El punto 7 no hizo falta: el logger no bloqueaba el arranque de un entorno usado (sí uno limpio —
> corregido aparte con `os.makedirs`). **Quedan:** 1 (PyQt4 muerto, ~37 archivos) y 6 (vendors 2016).
1. Eliminar código muerto PyQt4 (37 archivos huérfanos + definiciones duplicadas viejas) — validado con grep de importadores.
2. `extensions/__init__.py`: `imp` → `importlib`.
3. `intellisense_registry.py`: `collections.Callable` → `collections.abc.Callable`.
4. Añadir `jedi>=0.19` a requirements y validar `goto_assignments` (API vieja).
5. `analyzer/model.py`: `basestring = str`.
6. Reemplazar vendored `pycodestyle`/`pyflakes_mod` por paquetes pip reales.
7. `tools/logger.py`: quitar FileHandler del import-time (lazy init + `os.makedirs(exist_ok=True)`).
8. Arreglar tests: añadir pytest-qt/pytest-cov, `Makefile` → `pytest ninja_tests -v`, renombrar los 8 archivos `_`/`__`, arreglar fixture `create_editor()`.
9. CI moderno: matriz Python 3.10–3.13, actions v4/v5, `QT_QPA_PLATFORM=offscreen`.
10. Verificación: arranque headless + suite completa en verde.

### Fase 2 — Migración PyQt5 → PyQt6
1. Mecánico: imports, `exec_()`, enums con scope (`core/settings.py` incluido).
2. `QAction`/`QShortcut` → QtGui; `QRegExp` → `QRegularExpression`.
3. Señales old-style → `pyqtSignal` modernas (ui_tools.py, locator_widget.py).
4. QtQuickWidgets → PyQt6 + recompilar `nresources.qrc` (o migrar a importlib.resources).
5. IPC (QtNetwork) sin cambios importantes.
6. Alto riesgo: quitar `AA_EnableHighDpiScaling`, `QFontMetrics.width()` → `horizontalAdvance()`, custom style `ninja_style.py` (revisión manual).
7. Decidir: eliminar QtQuick migrando los 10 widgets a QWidgets puros.

### Fase 3 — Modernización opcional
1. `pyproject.toml` + entry point; empaquetado moderno.
2. Externalizar dependencias vendoreadas; fijar pyqt6/jedi/pyflakes/pycodestyle.
3. Reemplazar jedi por cliente LSP (pylsp/pyright) — scaffolding ya existe en `intellisensei/`.
4. Plugin system nuevo sobre `importlib` + `entry_points`.
5. Calidad: mypy/ruff, regenerar y des-commitear `nresources.py`, cobertura CI.

---

## Top 10 archivos

1. `ninja_ide/gui/ide.py` (728 l.) — Ventana principal, orquesta todo.
2. `ninja_ide/gui/editor/editor.py` (902 l.) — El editor real (`NEditor`).
3. `ninja_ide/gui/__init__.py` (177 l.) — Arranque de GUI, splash, servicios.
4. `ninja_ide/core/core.py` (75 l.) — Punto de arranque real.
5. `ninja_ide/gui/main_panel/main_container.py` (601 l.) — Tabs/splits/archivos abiertos.
6. `ninja_ide/gui/status_bar.py` (991 l., con duplicados) — Status bar + buscador.
7. `ninja_ide/core/settings.py` (588 l.) — Config global, SO, fuentes, atajos.
8. `ninja_ide/core/file_handling/file_manager.py` — API de archivos/proyectos.
9. `ninja_ide/intellisensei/python_intellisense.py` + `intellisense_registry.py` — jedi provider.
10. `ninja_ide/gui/dialogs/preferences/preferences.py` — Preferencias (16 páginas).

*(Honorífica: `ninja_ide/tools/ui_tools.py` 1060 l. — utilidades visuales compartidas.)*

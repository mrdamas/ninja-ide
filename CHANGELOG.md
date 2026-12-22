# Changelog

All notable changes to NINJA-IDE are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- **Python 3.14 and 3.15 support**: the test suite runs green on the two
  newest Python releases (CI matrix now covers 3.10–3.15). Python 3.15
  (October 2026) introduces PEP 686 (UTF-8 by default) and lazy imports;
  the codebase was audited against its removal list — no removed APIs
  were in use.
- **Packaging on Python 3.15**: the PyInstaller binaries now bundle the
  3.15 interpreter (self-contained, no installation needed by users).
  Installing via pip still works on 3.10+.
- **Linux binaries built on ubuntu-22.04** (glibc 2.35): the first 3.15
  artifact, built on `ubuntu-latest`, dragged in libraries requiring
  `GLIBC_2.43` and refused to start on older distros (Mint 22 / Ubuntu
  24.04). Building on the oldest supported runner keeps the binaries
  portable forward.
- **Empaquetado Linux + Windows**: el workflow `dist` deja temporalmente
  fuera macOS porque GitHub no asigna runners `macos-15` arm64 por
  capacidad (fallo de infraestructura, no del build). El resto del flujo
  de release sigue igual para Linux y Windows.
- **MiniMap del editor**: mapa reducido del documento en el borde derecho
  (barras por línea coloreadas por tipo de código, indicador del área
  visible, clic/arrastre para saltar). El original era para QScintilla y
  quedó sin portar; este es una reimplementación nativa para el editor
  QPlainTextEdit, integrada al sistema de side widgets (margen derecho
  real, el texto no se oculta). Checkbox en Preferencias → Display con
  aplicación en vivo sobre editores abiertos.
- **Confirmación de salida con archivos sin guardar**: al cerrar el IDE con
  cambios pendientes aparece el diálogo *Unsaved Files* (cancelar, guardar
  seleccionados, guardar todo o no guardar). En el original este diálogo
  existía pero nunca se mostraba (`check_for_unsaved_files` era un stub) y
  los cambios se perdían en silencio. Si el guardado falla (disco lleno,
  solo lectura), se avisa y la salida se cancela.

### Fixed

- **Preferencias → Editor → Behavior no se conservaban**: `remove
  trailing spaces`, `add new line at EOF`, `hide mouse cursor` y
  `Ctrl + rueda para zoom` se guardaban bajo `editor/behavior/...` pero
  `load_settings()` nunca los leía (las líneas estaban comentadas), así
  que al reiniciar volvían a `True`. Ahora se cargan y se aplican al
  guardar archivos y al editar.
- **Preferencias → Interface no se conservaban**: Project Explorer,
  Symbols List, Web Inspector, Errors List y Migration List no se
  cargaban del INI (las dos primeras tenían la carga comentada y las
  demás no se guardaban o leían un grupo equivocado). Ahora se guardan
  y cargan bajo `ide/interface/...`; al desmarcarlas y reiniciar ya no
  se crean esas pestañas del explorador.
- **Preferencias de visualización del editor ignoradas**: `NEditor`
  forzaba `allow_word_wrap(False)` al crearse, así que «Enable text
  wrapping» solo afectaba a editores ya abiertos al cambiar el ajuste y
  nunca a los nuevos ni al arrancar. Ahora usa
  `settings.ALLOW_WORD_WRAP`. Además Preferencias → Display actualizaba
  `SHOW_INDENTATION_GUIDES` pero el `setValue("show_indentation_guides",
  ...)` estaba comentado: la guía de indentación no se guardaba.
- **Atajos Ctrl+F3 / Shift+F3 rotos**: `actions.ACTIONS_STATUS_SEARCH`
  existía pero `SearchWidget` no implementaba `install()`, así que
  «Buscar siguiente» y «Buscar anterior» nunca registraban su atajo (el
  original los instalaba ahí). Ahora `SearchWidget.install()` registra
  ambos atajos como `ApplicationShortcut`.
- **Find in Files en un hilo real**: `FindInFilesWidget` creaba un
  `QThread` en una variable local, movía el worker y nunca llamaba a
  `start()` (además el hilo se destruía al salir del método): la búsqueda
  corría síncrona en el hilo GUI y congelaba el IDE. Ahora el worker vive
  en un hilo persistente, las peticiones se encolan/cancelan y el hilo se
  detiene en `goingDown`. También se corrigió `_grep_file`, que se saltaba
  la última línea de cada archivo.
- **«Run file» de la barra de pestañas**: la señal
  `main_container.runFile` había perdido su receptor en el port (en el
  original conectaba con `tools_dock`). Ahora `_ToolsDock.execute_file_path`
  muestra el panel de salida y llama a `RunWidget.execute_file_path`, que
  guarda el editor si está modificado y ejecuta el `.py` indicado.
- **Ctrl+rueda en la salida de ejecución**: `OutputWidget` pasaba un
  `float` (`angleDelta()/120`) a `QPlainTextEdit.zoomIn`, que en PyQt6
  lanza `TypeError`. Ahora usa zoom por pasos con mínimo de 1 pt, igual
  que la consola y el editor.
- **Arranque con intérprete de Python inválido**: si `PYTHON_EXEC`
  guardado apuntaba a una ruta rota, `InterpreterService.set_interpreter`
  sondeaba sin control y abortaba `IDE.__init__`. Ahora cae a
  `sys.executable` (con warning) y, si ni siquiera responde, al terminar el
  escaneo se elige un intérprete real. El `PythonSelector` también tolera
  que QML no cargue (`rootObject()` None) y que no haya `current`.
- **Opacidad mínima de la ventana**: `settings.MIN_OPACITY` no existía y
  Shift+rueda hacia abajo lanzaba `AttributeError` en `IDE.wheelEvent`.
  Definida en `0.3` (entre 0 y `MAX_OPACITY`).
- **Highlight de línea actual persistente**: `settings.py` leía
  `editor/display/highlightCurrentLine` (camelCase) mientras Preferencias →
  Display escribe `editor/display/highlight_current_line`; el ajuste nunca
  sobrevivía al reinicio. Ahora ambos usan la misma clave.
- El toggle «cargar archivos de la última sesión» de Preferencias vuelve a
  funcionar: guardar leía `ide/loadFiles` de *data_settings* (donde nada
  escribe) y cargar leía la clave equivocada `general/loadFiles`. Ambos
  lados usan ahora la misma clave (`ide/loadFiles` en *ninja_settings*)
  que escribe la página General.
- El checkbox «Confirm Exit» de Preferencias vuelve a funcionar: su carga
  estaba comentada en `settings.py` y nadie preguntaba al salir. Ahora, sin
  cambios pendientes, se pregunta antes de cerrar (con cambios, el diálogo
  de archivos sin guardar ya cumple ese papel).
- La acción **Find in Files** (Ctrl+L, menú Edit) estaba comentada: el
  widget «Buscar» existía y se cargaba en el dock, pero no había forma de
  abrirlo desde el menú. La acción quedó restaurada con su atajo.
- La preferencia **On external modification** (Ask/Reload/Ignore) ahora se
  respeta: el watcher de archivos funcionaba y la señal llegaba, pero el
  IDE preguntaba siempre sin mirar la preferencia. Además, el modo Reload
  nunca recarga en automático encima de cambios sin guardar del editor.
- Las **sesiones nombradas** (Sessions Manager) se cargan al arrancar: el
  gestor se guardaba al salir pero `install()` nunca se llamaba, así que el
  diálogo arrancaba vacío tras reiniciar el IDE.
- El **selector de intérprete Python** vuelve a funcionar: `refresh()`
  reutiliza el locator y arrancaba el escaneo con el `_cancel` que dejaba
  `shutdown()`, así que todos los bucles rompían al instante y el selector
  quedaba en 0 intérpretes para siempre (desde el arranque del IDE).
- El **gestor de atajos** (Preferences → Shortcuts) vuelve a funcionar:
  `resources.load_shortcuts()` nunca se llamaba al arrancar, así que la
  página abría vacía y los atajos personalizados guardados nunca se
  aplicaban. Además, las claves del diccionario de nombres de la página no
  coincidían con las de `resources.SHORTCUTS` (KeyError al abrir): quedaron
  alineadas 70/70 y las entradas huérfanas fuera.
- Las preferencias de **Swap File** (habilitar/deshabilitar + intervalo de
  sincronización) ahora mandan de verdad: `NSwapFile` usaba constantes
  hardcodeadas (`AUTOSAVE`/`AUTOSAVE_DELAY`) y el toggle y el intervalo de
  General → Swap File no hacían nada. El hot-exit y el autosave respetan
  ahora `SWAP_FILE` y `SWAP_FILE_INTERVAL` (segundos).
- La acción **Hide All (Except Editor)** (F11, menú View) estaba comentada
  desde el original aunque su implementación vivía en CentralWidget:
  ahora oculta y restaura los paneles desde el menú.

### Fixed

- `return` inside a `finally` block in `settings._suggested_pythons_paths`
  and `ntemplate_registry.register` (the `finally` swallowed exceptions and
  the return overrode the normal control flow). Python 3.15 reports this
  pattern as a `SyntaxWarning`.

## [0.1-alpha] — 2026-12-16

The first public alpha of the revived NINJA-IDE: the classic Python IDE ported to
modern Python and Qt6, rebuilt and audited step by step.

### Added

- **Python 3.10–3.13** support, with the test suite running on all four versions in CI.
- **PyQt6 (Qt6)** migration of the whole application (114 files).
- `pyproject.toml` (PEP 621) and the `ninja-ide` console entry point.
- **PyInstaller packages** for Linux (x86_64), Windows (x86_64) and macOS (arm64),
  built in CI and published on the Releases page.
- **New interface** (variant 4): top bar, a "Pregúntale al ninja" pill with a
  spinning shuriken, and a red status bar.
- **Three themes** with a live selector: *Ninja Rojo* (default), *Kitty Eldritch*
  and *Papel*.
- README rewritten with real screenshots (main window, Preferences, Kitty Eldritch).
- `CHANGELOG.md` (this file).

### Changed

- Removed the dead PyQt4 code (49 modules) and replaced the 2016 vendored
  `pycodestyle` / `pyflakes_mod` with the pip packages `pycodestyle` and `pyflakes`.
- CI moved to GitHub Actions v4/v5 (`Linux Tests` on 3.10–3.13, `dist` builds).
- Test suite grew to **133 tests** (85 when the revival started).

### Fixed

- **Startup crash on Python ≥ 3.11**: global inline regex flags (`(?x)`) in
  `gui/editor/syntaxes/python.json` and `highlighter.py` (`re.error`).
- `imp` (removed in Python 3.12) → `importlib`.
- `collections.Callable` → `collections.abc.Callable`; `basestring` → `str`.
- Windows: explicit UTF-8 when reading/writing files (file manager, swap file,
  project files) and file handles closed before rename.
- macOS: `OS_KEY` handling ported to PyQt6 (no more `TypeError`).
- Five crashes found while using the app for real (typing, Run, second run).
- Settings/theme/preferences leftovers that raised `KeyError` on missing sections.

### Known limitations (alpha)

- The **"Pregúntale al ninja"** panel is a **stub** (canned suggestions); a real AI
  assistant is planned for a later release.
- `web_inspector.py` has no Qt6 equivalent.
- Auto HDPI has no effect on Qt6 (Qt6 always scales).
- Some preferences pages are not wired into the Preferences dialog yet.
- QML rough edges (`Locator.qml` warnings) and a backlog of TODO/FIXME comments.

[0.1-alpha]: https://github.com/mrdamas/ninja-ide/releases/tag/v0.1-alpha

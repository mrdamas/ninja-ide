# Changelog

All notable changes to NINJA-IDE are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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

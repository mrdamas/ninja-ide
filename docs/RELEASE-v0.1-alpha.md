# NINJA-IDE v0.1-alpha

**The classic Python IDE is back — on Python 3.10–3.13 and Qt6.**

NINJA-IDE ("Ninja-IDE Is Not Just Another IDE") was one of the first Python IDEs
written *in* Python (2011–2013), and a whole generation of learners grew up with it.
This is the first public alpha of the revived fork: the old codebase brought back to
life, built and audited step by step. The goal has not changed — to be something
good for someone who is learning to use Python.

## What's in this alpha

- Runs on **Python 3.10–3.13** with **PyQt6 (Qt6)** — the complete Qt5 → Qt6
  migration (114 files).
- **Ready-to-run packages** for **Linux (x86_64)**, **Windows (x86_64)** and
  **macOS (arm64)**, built with PyInstaller in CI. No Python installation needed.
- **New look** (variant 4): top bar, "Pregúntale al ninja" pill with a spinning
  shuriken, red status bar.
- **Three themes** with live selector: *Ninja Rojo* (default), *Kitty Eldritch*,
  *Papel*.
- **133 passing tests**; CI green on Python 3.10, 3.11, 3.12 and 3.13.
- Dead PyQt4 code removed (49 modules); the 2016 vendored `pycodestyle` /
  `pyflakes_mod` replaced by the pip packages.

## Fixed

- Startup crash on Python ≥ 3.11 (global inline regex flags in the Python syntax
  definitions).
- `imp` → `importlib`, `collections.Callable` → `collections.abc.Callable`,
  `basestring` → `str`.
- Windows: explicit UTF-8 when reading/writing files; file handles closed before
  rename.
- macOS: `OS_KEY` ported to PyQt6.
- Five crashes found while using the app for real (typing, Run, second run).

## Known limitations (it's an alpha)

- **"Pregúntale al ninja" is a stub** — canned suggestions, not a working AI
  assistant yet.
- `web_inspector.py` has no Qt6 equivalent.
- Auto HDPI has no effect on Qt6.
- Some preferences pages are not wired to the Preferences dialog yet.
- QML rough edges and a backlog of TODO/FIXME comments.

## Linux note

On some distributions Qt6 needs the XCB cursor library:

```bash
sudo apt install libxcb-cursor0
```

## Downloads

| Platform | File |
| --- | --- |
| Linux x86_64 | `ninja-ide-linux-x86_64.tar.gz` |
| Windows x86_64 | `ninja-ide-windows-x86_64.tar.gz` |
| macOS arm64 | `ninja-ide-macos-arm64.tar.gz` |

Extract the archive and run the `ninja-ide` executable inside.

## Requirements (from source)

- Python 3.10+ (developed and tested on 3.12)
- PyQt6 6.6+
- `pip install -r requirements.txt` (installs `pyqt6>=6.6`, `jedi>=0.19`,
  `pycodestyle`, `pyflakes`)

---

*NINJA-IDE is free software under the GPL v3 or later. See
[COPYING](https://github.com/mrdamas/ninja-ide/blob/develop/COPYING).*

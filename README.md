# NINJA-IDE

**A simple, honest Python IDE for people learning to code.**

[![CI (dist.yml)](https://github.com/mrdamas/ninja-ide/actions/workflows/dist.yml/badge.svg)](https://github.com/mrdamas/ninja-ide/actions/workflows/dist.yml)

> ### Bienvenido/a
>
> NINJA-IDE es un IDE de Python pensado para quien está aprendiendo a programar.
> No intenta competir con VSCode ni con PyCharm: quiere ser algo bueno para alguien
> que está aprendiendo a usar Python — sencillo, sin sorpresas y con las herramientas
> que de verdad necesitas mientras aprendes. Este README está en inglés para que
> llegue a más gente, pero el proyecto y su comunidad hablan español. Pasa, siéntate
> y escribe tu primer `print("hola, mundo")`.

![NINJA-IDE main window](docs/img/ninja-ide-main.png)

---

## Table of contents

- [What is NINJA-IDE?](#what-is-ninja-ide)
- [Features](#features)
- [Themes](#themes)
- [AI control (MCP)](#ai-control-mcp)
- [Getting NINJA-IDE](#getting-ninja-ide)
  - [For users: release packages](#for-users-release-packages)
  - [For developers: run from source](#for-developers-run-from-source)
  - [Linux note: Qt6 and libxcb-cursor0](#linux-note-qt6-and-libxcb-cursor0)
- [Requirements](#requirements)
- [Project status](#project-status)
- [Credits](#credits)
- [License](#license)

## What is NINJA-IDE?

NINJA-IDE ("Ninja-IDE Is Not Just Another IDE") is a cross-platform Python IDE that
was born around 2011–2013, when a friendly community built one of the first Python
IDEs written *in* Python. Many people — including the maintainer of this fork —
learned to program with it.

This repository revives that classic IDE for modern Python: the old codebase now runs
on **Python 3.12** and **PyQt6**, with green CI on Linux, Windows and macOS. The goal
has not changed: **to be something good for someone who is learning to use Python**.
A small, honest IDE — not a platform, not an extension marketplace, not a VSCode
clone.

## Features

What NINJA-IDE actually does today:

- **Code editor** with Python syntax highlighting, line numbers and a code outline
  to jump between functions and classes.
- **Intellisense** (autocompletion and calltips) powered by
  [jedi](https://github.com/davidhalter/jedi).
- **On-the-fly checkers**: [pyflakes](https://github.com/PyCQA/pyflakes) for errors
  and [pycodestyle](https://github.com/PyCQA/pycodestyle) for style, shown as
  markers in the editor.
- **Run your files** with the output shown in the integrated panel
  (Terminal / Output tabs at the bottom).
- **Search in files** (with case-sensitive, whole-word, regular-expression and
  recursive options) in the bottom search panel.
- **Three themes**: *Ninja Rojo* (default), *Kitty Eldritch* and *Papel*.
- **Preferences dialog** to configure general behaviour, interface, execution and
  the editor (behaviour, display and intellisense).
- **Projects explorer** to keep your files organised.
- **"Pregúntale al ninja"** ("Ask the ninja") panel: an AI assistant panel that is
  **still in development** — right now it is a stub with canned suggestions, not a
  working assistant. It will grow in future releases; we would rather tell you that
  than pretend.

![Preferences dialog](docs/img/ninja-ide-preferences.png)

## Themes

Pick your look from the theme selector (or the Preferences dialog). Three themes
ship with v0.1-alpha: the warm *Ninja Rojo* (default), the cool *Kitty Eldritch* and
the light *Papel*.

| Ninja Rojo (default) | Kitty Eldritch |
| --- | --- |
| ![Ninja Rojo theme](docs/img/ninja-ide-main.png) | ![Kitty Eldritch theme](docs/img/ninja-ide-theme-kitty.png) |

## AI control (MCP)

NINJA-IDE ships an **MCP connector** so an AI assistant can drive the IDE:
create projects, open files and **type code into the editor live on screen**,
save and run. Start the IDE with `NINJA_MCP=1` and point any MCP client at the
stdio server `ninja-ide-mcp`. Full guide (tools, security, troubleshooting):
[docs/MCP.md](docs/MCP.md).

## Getting NINJA-IDE

### For users: release packages

The **v0.1-alpha** release includes ready-to-run packages (built with PyInstaller)
for **Linux, Windows and macOS**. Download the one for your system from the
[Releases page](https://github.com/mrdamas/ninja-ide/releases), extract it and run
the `ninja-ide` executable inside. No Python installation needed.

### For developers: run from source

If you want to poke at the code (or you are learning how an IDE works — a great
excuse), run it from source:

```bash
git clone https://github.com/mrdamas/ninja-ide.git
cd ninja-ide
pip install -r requirements.txt
python ninja-ide.py
```

`requirements.txt` installs exactly: `pyqt6>=6.6`, `jedi>=0.19`, `pycodestyle` and
`pyflakes`.

### Linux note: Qt6 and libxcb-cursor0

On some Linux distributions Qt6 needs the XCB cursor library at runtime and the app
will refuse to start without it. If you see an error mentioning `libxcb-cursor.so.0`:

```bash
sudo apt install libxcb-cursor0
```

(On Fedora/openSUSE the equivalent package is `xcb-util-cursor`.)

## Requirements

- **Python 3.10+** (developed and tested on 3.12)
- **PyQt6 6.6+**
- jedi, pyflakes and pycodestyle (installed automatically from `requirements.txt`)

## Project status

v0.1-alpha is an **alpha**, and we say it plainly: the core works and the codebase
has been audited and modernised, but the interface is still evolving and you may
find rough edges. What works today: editing, intellisense, checkers, running files,
search, themes and preferences. What is on the way: the "Pregúntale al ninja"
assistant (currently a stub), a smoother UI and more polish from real classroom
use.

Found a bug or have an idea? [Open an issue](https://github.com/mrdamas/ninja-ide/issues)
— that is how this project gets better.

## Credits

- The original **NINJA-IDE community** (2011–2013 and beyond), who built an IDE that
  a whole generation of Python learners used, including
  [the upstream project](https://github.com/ninja-ide/ninja-ide). This fork stands
  on their work.
- **Dámaso Ávila** ([@mrdamas](https://github.com/mrdamas)) for reviving NINJA-IDE
  for modern Python and keeping it simple and honest.
- The open-source tools that power it: PyQt6, jedi, pyflakes, pycodestyle and
  PyInstaller.

## License

NINJA-IDE is free software under the **GPL v3 or later** — see [COPYING](COPYING).

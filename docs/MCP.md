# Control de NINJA-IDE por IA — conector MCP

NINJA-IDE trae un **conector MCP** (Model Context Protocol) para que una IA
pueda controlar el IDE: crear proyectos, abrir archivos, **escribir código en
el editor** (se ve teclear en pantalla), guardar y ejecutar.

```
┌──────────────┐  stdio (MCP)  ┌────────────────┐  TCP 127.0.0.1:8901  ┌───────────────┐
│  Tu IA /     │ ────────────► │  ninja-ide-mcp │ ───────────────────► │  NINJA-IDE    │
│  cliente MCP │               │  (stdio)       │   token + JSON línea │  (puente)     │
└──────────────┘               └────────────────┘                      └───────────────┘
```

Dos piezas:

| Pieza | Qué es | Dónde |
| --- | --- | --- |
| **Puente** | servidor TCP local dentro del IDE (solo 127.0.0.1, con token) | `ninja_ide/core/mcp_bridge.py` |
| **Servidor MCP** | habla MCP por stdio con tu cliente y manda órdenes al puente | paquete `ninja_ide_mcp/`, entry point `ninja-ide-mcp` |

## 1. Activar el puente en el IDE

El puente **solo se activa si lo pides** (el IDE normal no abre ningún socket):

```bash
NINJA_MCP=1 ninja-ide          # o: NINJA_MCP=8901 ninja-ide
```

Al arrancar imprime una línea como:

```
[NINJA-MCP] puente escuchando en 127.0.0.1:8901 (token: /home/tu-usuario/.ninja_ide/mcp_token)
```

* `NINJA_MCP=1` (o `NINJA_MCP=on`) usa el puerto por defecto **8901**;
  `NINJA_MCP=<número>` fija otro puerto (≥ 1024). Ojo: `1` significa
  «activo», **no** el puerto 1.
* `NINJA_MCP_TOKEN=<token>` fija el token; si no, se usa el de
  `~/.ninja_ide/mcp_token` (permisos 600) o se genera uno nuevo si no existe.
  El token es **estable entre arranques del IDE**: el servidor MCP lo relée en
  cada llamada, así que reiniciar el IDE no rompe la conexión.

## 2. Conectar una IA (cliente MCP stdio)

El servidor MCP es **stdio, sin dependencias**: cualquier cliente MCP puede
lanzarlo. Configuración genérica:

```json
{
  "mcpServers": {
    "ninja-ide": {
      "command": "ninja-ide-mcp"
    }
  }
}
```

Si no está el entry point en el PATH, la forma equivalente sirve siempre que
el paquete `ninja-ide` esté instalado en ese intérprete:

```json
{
  "mcpServers": {
    "ninja-ide": {
      "command": "python3",
      "args": ["-m", "ninja_ide_mcp"]
    }
  }
}
```

Ajustes opcionales (o variables de entorno) cuando el puente no está en los
valores por defecto:

| Argumento | Variable de entorno | Default |
| --- | --- | --- |
| `--host` | `NINJA_MCP_HOST` | `127.0.0.1` |
| `--port` | `NINJA_MCP_PORT` | `8901` |
| `--token` | `NINJA_MCP_TOKEN` | contenido de `~/.ninja_ide/mcp_token` |

## 3. Herramientas que expone

| Herramienta | Qué hace | Argumentos |
| --- | --- | --- |
| `ide_status` | versión, archivos abiertos, archivo activo | — |
| `create_project` | crea un proyecto Python (carpeta + `.nja` + `main.py`/`setup.py`/`__init__.py`) y lo abre en el explorador | `name`, `base_path?`, `description?`, `license?` |
| `open_file` | abre un archivo en el editor | `path`, `line?` |
| `type_text` | **escribe en el editor activo como si se tecleara** (visible en pantalla) | `text`, `replace_all?`, `chunk_chars?`, `delay_ms?` |
| `read_file` | lee contenido (editor si está abierto, disco si no) | `path?` |
| `save_file` | guarda el editor activo | — |
| `list_editors` | lista los archivos abiertos | — |
| `run_file` | ejecuta un archivo con el Run del IDE | `path?` |

## 4. Seguridad

* El puente **solo escucha en 127.0.0.1** — nunca en la red.
* Cada petición lleva el **token** (`hmac.compare_digest`); sin token correcto
  no se ejecuta nada.
* Sin `NINJA_MCP` el puente **no existe**: el IDE queda como siempre.
* Con `type_text` una IA puede escribir en tus archivos: como con cualquier
  herramienta de edición, revísalo en el editor (está viéndose).

## 5. Prueba rápida desde una terminal

Con el IDE corriendo (`NINJA_MCP=1`), esto habla directo con el puente:

```bash
python3 - <<'EOF'
import json, socket
token = open("/home/tu-usuario/.ninja_ide/mcp_token").read().strip()
req = {"id": 1, "token": token, "method": "ide_status", "params": {}}
s = socket.create_connection(("127.0.0.1", 8901), timeout=10)
s.sendall(json.dumps(req).encode() + b"\n")
print(s.recv(65536).decode())
EOF
```

## 6. Solución de problemas

| Síntoma | Causa | Arreglo |
| --- | --- | --- |
| `el puente cerró la conexión` | el IDE no está o no corre con `NINJA_MCP=1` | arranca el IDE con la variable |
| `token incorrecto` | el token del servidor no coincide con el del IDE | usa el contenido de `~/.ninja_ide/mcp_token` o fija `NINJA_MCP_TOKEN` en ambos lados |
| `TimeoutError: el IDE no respondió` | diálogo modal abierto o el IDE colgado | cierra el diálogo y reintenta |

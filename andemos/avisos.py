"""Deja un aviso en los issues del repositorio. Si ya hay uno abierto con ese título lo actualiza, y sin texto lo cierra."""
import json
import subprocess
import sys
from pathlib import Path


def gh(*orden):
    return subprocess.run(["gh", *orden], check=True, capture_output=True, text=True, encoding="utf-8").stdout


def avisar(titulo, texto=None, gh=gh):
    abiertos = json.loads(gh("issue", "list", "--state", "open", "--limit", "100", "--json", "number,title"))
    numero = next((str(i["number"]) for i in abiertos if i["title"] == titulo), None)
    cuerpo = "```\n" + texto.replace("```", "'''") + "\n```" if texto else None
    if texto and numero:
        gh("issue", "edit", numero, "--body", cuerpo)
    elif texto:
        gh("issue", "create", "--title", titulo, "--body", cuerpo)
    elif numero:
        gh("issue", "close", numero, "--comment", "Ya se pudieron leer.")


if __name__ == "__main__":
    avisar(sys.argv[1], Path(sys.argv[2]).read_text(encoding="utf-8").strip()[:60000] if len(sys.argv) > 2 else None)

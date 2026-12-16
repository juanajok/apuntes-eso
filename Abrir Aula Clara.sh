#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH"
python_local=python3
for entorno in .venv/asistente .venv; do
    if [ -x "$entorno/bin/python" ] && "$entorno/bin/python" -c 'import yaml' 2>/dev/null; then
        python_local="$entorno/bin/python"
        break
    fi
done
exec "$python_local" scripts/aula.py

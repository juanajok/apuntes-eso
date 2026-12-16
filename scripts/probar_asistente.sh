#!/usr/bin/env bash
# Preparación aislada y comprobación del asistente en los tres motores.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv/asistente
python_local=.venv/asistente/bin/python
export PLAYWRIGHT_BROWSERS_PATH="$PWD/.venv/pw-browsers"
"$python_local" -m pip install -r requirements.txt playwright
"$python_local" scripts/actualizar_asistente.py --check
node tests/asistente.mjs
"$python_local" -m playwright install chromium firefox webkit
fallo=0
for motor in chromium firefox webkit; do
    "$python_local" tests/navegador_aula.py "$motor" || fallo=1
    "$python_local" tests/navegador.py "$motor" || fallo=1
done
exit "$fallo"

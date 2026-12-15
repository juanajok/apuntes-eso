#!/usr/bin/env bash
# Renderiza el libro completo a HTML, PDF y ODT.
#
# Por qué existe: hasta ahora "renderizar" era una instrucción suelta
# (`quarto render`) que había que recordar y para la que había que tener
# instalado quarto, un motor LaTeX (para PDF) y nada más que Pandoc (para
# ODT, que quarto delega en Pandoc igual que hace con docx). Este script
# junta las tres, no aborta al primer fallo -si el PDF falla por falta de
# paquetes LaTeX, HTML y ODT se generan igual-, y al final dice exactamente
# qué se generó, dónde y qué falló.
#
# Uso:
#   scripts/publicar.sh                # los tres formatos
#   scripts/publicar.sh html odt       # solo los que se pidan
#
# Requisitos (se comprueban antes de arrancar, con instrucciones si falta
# alguno): quarto >= 1.3, pandoc (lo trae quarto empaquetado, no hace falta
# instalarlo aparte), un motor LaTeX para PDF (quarto puede instalarse uno
# propio con `quarto install tinytex`, o vale cualquier TeX Live/MiKTeX del
# sistema).

set -uo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ" || exit 1

FORMATOS=("$@")
if [ ${#FORMATOS[@]} -eq 0 ]; then
    FORMATOS=(html pdf odt)
fi

if ! command -v quarto >/dev/null 2>&1; then
    cat <<'EOF'
No se encuentra `quarto` en el PATH.

Este proyecto necesita Quarto (>= 1.3) para renderizar el libro; no es una
dependencia de Python ni de este repositorio, se instala aparte:

  https://quarto.org/docs/get-started/

En Linux, si no quieres usar el instalador gráfico:
  curl -LO https://quarto.org/download/latest/quarto-linux-amd64.deb
  sudo apt install ./quarto-linux-amd64.deb

Después de instalarlo, ejecuta `quarto check` para confirmar que ve un motor
de PDF (LaTeX) y Pandoc, y vuelve a lanzar este script.
EOF
    exit 1
fi

echo "quarto: $(quarto --version)"

declare -A RUTA_SALIDA=(
    [html]="_publicado/index.html"
    [pdf]="_publicado/Apuntes-de-Ciencias-ESO.pdf"
    [odt]="_publicado/Apuntes-de-Ciencias-ESO.odt"
)

FALLOS=0
RESUMEN=()

for fmt in "${FORMATOS[@]}"; do
    echo
    echo "=== Renderizando $fmt ==="
    if quarto render --to "$fmt"; then
        salida="${RUTA_SALIDA[$fmt]:-_publicado/}"
        if [ -e "$salida" ]; then
            tam=$(du -h "$salida" 2>/dev/null | cut -f1)
            RESUMEN+=("OK    $fmt  ->  $salida  ($tam)")
        else
            RESUMEN+=("OK*   $fmt  ->  revisa _publicado/, no se encontró el nombre esperado ($salida)")
        fi
    else
        RESUMEN+=("FALLO $fmt  ->  ver el error de arriba")
        FALLOS=$((FALLOS + 1))
    fi
done

echo
echo "=== Resumen ==="
printf '%s\n' "${RESUMEN[@]}"

if [ "$FALLOS" -gt 0 ]; then
    echo
    echo "$FALLOS formato(s) no se generaron. Si es el PDF y el error menciona"
    echo "paquetes de LaTeX que faltan, prueba:"
    echo "  quarto install tinytex"
    echo "y relanza solo ese formato: scripts/publicar.sh pdf"
    exit 1
fi

echo
echo "Los $((${#FORMATOS[@]})) formatos se generaron correctamente en _publicado/."

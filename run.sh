#!/usr/bin/env bash
#
# run.sh – udělá úplně vše: z dat vyrobí kompletní PDF výstupy.
#
#   Reálná data (default):
#     inputs/Semestralni projekt.html  -->  vysledky.csv  -->  outputs/*.pdf
#       1) extract.py   : HTML -> vysledky.csv
#       2) makepdf.py   : souhrnné outputs/projekty.pdf
#       3) makepdf.py   : jednotlivá outputs/projekty_pdf/{poradi}_{login}.pdf
#
#   Ukázková data (--example):
#     existující examples/projects/*.png + examples/vysledky.csv  -->  examples/outputs/*.pdf
#     (NEpředělává HTML – vysledky.csv pro ukázky už existuje; akceptuje PNG)
#
# Další přepínače (--min, --page, --dpi, --quality, ...) se předají makepdf.py.
#
# Příklady:
#   ./run.sh                      # reálná data, default nastavení
#   ./run.sh --min 60             # reálná data, hranice bodů 60
#   ./run.sh --example            # ukázková data -> examples/outputs/
#   ./run.sh --example --page A4  # ukázky na A4

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$ROOT/venv/bin/python"
[ -x "$PY" ] || PY="python3"

# je mezi argumenty --example?
EXAMPLE=0
for a in "$@"; do
    [ "$a" = "--example" ] && EXAMPLE=1
done

if [ "$EXAMPLE" -eq 1 ]; then
    echo "==> Režim: UKÁZKOVÁ data (examples/)"
    if [ ! -f "$ROOT/examples/vysledky.csv" ]; then
        echo "Chybí examples/vysledky.csv – spusť nejdřív:" >&2
        echo "    $PY make_examples.py && $PY make_example_projects.py" >&2
        exit 1
    fi
else
    echo "==> Režim: REÁLNÁ data (inputs/)"
    echo "--> [1/3] HTML -> vysledky.csv (extract.py)"
    "$PY" "$ROOT/extract.py"
fi

echo "--> Souhrnné PDF (makepdf.py all)"
"$PY" "$ROOT/makepdf.py" all "$@"

echo "--> Jednotlivá PDF (makepdf.py --split all)"
"$PY" "$ROOT/makepdf.py" --split all "$@"

echo "==> Hotovo."

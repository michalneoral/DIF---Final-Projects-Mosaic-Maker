#!/usr/bin/env bash
#
# install.sh – příprava prostředí pro DIF Mosaic Maker.
#   1) vytvoří (nebo doplní) venv/ nejnovějším dostupným Pythonem 3.12+
#   2) nainstaluje Python závislosti z requirements.txt
#   3) zkontroluje systémový TTF font s diakritikou (jen poradí, neinstaluje)
#
# Použití:  ./install.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$ROOT/venv"

# --- 1) najdi vhodný python (≥ 3.12) -------------------------------------
PYBIN=""
for c in python3.13 python3.12 python3; do
    if command -v "$c" >/dev/null 2>&1; then
        ver="$("$c" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
        major="${ver%%.*}"; minor="${ver#*.}"
        if [ "$major" -eq 3 ] && [ "$minor" -ge 12 ]; then
            PYBIN="$c"; break
        fi
    fi
done
if [ -z "$PYBIN" ]; then
    echo "CHYBA: nenašel jsem Python 3.12+ (zkoušel jsem python3.13/3.12/python3)." >&2
    exit 1
fi
echo "==> Python: $PYBIN ($("$PYBIN" --version 2>&1))"

# --- 2) venv + závislosti -------------------------------------------------
if [ -d "$VENV" ]; then
    echo "==> venv/ už existuje – jen doinstaluji závislosti."
else
    echo "==> Vytvářím venv/"
    "$PYBIN" -m venv "$VENV"
fi
"$VENV/bin/pip" install -U pip >/dev/null
"$VENV/bin/pip" install -r "$ROOT/requirements.txt"
echo "==> Závislosti nainstalovány:"
"$VENV/bin/python" -c "import PIL, reportlab; print('    Pillow', PIL.__version__, '| reportlab', reportlab.Version)"

# --- 3) kontrola fontu s diakritikou -------------------------------------
FONTS=(
    /usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf
    /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
)
have_font=0
for f in "${FONTS[@]}"; do
    [ -f "$f" ] && have_font=1 && break
done
if [ "$have_font" -eq 1 ]; then
    echo "==> Font s diakritikou OK ($f)"
else
    echo "!!  Nenašel jsem TTF font s českou diakritikou (Liberation / DejaVu)." >&2
    echo "    Titulky se jmény autorů by se nevykreslily správně. Doinstaluj např.:" >&2
    echo "        sudo apt install fonts-liberation        # Debian/Ubuntu" >&2
    echo "        sudo dnf install liberation-sans-fonts   # Fedora" >&2
fi

# --- hotovo ---------------------------------------------------------------
cat <<EOF

==> Hotovo. Spuštění:
    ./run.sh             # reálná data (inputs/ -> outputs/)
    ./run.sh --example   # ukázková data (examples/ -> examples/outputs/)
EOF

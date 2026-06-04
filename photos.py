#!/usr/bin/env python3
"""Najde 10 správných soutěžních TIFF fotografií pro daný projekt (dle username).

Pravidla:
- Správné fotky se jmenují  <username>_<NN>_<popis>.tif[f]  kde NN je 1..10.
- Hledá se rekurzivně i ve vnořených složkách neurčitých názvů
  (např. hotovo/, END/, RES/, Odevzdani/).
- Ignoruje se navíc přidané smetí: obaly DVD/alba (cover.tif, *_DVD_*),
  cokoliv bez číselného indexu 1..10, a macOS resource-forky (__MACOSX, ._*).
- Řadí se číselně podle indexu (zvládá i nezarovnané 1..10 vs 01..10).

Použití:
    ./venv/bin/python photos.py <username>      # vypíše cesty k 10 fotkám
    ./venv/bin/python photos.py --all           # projede všechny loginy z vysledky.csv
    ./venv/bin/python photos.py --all --abs      # absolutní cesty
"""

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUTS = ROOT / "inputs"      # vstupní data: projektové složky + HTML
OUTPUTS = ROOT / "outputs"    # hotová PDF
CSV = ROOT / "vysledky.csv"
TIFF_SUFFIXES = {".tif", ".tiff"}
EXPECTED = 10


def project_dir(username: str, root: Path = INPUTS) -> Path | None:
    """Najde kořenovou složku projektu pro daný username (ve složce inputs/)."""
    exact = root / username
    if exact.is_dir():
        return exact
    # Záloha: jakákoliv složka, jejíž název obsahuje username (např. 21_projekt_5_romusole)
    if root.is_dir():
        for p in sorted(root.iterdir()):
            if p.is_dir() and username in p.name:
                return p
    return None


def find_photos(username: str, root: Path = INPUTS,
                suffixes=TIFF_SUFFIXES) -> list[Path]:
    """Vrátí seznam správných fotek (ideálně 10) seřazený dle indexu.

    Hledá soubory s příponou z `suffixes` (default TIFF; pro ukázky i .png)."""
    d = project_dir(username, root)
    if d is None:
        return []

    pat = re.compile(rf"^{re.escape(username)}_0*(\d{{1,2}})(?:_|\.)", re.IGNORECASE)
    found: dict[int, list[Path]] = {}
    for p in d.rglob("*"):
        if not p.is_file():
            continue
        if "__MACOSX" in p.parts or p.name.startswith("._"):
            continue
        if p.suffix.lower() not in suffixes:
            continue
        m = pat.match(p.name)
        if not m:
            continue
        idx = int(m.group(1))
        if not 1 <= idx <= EXPECTED:
            continue
        found.setdefault(idx, []).append(p)

    result: list[Path] = []
    for idx in sorted(found):
        result.extend(sorted(found[idx]))
    return result


def _fmt(paths: list[Path], absolute: bool) -> list[str]:
    if absolute:
        return [str(p) for p in paths]
    return [str(p.relative_to(ROOT)) for p in paths]


def _loginy_from_csv() -> list[str]:
    if not CSV.exists():
        print(f"Chybí {CSV} – spusť nejdřív extract.py.", file=sys.stderr)
        return []
    with CSV.open(encoding="utf-8") as f:
        return [row["Login"] for row in csv.DictReader(f) if row.get("Login")]


def main(argv: list[str]) -> int:
    absolute = "--abs" in argv
    args = [a for a in argv if a != "--abs"]

    if not args or args == ["--all"]:
        loginy = _loginy_from_csv()
        if not loginy:
            return 1
        anomalie = []
        for login in loginy:
            photos = find_photos(login)
            mark = "OK" if len(photos) == EXPECTED else f"!! {len(photos)}"
            print(f"=== {login}  ({mark}) ===")
            for line in _fmt(photos, absolute):
                print(f"  {line}")
            if len(photos) != EXPECTED:
                anomalie.append((login, len(photos)))
        if anomalie:
            print("\n!! Pozor – nesedí počet 10 u:")
            for login, n in anomalie:
                print(f"   {login}: {n}")
        else:
            print("\nVšechny projekty mají přesně 10 fotek.")
        return 0

    username = args[0]
    photos = find_photos(username)
    if not photos:
        print(f"Pro '{username}' jsem nenašel žádné fotky.", file=sys.stderr)
        return 2
    for line in _fmt(photos, absolute):
        print(line)
    if len(photos) != EXPECTED:
        print(f"\n!! Pozor: nalezeno {len(photos)} fotek místo {EXPECTED}.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

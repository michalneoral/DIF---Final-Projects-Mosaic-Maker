#!/usr/bin/env python3
"""Vytáhne tabulkové výsledky autorů ze souboru 'Semestralni projekt.html'.

Z každého hlavičkového řádku projektu načte pořadí, jméno autora a body
(Obsah / Forma / Originalita / Celkem / počet hlasů) a uloží je do CSV.
"""

import csv
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "inputs" / "Semestralni projekt.html"
OUT = ROOT / "vysledky.csv"

# Hlavičkový řádek vypadá takto:
# <tr bgcolor="#EEEEEE"><th ...>1. <a name="">Jakub Pelc</a> - <a href="...">PDF</a> </th>
#   <th ...>Obsah: 47 Forma: 24 Orig.: 24</th><th ...>celkem: 95 (4 x)
ROW_RE = re.compile(
    r'(\d+)\.\s*<a name="">(.*?)</a>'          # pořadí + jméno
    r'.*?Obsah:\s*(\d+)\s*Forma:\s*(\d+)\s*Orig\.?:\s*(\d+)'  # dílčí body
    r'.*?celkem:\s*(\d+)\s*\((\d+)\s*x\)',     # celkem + počet hlasů
    re.DOTALL,
)

# Login (username) je v URL fotek jako parametr s=..., např. ?...&s=pelcjaku&...
LOGIN_RE = re.compile(r'(?:&amp;|[?&;])s=([A-Za-z0-9]+)')


def main() -> int:
    if not SRC.exists():
        print(f"Soubor nenalezen: {SRC}", file=sys.stderr)
        return 1

    text = SRC.read_text(encoding="utf-8")
    matches = list(ROW_RE.finditer(text))
    rows = []
    for i, m in enumerate(matches):
        rank, name, obsah, forma, orig, celkem, hlasu = m.groups()
        # Blok autora = od konce jeho hlavičky po začátek další (nebo do konce souboru)
        block_end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[m.end():block_end]
        login_m = LOGIN_RE.search(block)
        login = login_m.group(1) if login_m else ""
        rows.append(
            {
                "Poradi": int(rank),
                "Login": login,
                "Autor": html.unescape(name).strip(),
                "Obsah": int(obsah),
                "Forma": int(forma),
                "Originalita": int(orig),
                "Celkem": int(celkem),
                "Hlasu": int(hlasu),
            }
        )

    if not rows:
        print("Nenašel jsem žádné výsledky – zkontroluj formát HTML.", file=sys.stderr)
        return 2

    fieldnames = ["Poradi", "Login", "Autor", "Obsah", "Forma", "Originalita", "Celkem", "Hlasu"]
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    # Výpis do konzole pro kontrolu
    w = max(len(r["Autor"]) for r in rows)
    lw = max(len(r["Login"]) for r in rows)
    print(f"{'#':>2}  {'Login':<{lw}}  {'Autor':<{w}}  Obsah  Forma  Orig.  Celkem  Hlasů")
    for r in rows:
        print(
            f"{r['Poradi']:>2}  {r['Login']:<{lw}}  {r['Autor']:<{w}}  "
            f"{r['Obsah']:>5}  {r['Forma']:>5}  {r['Originalita']:>5}  "
            f"{r['Celkem']:>6}  {r['Hlasu']:>5}"
        )
    print(f"\nNačteno {len(rows)} autorů → {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

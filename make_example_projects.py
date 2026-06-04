#!/usr/bin/env python3
"""Vygeneruje ukázkové ("example") projekty do examples/projects/ + examples/vysledky.csv.

Každý projekt = složka s 10 obrázky (kopie referenčních karet z examples/).
Charakter projektu určuje body (deterministicky, viz score()):

  A) všech 10 obrázků stejných          -> nejvíc bodů (konzistentní série)
  B) stejný poměr, náhodný mix orientací -> méně (nejednotná orientace)
  C) mix všech rozměrů                   -> nejméně ("na vyřezení"), jen jeden

Jména autorů jsou slovní hříčky symbolizující charakter projektu
(např. "Dvakutřem Naširoký" = poměr 2:3 na šířku).

Náhodnost je nasazená pevným seedem -> reprodukovatelné.
"""

import csv
import random
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"
PROJECTS = EXAMPLES / "projects"
CSV_OUT = EXAMPLES / "vysledky.csv"

random.seed(42)

# variant (poměr, orientace) -> referenční soubor v examples/
REF = {
    ("2:3", "sirka"): "2-3_na_sirku_3650x2433.png",
    ("2:3", "vyska"): "2-3_na_vysku_2433x3650.png",
    ("4:3", "sirka"): "4-3_na_sirku_3244x2433.png",
    ("4:3", "vyska"): "4-3_na_vysku_2433x3244.png",
    ("1:1", "ctverec"): "1-1_ctverec_2433x2433.png",
    ("16:9", "sirka"): "16-9_na_sirku_4325x2433.png",
    ("16:9", "vyska"): "16-9_na_vysku_2433x4325.png",
}
# krátký popis do názvu souboru (-> caption v PDF)
DESC = {
    ("2:3", "sirka"): "2-3_na_sirku",
    ("2:3", "vyska"): "2-3_na_vysku",
    ("4:3", "sirka"): "4-3_na_sirku",
    ("4:3", "vyska"): "4-3_na_vysku",
    ("1:1", "ctverec"): "1-1_ctverec",
    ("16:9", "sirka"): "16-9_na_sirku",
    ("16:9", "vyska"): "16-9_na_vysku",
}
ALL = list(REF.keys())


# --- recepty na složení projektu -----------------------------------------
def same(variant):
    return [variant] * 10


def orient_mix(ratio):
    """Stejný poměr, náhodný počet na šířku a na výšku (dohromady 10)."""
    n_sirka = random.randint(2, 8)
    rec = [(ratio, "sirka")] * n_sirka + [(ratio, "vyska")] * (10 - n_sirka)
    random.shuffle(rec)
    return rec


def all_mix():
    """Mix úplně všeho – každý variant aspoň jednou + náhodné dorovnání na 10."""
    rec = list(ALL) + [random.choice(ALL) for _ in range(10 - len(ALL))]
    random.shuffle(rec)
    return rec


# (login, autor, recept, popis)  – pořadí jen pro stabilní tie-break
PROJECTS_DEF = [
    ("dva3sir", "Dvakutřem Naširoký", same(("2:3", "sirka")), "všech 10 stejných · 2:3 na šířku"),
    ("dva3vys", "Dvakutřem Navysoký", same(("2:3", "vyska")), "všech 10 stejných · 2:3 na výšku"),
    ("ctyr3sir", "Čtyřikutřem Naširoký", same(("4:3", "sirka")), "všech 10 stejných · 4:3 na šířku"),
    ("ctyr3vys", "Čtyřikutřem Navysoký", same(("4:3", "vyska")), "všech 10 stejných · 4:3 na výšku"),
    ("jedna1", "Jedenkujedný Čtvercový", same(("1:1", "ctverec")), "všech 10 stejných · čtverec 1:1"),
    ("sest9sir", "Šestnáctkudevíti Přeširoký", same(("16:9", "sirka")), "všech 10 stejných · 16:9 na šířku (přes limit)"),
    ("sest9vys", "Šestnáctkudevíti Přesvysoký", same(("16:9", "vyska")), "všech 10 stejných · 16:9 na výšku (přes limit)"),
    ("dva3mix", "Dvakutřem Semtamský", orient_mix("2:3"), "stejný poměr 2:3, náhodný mix orientací"),
    ("ctyr3mix", "Čtyřikutřem Nerozhodný", orient_mix("4:3"), "stejný poměr 4:3, náhodný mix orientací"),
    ("vsehomix", "Všehochuť Vyhazovský", all_mix(), "mix všech rozměrů („na vyřezení“)"),
]


def score(recipe):
    """Body podle složení: konzistence = nejvíc, mix všeho = nejmíň."""
    ratios = {r for (r, o) in recipe}
    variants = set(recipe)
    over = sum(1 for (r, o) in recipe if r == "16:9")  # přes limit
    if len(ratios) >= 3:
        base = 40                       # C) mix všeho
    elif len(variants) == 1:
        base = 100                      # A) všech 10 stejných
    else:                               # B) stejný poměr, mix orientací
        maj = max(Counter(recipe).values())
        base = 70 + (maj - (10 - maj))  # čím vyrovnanější, tím méně
    penalty = round(25 * over / 10)     # srážka za 16:9 přes limit
    return max(5, base - penalty)


def split_points(celkem):
    """Rozdělí celkové body na Obsah/Forma/Originalita (~50/25/25)."""
    obsah = round(celkem * 0.5)
    forma = round(celkem * 0.25)
    orig = celkem - obsah - forma
    return obsah, forma, orig


def main():
    if not REF:
        return 1
    # ověř, že referenční karty existují
    missing = [f for f in REF.values() if not (EXAMPLES / f).is_file()]
    if missing:
        print("Chybí referenční obrázky (spusť nejdřív make_examples.py):",
              ", ".join(missing), file=sys.stderr)
        return 1

    if PROJECTS.exists():
        shutil.rmtree(PROJECTS)
    PROJECTS.mkdir(parents=True)

    rows = []
    for order, (login, autor, recipe, popis) in enumerate(PROJECTS_DEF):
        pdir = PROJECTS / login
        pdir.mkdir()
        for i, variant in enumerate(recipe, start=1):
            name = f"{login}_{i:02d}_{DESC[variant]}.png"
            shutil.copyfile(EXAMPLES / REF[variant], pdir / name)
        rows.append({
            "Login": login, "Autor": autor, "Celkem": score(recipe),
            "Hlasu": 4, "Popis": popis, "_order": order,
        })

    # seřaď podle bodů (sestupně), stabilně dle pořadí v definici
    rows.sort(key=lambda r: (-r["Celkem"], r["_order"]))

    # žádné shodné body: vynuť striktně klesající řadu (sníží jen kolize)
    for prev, r in zip(rows, rows[1:]):
        if r["Celkem"] >= prev["Celkem"]:
            r["Celkem"] = prev["Celkem"] - 1

    # pořadí + rozdělení bodů (až z finální hodnoty)
    for poradi, r in enumerate(rows, start=1):
        r["Poradi"] = poradi
        r["Obsah"], r["Forma"], r["Originalita"] = split_points(r["Celkem"])

    fields = ["Poradi", "Login", "Autor", "Obsah", "Forma",
              "Originalita", "Celkem", "Hlasu", "Popis"]
    with CSV_OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in fields})

    # výpis
    aw = max(len(r["Autor"]) for r in rows)
    print(f"Vytvořeno {len(rows)} ukázkových projektů v {PROJECTS}/")
    print(f"{'#':>2}  {'Login':<9} {'Autor':<{aw}}  {'body':>4}  popis")
    for r in rows:
        print(f"{r['Poradi']:>2}  {r['Login']:<9} {r['Autor']:<{aw}}  "
              f"{r['Celkem']:>4}  {r['Popis']}")
    print(f"\n→ {CSV_OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

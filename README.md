# DIF – Final Projects Mosaic Maker

*Generátor přehledových PDF mozaik finálních projektů předmětu **DIF** – pro tisk náhledů na výstavu.*
*PDF overview generator for the final projects of the **DIF** course – for printing previews for the exhibition.*

🇨🇿 [Česky](#-česky) · 🇬🇧 [English](#-english)

![Ukázkový výstup / Example output](examples/preview/example_pages.png)

> Vlevo konzistentní projekt (100 b.), vpravo chaotický „mix všeho" (≤ 55 b.) z ukázkových dat.
> Left: a consistent project (100 pts); right: a chaotic "mix of everything" (≤ 55 pts) from the example data.

---

## 🇨🇿 Česky

### Co to je
Nástroj pro předmět **DIF** (A7B33DIF, FEL ČVUT) a jeho **finální fázi – vyhodnocování
semestrálních projektů**. Z výsledkové listiny hlasování (HTML) a odevzdaných fotografií
vyrobí přehledová **PDF**, kde má **každý autor jednu stranu** s deseti fotkami – vhodné
k tisku náhledů všech projektů **na výstavu**.

Zadání projektu: <https://cw.fel.cvut.cz/wiki/courses/a7b33dif/04_projektaesej>

### Co dělá
- Z `inputs/Semestralni projekt.html` vytáhne pořadí, jména autorů a body → `vysledky.csv`.
- Pro každého autora najde jeho **10 soutěžních fotek** (i ve vnořených složkách, s odfiltrováním
  smetí jako obaly DVD nebo macOS `__MACOSX`).
- Vysází **A3 PDF**: nahoře titulek `Jméno Příjmení – body b.`, pod ním 10 fotek (zvětšených
  na co největší plochu, původní orientace, 300 DPI) a pod každou stylovaný popisek.

### Struktura repozitáře
```
inputs/      vstup: HTML výsledků + odevzdané složky projektů   (necommituje se)
outputs/     hotová PDF                                          (necommituje se)
examples/    ukázková data, referenční karty rozměrů, náhledy
extract.py            HTML  -> vysledky.csv
photos.py             najde 10 správných fotek pro daný login
makepdf.py            vysází PDF
make_examples.py      vygeneruje referenční karty rozměrů
make_example_projects.py  vygeneruje ukázkové projekty + jejich vysledky.csv
run.sh                spustí celý pipeline (vše najednou)
```

### Požadavky
- **Python 3.12+**
- **Pillow** a **ReportLab** (viz `requirements.txt` / `pyproject.toml`)
- **TTF font s diakritikou** – `fonts-liberation` (fallback `fonts-dejavu-core`).
  Bez něj se česká/slovenská písmena s háčky v titulcích nevykreslí správně.
- *(volitelné)* `poppler-utils` (`pdftoppm`) jen pro generování náhledů.

### Instalace
```bash
./install.sh            # vytvoří venv/, nainstaluje závislosti, zkontroluje font
```
Ručně:
```bash
python3.12 -m venv venv
venv/bin/pip install -r requirements.txt
sudo apt install fonts-liberation      # font s diakritikou (Debian/Ubuntu)
```

### Použití
**Stažení projektů z BRUTE:** všechny odevzdané projekty stáhneš naráz v odevzdávacím
systému **BRUTE** tlačítkem **„Download all uploads for this assignment"** (ikona *D*
u sloupce daného úkolu):

![Stažení všech projektů z BRUTE](docs/brute_download.png)

Stažený archiv rozbal do `inputs/`. Výsledkovou listinu hlasování ulož jako
`inputs/Semestralni projekt.html`.

**Reálná data:** odevzdané složky projektů a soubor `Semestralni projekt.html` v `inputs/`, pak:
```bash
./run.sh               # HTML -> vysledky.csv -> outputs/projekty.pdf + outputs/projekty_pdf/
```
**Ukázka** (bez reálných dat, z přiložených příkladů):
```bash
./run.sh --example     # -> examples/outputs/
```
Další volby (předají se do `makepdf.py`):
```bash
./run.sh --min 60      # hranice bodů: pod ní se v titulku zobrazí "≤ 60 b."
./run.sh --page A4     # formát stránky (default A3)
```

#### Přepínače `makepdf.py`
| Přepínač | Význam |
|---|---|
| `--min N` | hranice bodů; při N a méně se zobrazí `≤ N` (default 55) |
| `--page A3\|A4` | formát stránky (default A3) |
| `--dpi N` | cílové rozlišení fotek (default 300) |
| `--quality N` | JPEG kvalita 1–95 (default 92) |
| `--split` | každý autor do vlastního PDF `{pořadí}_{login}.pdf` |
| `--example` | ukázková data (čte i PNG), výstup do `examples/outputs/` |
| `--inputs DIR` / `--csv FILE` / `--outdir DIR` | vlastní cesty |

### Jak se vybírá 10 fotek
`photos.py` hledá soubory `<login>_<NN>_<popis>` (NN = 1–10) rekurzivně i ve vnořených
složkách neurčitých názvů, ignoruje smetí (`cover`, `*_DVD_*`, `__MACOSX/`, macOS
resource-forky) a řadí **číselně** (zvládá i nezarovnané `1`…`10`). Spárování je přes login.

### Pravidla rozměrů fotek
Krátká strana má být **2433 px**, delší **nejvýše 4228 px**. Referenční karty povolených
poměrů (2:3, 4:3, 1:1, 16:9 na šířku i na výšku) jsou v `examples/` – 16:9 záměrně limit
překračuje a má to na sobě napsané.

### Data / GDPR
Složky `inputs/`, `outputs/` a soubor `vysledky.csv` obsahují jména a fotografie studentů –
**necommitují se** (viz `.gitignore`). Veřejně jsou jen skripty a anonymní ukázková data.

---

## 🇬🇧 English

### What it is
A tool for the **DIF** course (A7B33DIF, FEE CTU) and its **final phase – grading the
semester projects**. From the voting results (HTML) and the submitted photographs it builds
overview **PDFs** with **one page per author** holding ten photos – meant for printing
previews of all projects **for the exhibition**.

Assignment: <https://cw.fel.cvut.cz/wiki/courses/a7b33dif/04_projektaesej>

### What it does
- Parses `inputs/Semestralni projekt.html` → rank, author names and points → `vysledky.csv`.
- For each author finds their **10 competition photos** (even in nested folders, filtering
  out junk like DVD covers or macOS `__MACOSX`).
- Lays out an **A3 PDF**: a centered title `Name Surname – points b.`, ten photos below
  (scaled to fill as much area as possible, original orientation, 300 DPI) and a styled
  caption under each.

### Repository layout
```
inputs/      input: results HTML + submitted project folders   (not committed)
outputs/     finished PDFs                                      (not committed)
examples/    example data, format reference cards, previews
extract.py            HTML  -> vysledky.csv
photos.py             finds the 10 correct photos for a login
makepdf.py            renders the PDF
make_examples.py      generates the format reference cards
make_example_projects.py  generates the example projects + their vysledky.csv
run.sh                runs the whole pipeline
```

### Requirements
- **Python 3.12+**
- **Pillow** and **ReportLab** (see `requirements.txt` / `pyproject.toml`)
- A **TTF font with diacritics** – `fonts-liberation` (fallback `fonts-dejavu-core`);
  without it Czech/Slovak accented letters in titles won't render correctly.
- *(optional)* `poppler-utils` (`pdftoppm`) only for generating previews.

### Installation
```bash
./install.sh            # creates venv/, installs deps, checks the font
```
Manually:
```bash
python3.12 -m venv venv
venv/bin/pip install -r requirements.txt
sudo apt install fonts-liberation      # font with diacritics (Debian/Ubuntu)
```

### Usage
**Download the projects from BRUTE:** grab all submissions at once in the **BRUTE**
submission system via **"Download all uploads for this assignment"** (the *D* icon next to
the assignment column):

![Download all projects from BRUTE](docs/brute_download.png)

Unpack the downloaded archive into `inputs/`, and save the voting results as
`inputs/Semestralni projekt.html`.

**Real data:** with the submitted project folders and `Semestralni projekt.html` in `inputs/`, then:
```bash
./run.sh               # HTML -> vysledky.csv -> outputs/projekty.pdf + outputs/projekty_pdf/
```
**Example** (no real data needed, from the bundled examples):
```bash
./run.sh --example     # -> examples/outputs/
```
Extra options are forwarded to `makepdf.py` (`--min`, `--page`, `--dpi`, `--quality`,
`--split`, `--example`, `--inputs`, `--csv`, `--outdir`).

### How the 10 photos are picked
`photos.py` looks for files named `<login>_<NN>_<desc>` (NN = 1–10) recursively, including
arbitrarily named nested folders, ignores junk (`cover`, `*_DVD_*`, `__MACOSX/`, macOS
resource forks) and sorts **numerically** (handles non-padded `1`…`10`). Pairing is by login.

### Photo size rules
The short side should be **2433 px**, the long side **at most 4228 px**. Reference cards for
the allowed ratios (2:3, 4:3, 1:1, 16:9, landscape and portrait) are in `examples/` – 16:9
deliberately exceeds the limit and says so on the card.

### Data / GDPR
`inputs/`, `outputs/` and `vysledky.csv` contain students' names and photos and are **not
committed** (see `.gitignore`). Only the scripts and anonymous example data are public.


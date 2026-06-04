#!/usr/bin/env python3
"""Vytvoří PDF s fotkami projektů – jedna strana na autora.

Layout strany:
  1) Nahoře titulek:  "{Jméno Příjmení} - {body} b."
  2) Pod ním všech 10 fotek (pořadí 01..10), zvětšených na co největší plochu
     (poměr stran zachován, orientace původní).
  3) Pod každou fotkou popisek = název souboru bez cesty a bez prefixu username.
     Začíná tedy číslem. Styl popisku:
        - číselný prefix ("01_")  -> světle šedá
        - název ("baby_eagle")    -> tučně, tmavě šedá
        - přípona (".tif")        -> světle šedá

Pod hranicí bodů (přepínač --min, default 55) se skutečné body skryjí
a v titulku se zobrazí jen "≤ {hranice}".

Výstup je defaultně A3 @ 300 DPI (vhodné pro tisk na A3). Každá fotka se
zmenší přesně na rozlišení odpovídající své velikosti na papíře, takže
kvalita sedí na tisk a soubor zbytečně nebobtná.

Přepínače (s hodnotou):
    --min N        hranice bodů; při N a méně se zobrazí "≤ N" (default 55)
    --page A3|A4   formát stránky (default A3)
    --dpi N        cílové rozlišení fotek (default 300)
    --quality N    JPEG kvalita 1-95 (default 92)
    --split        každý autor do vlastního PDF: <outdir>/projekty_pdf/{poradi:02d}_{username}.pdf
    --example      ukázková data: čte examples/projects/ (vč. PNG) + examples/vysledky.csv,
                   zapisuje do examples/outputs/
    --inputs DIR   vlastní vstupní adresář s projekty (přebíjí default)
    --csv FILE     vlastní vysledky.csv (přebíjí default)
    --outdir DIR   vlastní výstupní adresář (přebíjí default)

Vstupní data se čtou ze složky inputs/, hotová PDF se ukládají do outputs/.

Použití:
    ./venv/bin/python makepdf.py debug [user1 user2]   # ukázka pro 2 autory -> outputs/debug.pdf
    ./venv/bin/python makepdf.py all                    # všichni z vysledky.csv -> outputs/projekty.pdf
    ./venv/bin/python makepdf.py <user> [<user> ...]    # vybraní autoři -> outputs/projekty.pdf
    ./venv/bin/python makepdf.py --min 60 all           # hranice 60 bodů
    ./venv/bin/python makepdf.py --page A4 --dpi 200 debug
"""

import csv
import io
import re
import sys
from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import A3, A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from photos import find_photos, ROOT, CSV, OUTPUTS, INPUTS, TIFF_SUFFIXES

Image.MAX_IMAGE_PIXELS = None  # velké TIFFy nejsou "decompression bomb"

# --- vzhled ---------------------------------------------------------------
PAGE_SIZES = {"A3": A3, "A4": A4}
MARGIN = 15 * mm
GAP = 6 * mm                # mezera mezi buňkami mřížky
TITLE_SIZE = 20
CAPTION_SIZE = 9
CAPTION_PAD = 2             # mezera mezi obrázkem a popiskem
CAPTION_H = CAPTION_SIZE + 2 * CAPTION_PAD
TITLE_GAP = 8 * mm         # mezera pod titulkem

# --- kvalita pro tisk -----------------------------------------------------
TARGET_DPI = 300           # cílové rozlišení vložených fotek na papíře
JPEG_QUALITY = 92          # JPEG komprese (92 = vizuálně bezztrátové pro tisk)

GREY_LIGHT = (0.55, 0.55, 0.55)
GREY_DARK = (0.20, 0.20, 0.20)

# --- písmo ----------------------------------------------------------------
# Vestavěná Helvetica neumí česká/slovenská písmena s háčky (č ř ě ů ť ď ň),
# proto registrujeme TrueType font s plnou diakritikou (Liberation Sans ~
# vzhledově Helvetica; fallback DejaVu Sans).
FONT = "DIFSans"
FONT_BOLD = "DIFSans-Bold"

_FONT_PAIRS = [
    ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
]


def _register_fonts():
    for regular, bold in _FONT_PAIRS:
        if Path(regular).is_file() and Path(bold).is_file():
            pdfmetrics.registerFont(TTFont(FONT, regular))
            pdfmetrics.registerFont(TTFont(FONT_BOLD, bold))
            return
    raise RuntimeError(
        "Nenašel jsem TrueType font s diakritikou (Liberation Sans / DejaVu Sans)."
    )


_register_fonts()

# rozdělení popisku:  "01_baby_eagle.tif" -> ("01_", "baby_eagle", ".tif")
CAPTION_RE = re.compile(r"^(\d+_)(.*?)(\.[^.]+)$")


def author_info(csv_path: Path = CSV) -> dict[str, dict]:
    """Mapuje username -> {'poradi': ..., 'autor': ..., 'celkem': ...}."""
    info = {}
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            info[row["Login"]] = {
                "poradi": row["Poradi"],
                "autor": row["Autor"],
                "celkem": row["Celkem"],
            }
    return info


def image_size(path: Path) -> tuple[float, float]:
    """Levně přečte rozměry fotky (z hlavičky, bez dekódování pixelů)."""
    with Image.open(path) as img:
        w, h = img.size
    return float(w), float(h)


def prepare_image(path: Path, draw_w_pt: float, draw_h_pt: float,
                  dpi: int, quality: int) -> ImageReader:
    """Načte fotku a zmenší ji přesně na rozlišení odpovídající její
    vykreslené velikosti při daném DPI (jen zmenšuje, nikdy nezvětšuje)."""
    img = Image.open(path)
    img.load()
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    # cílové pixely = vykreslené palce * DPI  (1 pt = 1/72 palce)
    target_w = max(1, round(draw_w_pt / 72.0 * dpi))
    target_h = max(1, round(draw_h_pt / 72.0 * dpi))
    if img.width > target_w or img.height > target_h:
        img.thumbnail((target_w, target_h), Image.LANCZOS)
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=True)
    buf.seek(0)
    return ImageReader(buf)


def caption_text(path: Path, username: str) -> str:
    """Název souboru bez cesty a bez prefixu '<username>_'."""
    name = path.name
    prefix = f"{username}_"
    if name.lower().startswith(prefix.lower()):
        name = name[len(prefix):]
    return name


def best_columns(sizes, area_w, area_h):
    """Vybere počet sloupců (1..5) tak, aby souhrnná plocha fotek byla největší."""
    best_cols, best_area = 1, -1.0
    for cols in range(1, 6):
        rows = -(-len(sizes) // cols)  # ceil
        cell_w = (area_w - (cols - 1) * GAP) / cols
        cell_h = (area_h - (rows - 1) * GAP) / rows
        img_h = cell_h - CAPTION_H
        if cell_w <= 0 or img_h <= 0:
            continue
        total = 0.0
        for (iw, ih) in sizes:
            s = min(cell_w / iw, img_h / ih)
            total += (iw * s) * (ih * s)
        if total > best_area:
            best_area, best_cols = total, cols
    return best_cols


def draw_caption(c, cx, top_y, username, path):
    """Vykreslí centrovaný popisek se třemi styly (prefix/název/přípona)."""
    text = caption_text(path, username)
    m = CAPTION_RE.match(text)
    if m:
        parts = [
            (m.group(1), FONT, GREY_LIGHT),
            (m.group(2), FONT_BOLD, GREY_DARK),
            (m.group(3), FONT, GREY_LIGHT),
        ]
    else:
        parts = [(text, FONT, GREY_DARK)]

    widths = [c.stringWidth(t, f, CAPTION_SIZE) for (t, f, _) in parts]
    x = cx - sum(widths) / 2
    y = top_y - CAPTION_SIZE
    for (t, f, col), w in zip(parts, widths):
        c.setFont(f, CAPTION_SIZE)
        c.setFillColorRGB(*col)
        c.drawString(x, y, t)
        x += w


def draw_page(c, username, info, min_pts, page_w, page_h, dpi, quality,
              inputs_dir=INPUTS, suffixes=TIFF_SUFFIXES):
    photos = find_photos(username, inputs_dir, suffixes)
    meta = info.get(username, {"autor": username, "celkem": "?"})
    try:
        celkem = int(meta["celkem"])
    except (ValueError, TypeError):
        celkem = None
    # na hranici a níž se skutečné body skryjí a zobrazí se "≤ {hranice}"
    if celkem is not None and celkem <= min_pts:
        body = f"≤ {min_pts}"
    else:
        body = str(meta["celkem"])
    title = f"{meta['autor']} - {body} b."

    # titulek (centrovaný horizontálně, tmavě šedá jako název v popisku)
    c.setFont(FONT_BOLD, TITLE_SIZE)
    c.setFillColorRGB(*GREY_DARK)
    c.drawCentredString(page_w / 2, page_h - MARGIN - TITLE_SIZE, title)

    grid_top = page_h - MARGIN - TITLE_SIZE - TITLE_GAP
    grid_bottom = MARGIN
    area_w = page_w - 2 * MARGIN
    area_h = grid_top - grid_bottom

    # 1. fáze: levně přečíst rozměry a spočítat layout
    sizes = [image_size(p) for p in photos]

    cols = best_columns(sizes, area_w, area_h)
    rows = -(-len(sizes) // cols)
    cell_w = (area_w - (cols - 1) * GAP) / cols
    cell_h = (area_h - (rows - 1) * GAP) / rows
    img_area_h = cell_h - CAPTION_H

    # 2. fáze: vykreslit – každý obrázek se připraví přesně na cílové DPI
    for i, ((iw, ih), path) in enumerate(zip(sizes, photos)):
        r, col = divmod(i, cols)
        cell_x = MARGIN + col * (cell_w + GAP)
        cell_top = grid_top - r * (cell_h + GAP)

        # fit s zachováním poměru
        s = min(cell_w / iw, img_area_h / ih)
        dw, dh = iw * s, ih * s
        cx = cell_x + cell_w / 2
        img_x = cx - dw / 2
        img_y = cell_top - CAPTION_H - dh   # obrázek nad popiskem

        reader = prepare_image(path, dw, dh, dpi, quality)
        c.drawImage(reader, img_x, img_y, width=dw, height=dh,
                    preserveAspectRatio=True, anchor="c")

        draw_caption(c, cx, img_y - CAPTION_PAD, username, path)

    c.showPage()


def build_pdf(usernames, out_path, min_pts=55, page="A3",
              dpi=TARGET_DPI, quality=JPEG_QUALITY,
              csv_path=CSV, inputs_dir=INPUTS, suffixes=TIFF_SUFFIXES):
    info = author_info(csv_path)
    page_w, page_h = PAGE_SIZES[page]
    c = canvas.Canvas(str(out_path), pagesize=(page_w, page_h))
    for u in usernames:
        draw_page(c, u, info, min_pts, page_w, page_h, dpi, quality,
                  inputs_dir, suffixes)
    c.save()


def main(argv):
    if any(a in ("-h", "--help") for a in argv):
        print(__doc__)
        return 0

    # přepínače s hodnotou: --min N, --page A3|A4, --dpi N, --quality N,
    #                        --inputs DIR, --csv FILE, --outdir DIR
    # boolean: --split (každý autor do vlastního PDF), --example (ukázková data)
    opts = {"min": 55, "page": "A3", "dpi": TARGET_DPI, "quality": JPEG_QUALITY,
            "inputs": None, "csv": None, "outdir": None}
    split = False
    example = False
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--split":
            split = True
            i += 1
            continue
        if a == "--example":
            example = True
            i += 1
            continue
        matched = False
        for key in opts:
            if a == f"--{key}":
                opts[key] = argv[i + 1]
                i += 2
                matched = True
                break
            if a.startswith(f"--{key}="):
                opts[key] = a.split("=", 1)[1]
                i += 1
                matched = True
                break
        if matched:
            continue
        rest.append(a)
        i += 1
    argv = rest

    min_pts = int(opts["min"])
    page = str(opts["page"]).upper()
    dpi = int(opts["dpi"])
    quality = int(opts["quality"])
    if page not in PAGE_SIZES:
        print(f"Neznámý formát stránky: {page} (povoleno {', '.join(PAGE_SIZES)})",
              file=sys.stderr)
        return 1

    # --example: čte ukázková data (vč. PNG), zapisuje do examples/outputs/
    if example:
        inputs_dir = ROOT / "examples" / "projects"
        csv_path = ROOT / "examples" / "vysledky.csv"
        outdir = ROOT / "examples" / "outputs"
        suffixes = {".png", ".tif", ".tiff"}
    else:
        inputs_dir, csv_path, outdir, suffixes = INPUTS, CSV, OUTPUTS, TIFF_SUFFIXES
    # explicitní přepínače mají přednost
    if opts["inputs"]:
        inputs_dir = Path(opts["inputs"])
    if opts["csv"]:
        csv_path = Path(opts["csv"])
    if opts["outdir"]:
        outdir = Path(opts["outdir"])

    info = author_info(csv_path)

    if not argv:
        print(__doc__)
        return 1

    outdir.mkdir(parents=True, exist_ok=True)
    cmd = argv[0]
    if cmd == "debug":
        users = argv[1:] or list(info.keys())[:2]
        out = outdir / "debug.pdf"
    elif cmd == "all":
        users = list(info.keys())
        out = outdir / "projekty.pdf"
    else:
        users = argv
        out = outdir / "projekty.pdf"

    kw = dict(csv_path=csv_path, inputs_dir=inputs_dir, suffixes=suffixes)
    if split:
        out_dir = outdir / "projekty_pdf"
        out_dir.mkdir(exist_ok=True)
        for idx, user in enumerate(users, start=1):
            poradi = info.get(user, {}).get("poradi")
            order = int(poradi) if poradi else idx
            path = out_dir / f"{order:02d}_{user}.pdf"
            build_pdf([user], path, min_pts, page, dpi, quality, **kw)
        print(f"Hotovo: {out_dir}/  ({len(users)} PDF, {page} @ {dpi} DPI, "
              f"JPEG q{quality}, min={min_pts})")
        return 0

    build_pdf(users, out, min_pts, page, dpi, quality, **kw)
    print(f"Hotovo: {out}  ({len(users)} stran, {page} @ {dpi} DPI, "
          f"JPEG q{quality}, min={min_pts})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

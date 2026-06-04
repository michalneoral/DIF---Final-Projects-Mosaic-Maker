#!/usr/bin/env python3
"""Vygeneruje ukázkové jednobarevné PNG obrázky do složky examples/.

Slouží jako vizuální reference povolených rozměrů fotek:
  - kratší strana je vždy 2433 px,
  - delší strana nesmí přesáhnout 4228 px.

Pro každý poměr stran (2:3, 4:3, 1:1, 16:9) se vytvoří varianta na šířku
i na výšku, každá vlastní barvou, s rozměrem napsaným uvnitř. Čtverec 1:1
je v obou orientacích pixelově stejný, proto je jen jednou.

Poměr 16:9 záměrně limit překračuje (2433 × 16/9 ≈ 4325 > 4228) a má to
napsané na sobě.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "examples"

SHORT = 2433      # pevná kratší strana
MAX_LONG = 4228   # max povolená delší strana

_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def font_path() -> str:
    for p in _FONT_CANDIDATES:
        if Path(p).is_file():
            return p
    raise RuntimeError("Nenašel jsem tučný TrueType font (Liberation/DejaVu).")


# (název poměru, dlouhá strana, barva na šířku, barva na výšku)
# barvy jsou RGB; čtverec má jen jednu barvu (na šířku == na výšku)
RATIOS = [
    ("2:3", round(SHORT * 3 / 2), (214, 48, 49), (9, 132, 227)),   # červená / modrá
    ("4:3", round(SHORT * 4 / 3), (0, 184, 148), (253, 150, 68)),  # zelená / oranžová
    ("1:1", SHORT, (162, 94, 204), None),                          # fialová (jen jednou)
    ("16:9", round(SHORT * 16 / 9), (0, 160, 160), (190, 70, 120)),  # tyrkys / purpurová
]


def fit_font(fp: str, text: str, max_w: float, max_h: float, start: int) -> ImageFont.FreeTypeFont:
    """Najde co největší velikost fontu, aby se text vešel do max_w × max_h."""
    size = start
    while size > 8:
        font = ImageFont.truetype(fp, size)
        l, t, r, b = font.getbbox(text)
        if (r - l) <= max_w and (b - t) <= max_h:
            return font
        size -= 4
    return ImageFont.truetype(fp, 8)


def draw_image(w: int, h: int, color, ratio: str, orient: str, fp: str) -> Image.Image:
    img = Image.new("RGB", (w, h), color)
    d = ImageDraw.Draw(img)

    exceeds = max(w, h) > MAX_LONG
    lines = [
        (f"{w} × {h} px", 0.16),          # hlavní – rozměr
        (f"poměr {ratio} · {orient}", 0.060),
    ]
    if exceeds:
        lines.append((f"PŘEKRAČUJE LIMIT (delší strana {max(w, h)} > {MAX_LONG} px)", 0.040))

    max_w = w * 0.88
    rendered = []
    total_h = 0
    for text, frac in lines:
        font = fit_font(fp, text, max_w, h * 0.5, int(min(w, h) * frac))
        l, t, r, b = font.getbbox(text)
        rendered.append((text, font, r - l, b - t, t))
        total_h += (b - t)
    gap = int(min(w, h) * 0.03)
    total_h += gap * (len(rendered) - 1)

    stroke = max(2, int(min(w, h) * 0.004))
    y = (h - total_h) / 2
    for text, font, tw, th, toff in rendered:
        x = (w - tw) / 2
        d.text((x, y - toff), text, font=font, fill=(255, 255, 255),
               stroke_width=stroke, stroke_fill=(0, 0, 0))
        y += th + gap
    return img


def main() -> int:
    fp = font_path()
    OUT_DIR.mkdir(exist_ok=True)
    made = []
    for ratio, long_side, color_land, color_port in RATIOS:
        ratio_safe = ratio.replace(":", "-")
        if color_port is None:  # čtverec – jen jednou
            variants = [("ctverec", SHORT, SHORT, color_land)]
        else:
            variants = [
                ("na_sirku", long_side, SHORT, color_land),
                ("na_vysku", SHORT, long_side, color_port),
            ]
        for orient_key, w, h, color in variants:
            orient_label = {"na_sirku": "na šířku", "na_vysku": "na výšku",
                            "ctverec": "čtverec"}[orient_key]
            img = draw_image(w, h, color, ratio, orient_label, fp)
            name = f"{ratio_safe}_{orient_key}_{w}x{h}.png"
            img.save(OUT_DIR / name)
            flag = "  ⚠ přes limit" if max(w, h) > MAX_LONG else ""
            made.append(f"{name}{flag}")

    print(f"Vytvořeno {len(made)} obrázků v {OUT_DIR}/:")
    for m in made:
        print(f"  {m}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

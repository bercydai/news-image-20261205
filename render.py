"""Deterministic renderer for 'The World Dispatch' (make.fun news-image-20261205).

Renders at 2048x2048 (2x) on warm off-white paper #FAF8F2 and downscales with
Image.Resampling.LANCZOS to 1024x1024 PNG (< 1 MiB, byte-identical across runs).
Includes strict built-in assertions for layout, typography, counts, map pins,
and output constraints.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont
import numpy as np

from world_map_data import LANDMASSES, STORY_PINS

ROOT = Path(__file__).resolve().parent
ASSETS_DIR = ROOT / "assets"
OUTPUT_PATH = ROOT / "entry.png"

CANVAS_2X = 2048
CANVAS_1X = 1024
MAX_BYTES = 1048576

BG_PAPER = "#FAF8F2"
NAVY = "#152542"
RED_ACCENT = "#B81D24"
INK = "#141B29"
MUTED_INK = "#4A5568"
RULE_COLOR = "#D6CFC0"
CARD_BG = "#FFFFFF"
CARD_BORDER = "#DFD8C8"
OCEAN_BG = "#E4ECF2"
LAND_TAN = "#D8C39E"
LAND_OUTLINE = "#AE966E"
DATE_BOX_BG = "#FDF0F0"

STATUS_COLORS: Dict[str, str] = {
    "CONFIRMED": "#162B4D",
    "OFFICIAL": "#1B6B46",
    "REPORTED": "#C87412",
    "CLAIM": "#B81D24",
}

CONTINENT_TALLY = [
    ("ASIA", 11),
    ("EUROPE", 9),
    ("AFRICA", 4),
    ("N. AMERICA", 3),
    ("S. AMERICA", 3),
    ("OCEANIA", 2),
    ("GLOBAL", 1),
]

NUMBERS_STRIP = [
    ("8", "1", "REKO DIQ HOSTAGES"),
    ("600,000", "3", "RUSSIAN DEAD · MI6"),
    ("500", "2", "GAZA FORCE WAVE 1"),
    ("26", "6", "FUJIAN TUNNEL DEAD"),
    ("12,254", "10", "CONGO EBOLA CASES"),
    ("$40,833", "22", "BITCOIN LOWEST '24"),
]

HEROES = [
    {
        "num": 1,
        "region_topic": "SOUTH ASIA · CONFLICT",
        "status": "CONFIRMED",
        "headline": "GUNMEN STORM REKO DIQ MINE — 8 HOSTAGES KILLED, 1,251 EVACUATED",
        "sub": "Barrick suspends Reko Diq ops; 5 Pakistanis, 2 S. Africans, 1 Australian dead.",
        "caption": "~30 hostages; 7 attackers & 1 soldier killed, 14 wounded · Al Jazeera",
        "why": "WHY: A flagship foreign mine shut by a hostage raid exposes Pakistan's fragile frontier.",
        "image": "story_01.png",
        "crop_y": 0.50,
    },
    {
        "num": 2,
        "region_topic": "MIDDLE EAST · DIPLOMACY",
        "status": "OFFICIAL",
        "headline": "INTERNATIONAL FORCE COULD ENTER GAZA WITHIN 30–60 DAYS",
        "sub": "Board of Peace head sets 30–60 day Gaza entry; vetted Palestinian police next.",
        "caption": "Mladenov in Doha: ~500 troops wave 1; Egypt training · AP",
        "why": "WHY: The first dated plan for foreign troops in Gaza turns a truce into a timetable.",
        "image": "story_02.png",
        "crop_y": 0.50,
    },
    {
        "num": 3,
        "region_topic": "EUROPE · SECURITY",
        "status": "OFFICIAL",
        "headline": "MI6 CHIEF: RUSSIA HAS LOST 600,000 DEAD IN UKRAINE",
        "sub": "Up to 50,000 lost/month; warns of Russian sabotage, cyberattacks across Europe.",
        "caption": "Metreweli at Doha Forum: 1.6M casualties, 0.3% gain · BBC / Reuters",
        "why": "WHY: Britain's spy chief pricing Russia's war at 600,000 dead reframes Europe's security.",
        "image": "story_03.png",
        "crop_y": 0.45,
    },
]

CARDS = [
    {
        "num": 4,
        "region_topic": "MIDDLE EAST · CONFLICT",
        "status": "REPORTED",
        "headline": "US PROBES FRIENDLY FIRE IN F-16 LOSS OVER HORMUZ",
        "sub": "Pilot rescued by drone boat · CENTCOM / AP / CNN",
        "image": "story_04.png",
        "crop_y": 0.55,
    },
    {
        "num": 5,
        "region_topic": "EUROPE · CONFLICT",
        "status": "REPORTED",
        "headline": "RUSSIAN STRIKES KILL AT LEAST 12 ACROSS UKRAINE",
        "sub": "Kyiv hit 4th straight day; grid hit · Wires",
        "image": "story_05.png",
        "crop_y": 0.80,
    },
    {
        "num": 6,
        "region_topic": "ASIA · DISASTER",
        "status": "CONFIRMED",
        "headline": "TUNNEL FIRE KILLS 26 IN FUJIAN",
        "sub": "Truck tyre blaze in Jikeng tunnel · State Media",
        "image": "story_06.png",
        "crop_y": 0.50,
    },
    {
        "num": 7,
        "region_topic": "AFRICA · CONFLICT",
        "status": "REPORTED",
        "headline": "VILLAGE ATTACKS KILL AT LEAST 30 IN PLATEAU",
        "sub": "Nigeria: ≥30 dead, homes burned · Reuters",
        "image": "story_07.png",
        "crop_y": 0.55,
    },
    {
        "num": 8,
        "region_topic": "MIDDLE EAST · SHIPPING",
        "status": "CONFIRMED",
        "headline": "TANKER HIT BY PROJECTILE 18 MILES OFF FUJAIRAH",
        "sub": "Fire extinguished 18 nm east · UKMTO / Reuters",
        "image": "story_08.png",
        "crop_y": 0.45,
    },
    {
        "num": 9,
        "region_topic": "S. AMERICA · POLITICS",
        "status": "CONFIRMED",
        "headline": "STONES AND BOTTLES THROWN AT MACHADO'S CONVOY",
        "sub": "~400 km trip; ~400 pro-govt; 0 hurt · Reuters",
        "image": "story_09.png",
        "crop_y": 0.50,
    },
    {
        "num": 10,
        "region_topic": "AFRICA · HEALTH",
        "status": "CONFIRMED",
        "headline": "FIRST VACCINE TRIAL OPENS AGAINST CONGO'S DEADLIEST EBOLA",
        "sub": "12,254 cases, 6,025 dead; 200 vol. · AFP",
        "image": "story_10.png",
        "crop_y": 0.32,
    },
    {
        "num": 11,
        "region_topic": "ASIA · SPORT",
        "status": "CONFIRMED",
        "headline": "HADJAR STUNS F1 WITH MAIDEN POLE IN ABU DHABI",
        "sub": "1:23.956, by 0.117s, 43rd try · Reuters / AP",
        "image": "story_11.png",
        "crop_y": 0.50,
    },
    {
        "num": 12,
        "region_topic": "EUROPE · SPORT",
        "status": "CONFIRMED",
        "headline": "CHELSEA ROUT LIVERPOOL 3–0; VILLA DRAW 3–3",
        "sub": "Villa from 0–3; Arsenal 30 pts · BBC Sport",
        "image": "story_12.png",
        "crop_y": 0.15,
    },
    {
        "num": 13,
        "region_topic": "N. AMERICA · SCIENCE",
        "status": "CONFIRMED",
        "headline": "'DRAGON' TYRANNOSAUR NAMED FOR TOLKIEN'S SMAUG",
        "sub": "Tromerosaurus solumons, 77M yrs · Live Science",
        "image": "story_13.png",
        "crop_y": 0.25,
    },
]

BRIEFS = [
    (14, "REPORTED", "AFRICA·POLITICS", "Gambia votes: Barrow 50.3% (35,252), Darboe 30.6%, 10 of 53 · IEC"),
    (15, "OFFICIAL", "EUROPE·DIPLOMACY", "France to halve tourist visas for Russians 2025–27 · France 24"),
    (16, "CONFIRMED", "EUROPE·SPORT", "Barcelona thrash Celta 4–1 to go nine points clear · Match Reports"),
    (17, "CONFIRMED", "OCEANIA·SPORT", "Sydney Sixers win WBBL final by 1 wicket chasing 124 · Match Reports"),
    (18, "CONFIRMED", "N.AMERICA·SPORT", "Wembanyama drops 40 as Spurs beat Dallas 129–122 · Match Reports"),
    (19, "CONFIRMED", "ASIA·GEOPOLITICS", "China water-cannons Philippine Coast Guard ship · Wires"),
    (20, "REPORTED", "MIDEAST·POLITICS", "Hezbollah launches campaign against Lebanon disarmament · Reuters"),
    (21, "CLAIM", "MIDEAST·CONFLICT", "Houthis claim missile hit on Saudi Farasan Red Sea port · Wires"),
    (22, "CONFIRMED", "GLOBAL·MARKETS", "Bitcoin crashes to $40,833 ($43,289 late; $126,200 peak) · Cryptonews"),
    (23, "OFFICIAL", "ASIA·SPACE", "US Adm. Paparo: China satellite test lifts veil on space war · Reuters"),
    (24, "OFFICIAL", "ASIA·ENERGY", "Indian Oil approves $1.79B (₹166.49B) green ammonia plants · Reuters"),
    (25, "CONFIRMED", "EUROPE·BUSINESS", "Mercedes €7B ($7.65B) deal protects German plants · Reuters"),
    (26, "CONFIRMED", "AFRICA·SPORT", "Ghana 7–0 PNG & South Africa 3–0 close on World Cup · Reuters"),
    (27, "CONFIRMED", "OCEANIA·SPORT", "Black Ferns Sevens stun Australia 32–12 in Cape Town · RugbyPass"),
    (28, "OFFICIAL", "S.AMERICA·ENERGY", "Colombia's XM warns of dry-season power shortfall (105 GWh/d) · Kilambi"),
    (29, "OFFICIAL", "EUROPE·SECURITY", "France & Baltic states pledge joint hybrid-threat action · Declaration"),
    (30, "OFFICIAL", "N.AMERICA·TECH", "AI labs confirm cryptography flaws; migration H1 2027 · OpenAI/Anthropic"),
    (31, "OFFICIAL", "EUROPE·SCIENCE", "Gaia maps 2.8B stars, 1.5T obs; 23 black holes (37 suns, ~650 ly) · ESA"),
    (32, "REPORTED", "S.AMERICA·CLIMATE", "Wildfire smoke blankets Bogotá near Mosquera–Bosa · Rio Times"),
    (33, "CONFIRMED", "EUROPE·SPORT", "England beat Ukraine 3–0 (7–0 agg); Iceland 3–1 Portugal · Reuters"),
]

DATE_CHECK_LINE_1 = (
    "DATE CHECK — EXCLUDED AS NOT 5 DEC: Ecuador floods (6 Dec) · Lima quake (1 Dec) · "
    "Buffett dies at 96 (1 Dec) · US payrolls −6,000 (4 Dec) · Bitcoin's sub-$50,000 break (4 Dec) ·"
)
DATE_CHECK_LINE_2 = (
    "India rate hike (4 Dec) · Papua death toll (4 Dec) · Nepal glacier toll update (3 Dec) · Bougainville vote (2 Dec) · "
    "Gaza tent-camp drowning (2 Dec). S. America IS covered (9, 28, 32) — nothing forced or omitted."
)


def load_font(candidates: Sequence[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        p = Path(path)
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    raise FileNotFoundError(f"None of fonts found: {candidates}")


FONTS_DIR = Path(r"C:\Windows\Fonts")
FONT_SERIF_BOLD = [str(FONTS_DIR / "cambriab.ttf"), str(FONTS_DIR / "timesbd.ttf")]
FONT_SERIF_REG = [str(FONTS_DIR / "georgia.ttf"), str(FONTS_DIR / "times.ttf")]
FONT_SANS_BOLD = [str(FONTS_DIR / "segoeuib.ttf"), str(FONTS_DIR / "arialbd.ttf")]
FONT_SANS_REG = [str(FONTS_DIR / "segoeui.ttf"), str(FONTS_DIR / "arial.ttf")]
FONT_SANS_COND_BOLD = [str(FONTS_DIR / "ARIALNB.TTF"), str(FONTS_DIR / "segoeuib.ttf")]
FONT_SANS_COND_REG = [str(FONTS_DIR / "ARIALN.TTF"), str(FONTS_DIR / "segoeui.ttf")]
FONT_UNICODE_REG = [str(FONTS_DIR / "DejaVuSans.ttf"), str(FONTS_DIR / "segoeui.ttf")]
FONT_UNICODE_BOLD = [str(FONTS_DIR / "segoeuib.ttf"), str(FONTS_DIR / "DejaVuSans.ttf")]


def text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> Tuple[int, int]:
    l, t, r, b = draw.textbbox((0, 0), text, font=font)
    return r - l, b - t


def draw_centered_circle_badge(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    radius: int,
    label: str,
    font: ImageFont.FreeTypeFont,
    fill: str = RED_ACCENT,
    outline: str = "#FFFFFF",
    outline_w: int = 3,
) -> None:
    draw.ellipse(
        (cx - radius, cy - radius, cx + radius, cy + radius),
        fill=fill,
        outline=outline,
        width=outline_w,
    )
    l, t, r, b = draw.textbbox((0, 0), label, font=font)
    tw, th = r - l, b - t
    tx = cx - tw / 2 - l
    ty = cy - th / 2 - t
    draw.text((tx, ty), label, font=font, fill="#FFFFFF")


def draw_status_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    status: str,
    font: ImageFont.FreeTypeFont,
    pad_x: int = 10,
    pad_y: int = 4,
) -> Tuple[int, int]:
    tw, th = text_size(draw, status, font)
    w = tw + pad_x * 2
    h = th + pad_y * 2 + 2
    color = STATUS_COLORS[status]
    draw.rounded_rectangle((x, y, x + w, y + h), radius=5, fill=color)
    l, t, r, b = draw.textbbox((0, 0), status, font=font)
    tx = x + (w - (r - l)) / 2 - l
    ty = y + (h - (b - t)) / 2 - t
    draw.text((tx, ty), status, font=font, fill="#FFFFFF")
    return w, h


def wrap_lines(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int
) -> List[str]:
    words = text.split(" ")
    lines: List[str] = []
    cur = ""
    for w in words:
        cand = w if not cur else f"{cur} {w}"
        cw, _ = text_size(draw, cand, font)
        if cw <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def deseam_story_04(rgb: Image.Image) -> Image.Image:
    """Remove vertical triptych luminance seams at x=428 and x=947 in story_04.png."""
    arr = np.asarray(rgb, dtype=np.float32)
    h, w, _ = arr.shape
    if w != 1376:
        return rgb

    def smooth1d(vec: np.ndarray, k: int = 31) -> np.ndarray:
        pad = k // 2
        padded = np.pad(vec, ((pad, pad), (0, 0)), mode="edge")
        kernel = np.ones(k, dtype=np.float32) / k
        out = np.empty_like(vec)
        for c in range(3):
            out[:, c] = np.convolve(padded[:, c], kernel, mode="valid")
        return out

    # Left wing (x < 428) matched to center panel (432..448 vs 410..426)
    l_in = smooth1d(arr[:, 432:448, :].mean(axis=1))
    l_out = smooth1d(arr[:, 410:426, :].mean(axis=1))
    l_gain = np.clip(l_in / np.maximum(l_out, 8.0), 0.75, 1.55)
    arr[:, :428, :] = arr[:, :428, :] * l_gain[:, None, :]

    # Right wing (x >= 947) matched to center panel (928..944 vs 950..966)
    r_in = smooth1d(arr[:, 928:944, :].mean(axis=1))
    r_out = smooth1d(arr[:, 950:966, :].mean(axis=1))
    r_gain = np.clip(r_in / np.maximum(r_out, 8.0), 0.75, 1.55)
    arr[:, 947:, :] = arr[:, 947:, :] * r_gain[:, None, :]

    # Feather 6px across both boundaries (425..431 and 944..950)
    for seam_x in (428, 947):
        left_ref = arr[:, seam_x - 4, :]
        right_ref = arr[:, seam_x + 3, :]
        for dx in range(-3, 4):
            alpha = (dx + 3) / 6.0
            arr[:, seam_x + dx, :] = (1.0 - alpha) * left_ref + alpha * right_ref

    return Image.fromarray(np.clip(np.rint(arr), 0, 255).astype(np.uint8))


def load_cover_art(
    filename: str,
    target_w: int,
    target_h: int,
    crop_y: float = 0.5,
    quantize_colors: int | None = None,
) -> Image.Image:
    path = ASSETS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing illustration asset: {path}")
    with Image.open(path) as im:
        rgb = im.convert("RGB")
    if filename == "story_04.png":
        rgb = deseam_story_04(rgb)
    sw, sh = rgb.size
    target_ratio = target_w / target_h
    src_ratio = sw / sh
    if src_ratio > target_ratio:
        new_w = int(round(sh * target_ratio))
        left = (sw - new_w) // 2
        crop = rgb.crop((left, 0, left + new_w, sh))
    else:
        new_h = int(round(sw / target_ratio))
        top = int(round((sh - new_h) * crop_y))
        top = max(0, min(sh - new_h, top))
        crop = rgb.crop((0, top, sw, top + new_h))
    resized = crop.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if quantize_colors is not None:
        resized = resized.quantize(
            colors=quantize_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
        ).convert("RGB")
    return resized


def run_data_assertions() -> None:
    nums = [h["num"] for h in HEROES] + [c["num"] for c in CARDS] + [b[0] for b in BRIEFS]
    assert nums == list(range(1, 34)), f"Story numbers must be 1..33, got {nums}"
    assert len(HEROES) + len(CARDS) == 13, "Must have 13 illustrated stories"
    assert len(BRIEFS) == 20, "Must have 20 briefs"
    assert sum(c for _, c in CONTINENT_TALLY) == 33, "Continent tally must sum to 33"
    pin_nums = [p[0] for p in STORY_PINS]
    assert pin_nums == list(range(1, 14)), f"Map pins must cover 1..13, got {pin_nums}"
    expected_strip = [("8", "1"), ("600,000", "3"), ("500", "2"), ("26", "6"), ("12,254", "10"), ("$40,833", "22")]
    got_strip = [(v, s) for v, s, _ in NUMBERS_STRIP]
    assert got_strip == expected_strip, f"Numbers strip mismatch: {got_strip}"
    for b in BRIEFS:
        assert "·" in b[3], f"Brief {b[0]} missing source suffix: {b[3]}"


def render_canvas(
    quantize_art_colors: int | None = None,
    out_art_boxes_1x: List[Tuple[int, int, int, int]] | None = None,
) -> Image.Image:
    run_data_assertions()
    art_boxes_2x: List[Tuple[int, int, int, int]] = []

    img = Image.new("RGB", (CANVAS_2X, CANVAS_2X), BG_PAPER)
    draw = ImageDraw.Draw(img)

    # Fonts (2x sizes; >= 19 at 2x means >= 9.5px at final 1024x1024)
    f_kicker_mast = load_font(FONT_SANS_BOLD, 20)
    f_date_hero = load_font(FONT_SERIF_BOLD, 64)
    f_tally_top = load_font(FONT_SANS_BOLD, 27)
    f_tally_sub = load_font(FONT_SANS_REG, 19)

    f_num_big = load_font(FONT_SERIF_BOLD, 42)
    f_num_sup = load_font(FONT_SANS_BOLD, 21)
    f_num_lbl = load_font(FONT_SANS_BOLD, 19)

    f_badge_hero = load_font(FONT_SANS_BOLD, 23)
    f_badge_card = load_font(FONT_SANS_BOLD, 20)
    f_badge_pin = load_font(FONT_SANS_BOLD, 17)
    f_pill = load_font(FONT_SANS_BOLD, 16)
    f_pill_brief = load_font(FONT_SANS_COND_BOLD, 15)

    f_hero_kicker = load_font(FONT_SANS_BOLD, 19)
    f_hero_head = load_font(FONT_SERIF_BOLD, 26)
    f_hero_sub = load_font(FONT_SANS_COND_REG, 19)
    f_hero_cap = load_font(FONT_SANS_COND_BOLD, 20)
    f_hero_why = load_font(FONT_SANS_REG, 19)

    f_card_kicker = load_font(FONT_SANS_COND_BOLD, 19)
    f_card_head = load_font(FONT_SERIF_BOLD, 21)
    f_card_sub = load_font(FONT_SANS_COND_REG, 19)

    f_sec_head = load_font(FONT_SANS_BOLD, 22)
    f_brief_num = load_font(FONT_SANS_BOLD, 18)
    f_brief_tag = load_font(FONT_SANS_COND_BOLD, 19)
    f_brief_txt = load_font(FONT_UNICODE_REG, 19)

    f_date_check = load_font(FONT_SANS_COND_BOLD, 19)
    f_footer = load_font(FONT_SANS_REG, 19)

    # 1. Masthead (y = 0..146)
    draw.rectangle((0, 0, CANVAS_2X, 140), fill=NAVY)
    draw.rectangle((0, 140, CANVAS_2X, 146), fill=RED_ACCENT)
    draw.text((34, 17), "THE WORLD DISPATCH  ·  THE DAY'S WORLD NEWS IN ONE PICTURE", font=f_kicker_mast, fill="#E6D5A8")
    draw.text((34, 51), "SATURDAY, 5 DECEMBER 2026", font=f_date_hero, fill="#FFFFFF")

    right_top = "33 STORIES  ·  13 ILLUSTRATED"
    rtw, _ = text_size(draw, right_top, f_tally_top)
    draw.text((CANVAS_2X - 34 - rtw, 21), right_top, font=f_tally_top, fill="#FFFFFF")

    t1 = "ASIA 11 · EUROPE 9 · AFRICA 4 · N. AMERICA 3"
    t2 = "S. AMERICA 3 · OCEANIA 2 · GLOBAL 1"
    t1w, _ = text_size(draw, t1, f_tally_sub)
    t2w, _ = text_size(draw, t2, f_tally_sub)
    draw.text((CANVAS_2X - 34 - t1w, 64), t1, font=f_tally_sub, fill="#D6DFEC")
    draw.text((CANVAS_2X - 34 - t2w, 94), t2, font=f_tally_sub, fill="#D6DFEC")

    # 2. Numbers strip (y = 154..234)
    strip_x0, strip_y0, strip_w, strip_h = 34, 154, CANVAS_2X - 68, 80
    draw.rectangle((strip_x0, strip_y0, strip_x0 + strip_w, strip_y0 + strip_h), fill=CARD_BG, outline=CARD_BORDER, width=2)
    cell_w = strip_w / len(NUMBERS_STRIP)
    for idx, (val, sup, lbl) in enumerate(NUMBERS_STRIP):
        cx0 = int(round(strip_x0 + idx * cell_w))
        cx1 = int(round(strip_x0 + (idx + 1) * cell_w))
        if idx > 0:
            draw.line((cx0, strip_y0 + 10, cx0, strip_y0 + strip_h - 10), fill=RULE_COLOR, width=2)
        vl, vt, vr, vb = draw.textbbox((0, 0), val, font=f_num_big, anchor="ls")
        vw = vr - vl
        sw, _ = text_size(draw, sup, f_num_sup)
        total_w = vw + sw + 4
        assert total_w <= (cx1 - cx0) - 16, f"Numbers cell {val} overflows width"
        vx = cx0 + (cx1 - cx0 - total_w) / 2 - vl
        val_baseline = strip_y0 + 44
        draw.text((vx, val_baseline), val, font=f_num_big, fill=NAVY, anchor="ls")
        draw.text((vx + vl + vw + 4, val_baseline + vt - 3), sup, font=f_num_sup, fill=RED_ACCENT)
        lw, _ = text_size(draw, lbl, f_num_lbl)
        assert lw <= (cx1 - cx0) - 10, f"Numbers label {lbl} overflows width"
        draw.text((cx0 + (cx1 - cx0 - lw) / 2, strip_y0 + 53), lbl, font=f_num_lbl, fill=MUTED_INK)

    # 3. Three Hero Cards (y = 246..726)
    hero_y0, hero_h = 246, 480
    hero_gap = 18
    hero_w = (CANVAS_2X - 68 - hero_gap * 2) // 3  # 648
    art_h = 282
    for i, h in enumerate(HEROES):
        hx = 34 + i * (hero_w + hero_gap)
        draw.rectangle((hx, hero_y0, hx + hero_w, hero_y0 + hero_h), fill=CARD_BG, outline=CARD_BORDER, width=2)
        art = load_cover_art(h["image"], hero_w - 4, art_h, crop_y=h["crop_y"], quantize_colors=quantize_art_colors)
        img.paste(art, (hx + 2, hero_y0 + 2))
        art_boxes_2x.append((hx + 2, hero_y0 + 2, hx + hero_w - 2, hero_y0 + 2 + art_h - 34))

        # High-contrast caption band ON bottom of hero art
        cap_h = 34
        cap_y0 = hero_y0 + 2 + art_h - cap_h
        draw.rectangle((hx + 2, cap_y0, hx + hero_w - 2, hero_y0 + 2 + art_h), fill="#101828")
        cap_w, _ = text_size(draw, h["caption"], f_hero_cap)
        assert cap_w <= hero_w - 20, f"Hero {h['num']} caption overflows: {h['caption']}"
        draw.text((hx + 10, cap_y0 + 5), h["caption"], font=f_hero_cap, fill="#FFFFFF")

        # Red number circle centered at top-left of art
        draw_centered_circle_badge(draw, hx + 26, hero_y0 + 26, 20, str(h["num"]), f_badge_hero)

        # Kicker + status pill below art
        ky = hero_y0 + art_h + 10
        draw.text((hx + 14, ky + 3), h["region_topic"], font=f_hero_kicker, fill=RED_ACCENT)
        pw, _ = text_size(draw, h["status"], f_pill)
        draw_status_pill(draw, hx + hero_w - 14 - pw - 20, ky, h["status"], f_pill)

        # Headline
        hy = ky + 32
        h_lines = wrap_lines(draw, h["headline"], f_hero_head, hero_w - 28)
        assert len(h_lines) <= 2, f"Hero {h['num']} headline should fit in 2 lines: {h_lines}"
        for li, line in enumerate(h_lines):
            draw.text((hx + 14, hy + li * 30), line, font=f_hero_head, fill=INK)

        # 1-line key-facts sub-deck
        sub_y = hy + 64
        hsub_w, _ = text_size(draw, h["sub"], f_hero_sub)
        assert hsub_w <= hero_w - 28, f"Hero {h['num']} sub overflows: {h['sub']} ({hsub_w})"
        draw.text((hx + 14, sub_y), h["sub"], font=f_hero_sub, fill=MUTED_INK)

        # Single-line WHY at bottom of hero card
        why_y = hero_y0 + hero_h - 32
        draw.line((hx + 14, why_y - 8, hx + hero_w - 14, why_y - 8), fill=RULE_COLOR, width=2)
        ww, _ = text_size(draw, h["why"], f_hero_why)
        if ww > hero_w - 28:
            f_why_alt = load_font(FONT_SANS_COND_REG, 19)
            ww_alt, _ = text_size(draw, h["why"], f_why_alt)
            assert ww_alt <= hero_w - 28, f"Hero {h['num']} WHY overflows even in condensed 19px: {ww_alt}"
            draw.text((hx + 14, why_y), h["why"], font=f_why_alt, fill=INK)
        else:
            draw.text((hx + 14, why_y), h["why"], font=f_hero_why, fill=INK)

    # 4. Ten Illustrated Cards (2 rows x 5 cols, y = 738..1310)
    grid_y0 = 738
    card_gap_x, card_gap_y = 16, 14
    card_w = (CANVAS_2X - 68 - card_gap_x * 4) // 5  # 383
    card_h = 279
    card_art_h = 144
    for idx, c in enumerate(CARDS):
        row = idx // 5
        col = idx % 5
        cx = 34 + col * (card_w + card_gap_x)
        cy = grid_y0 + row * (card_h + card_gap_y)
        draw.rectangle((cx, cy, cx + card_w, cy + card_h), fill=CARD_BG, outline=CARD_BORDER, width=2)
        art = load_cover_art(c["image"], card_w - 4, card_art_h, crop_y=c["crop_y"], quantize_colors=quantize_art_colors)
        img.paste(art, (cx + 2, cy + 2))
        art_boxes_2x.append((cx + 2, cy + 2, cx + card_w - 2, cy + 2 + card_art_h))
        draw_centered_circle_badge(draw, cx + 22, cy + 22, 17, str(c["num"]), f_badge_card)

        # Kicker + status pill below art (never on art)
        ky = cy + card_art_h + 8
        draw.text((cx + 10, ky + 3), c["region_topic"], font=f_card_kicker, fill=RED_ACCENT)
        pw, _ = text_size(draw, c["status"], f_pill)
        draw_status_pill(draw, cx + card_w - 10 - pw - 20, ky, c["status"], f_pill)

        # Headline
        hy = ky + 31
        c_lines = wrap_lines(draw, c["headline"], f_card_head, card_w - 20)
        assert len(c_lines) <= 3, f"Card {c['num']} headline overflows 3 lines: {c_lines}"
        for li, line in enumerate(c_lines):
            draw.text((cx + 10, hy + li * 23), line, font=f_card_head, fill=INK)

        # Sub-line (facts + source)
        sy = cy + card_h - 27
        sw, _ = text_size(draw, c["sub"], f_card_sub)
        assert sw <= card_w - 20, f"Card {c['num']} sub overflows: {c['sub']} ({sw} > {card_w - 20})"
        draw.text((cx + 10, sy), c["sub"], font=f_card_sub, fill=MUTED_INK)

    # 5. Bottom Split (y = 1322..1898)
    bot_y0, bot_h = 1322, 576
    map_x0, map_w = 34, 790
    brief_x0, brief_w = map_x0 + map_w + 18, CANVAS_2X - 34 - (map_x0 + map_w + 18)

    # 5a. Map block (left) — rendered on isolated map_img so polygons never clip outside border
    draw.rectangle((map_x0, bot_y0, map_x0 + map_w, bot_y0 + bot_h), fill=CARD_BG, outline=CARD_BORDER, width=2)
    draw.text((map_x0 + 16, bot_y0 + 12), "WHERE IT HAPPENED  ·  13 ILLUSTRATED STORIES", font=f_sec_head, fill=NAVY)

    m_in_x0, m_in_y0 = map_x0 + 14, bot_y0 + 46
    m_in_w, m_in_h = map_w - 28, bot_h - 94
    map_img = Image.new("RGB", (m_in_w, m_in_h), OCEAN_BG)
    map_draw = ImageDraw.Draw(map_img)

    lon_min, lon_max = -172.0, 182.0
    lat_min, lat_max = -58.0, 84.0

    def project(lon: float, lat: float) -> Tuple[float, float]:
        px = ((lon - lon_min) / (lon_max - lon_min)) * m_in_w
        py = ((lat_max - lat) / (lat_max - lat_min)) * m_in_h
        return px, py

    for poly in LANDMASSES:
        pts = [project(lon, lat) for lon, lat in poly]
        for vx, vy in pts:
            assert 0 <= vx <= m_in_w and 0 <= vy <= m_in_h, f"Map vertex ({vx:.1f}, {vy:.1f}) outside map box"
        map_draw.polygon(pts, fill=LAND_TAN, outline=LAND_OUTLINE)

    # Subtle graticule equator
    _, eq_y = project(0.0, 0.0)
    map_draw.line((0, eq_y, m_in_w, eq_y), fill="#C9D6E2", width=1)

    pin_radius = 14
    pin_centers: List[Tuple[int, float, float]] = []
    for num, _lbl, lon, lat, dx, dy in STORY_PINS:
        gx, gy = project(lon, lat)
        px, py = gx + dx, gy + dy
        assert pin_radius <= px <= m_in_w - pin_radius and pin_radius <= py <= m_in_h - pin_radius, (
            f"Map pin {num} out of bounds: ({px:.1f}, {py:.1f})"
        )
        if dx != 0 or dy != 0:
            map_draw.line((gx, gy, px, py), fill=NAVY, width=2)
            map_draw.ellipse((gx - 3, gy - 3, gx + 3, gy + 3), fill=NAVY)
        draw_centered_circle_badge(map_draw, int(round(px)), int(round(py)), pin_radius, str(num), f_badge_pin, outline_w=2)
        pin_centers.append((num, px, py))

    # Assert zero pin overlaps
    for a_idx in range(len(pin_centers)):
        for b_idx in range(a_idx + 1, len(pin_centers)):
            n1, x1, y1 = pin_centers[a_idx]
            n2, x2, y2 = pin_centers[b_idx]
            dist = ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5
            assert dist >= pin_radius * 2 + 2, f"Map pins {n1} and {n2} overlap (dist={dist:.1f})"

    img.paste(map_img, (m_in_x0, m_in_y0))
    draw.rectangle((m_in_x0, m_in_y0, m_in_x0 + m_in_w, m_in_y0 + m_in_h), outline=RULE_COLOR, width=2)

    map_key = "1 Reko Diq · 2 Gaza · 3 London(MI6) · 4 Hormuz · 5 Kyiv · 6 Fujian · 7 Plateau · 8 Fujairah · 9 Venezuela · 10 Bunia · 11 Abu Dhabi · 12 Chelsea · 13 Alberta"
    f_map_key = load_font(FONT_SANS_COND_REG, 18)
    mk_lines = wrap_lines(draw, map_key, f_map_key, map_w - 28)
    for li, line in enumerate(mk_lines[:2]):
        draw.text((map_x0 + 14, bot_y0 + bot_h - 42 + li * 19), line, font=f_map_key, fill=MUTED_INK)

    # 5b. Briefs block (right) — unified baseline alignment + full status pills
    draw.rectangle((brief_x0, bot_y0, brief_x0 + brief_w, bot_y0 + bot_h), fill=CARD_BG, outline=CARD_BORDER, width=2)
    draw.text((brief_x0 + 16, bot_y0 + 12), "ALSO ON SATURDAY, 5 DECEMBER", font=f_sec_head, fill=NAVY)

    brief_top = bot_y0 + 46
    row_h = (bot_h - 54) / len(BRIEFS)
    f_cond_uni = load_font(FONT_SANS_COND_REG, 19)
    for idx, (num, status, tag, text) in enumerate(BRIEFS):
        ry = int(round(brief_top + idx * row_h))
        if idx > 0:
            draw.line((brief_x0 + 14, ry - 2, brief_x0 + brief_w - 14, ry - 2), fill="#ECE6D8", width=1)

        # Number chip
        chip_x = brief_x0 + 14
        chip_w = 28
        draw.rounded_rectangle((chip_x, ry + 1, chip_x + chip_w, ry + 22), radius=4, fill=NAVY)
        l, t, r, b = draw.textbbox((0, 0), str(num), font=f_brief_num)
        draw.text((chip_x + (chip_w - (r - l)) / 2 - l, ry + 1 + (21 - (b - t)) / 2 - t), str(num), font=f_brief_num, fill="#FFFFFF")

        # Full status pill matching legend 100%
        pill_x = chip_x + chip_w + 6
        st_w = 76
        draw.rounded_rectangle((pill_x, ry + 2, pill_x + st_w, ry + 21), radius=4, fill=STATUS_COLORS[status])
        sl, st_t, sr, sb = draw.textbbox((0, 0), status, font=f_pill_brief)
        draw.text((pill_x + (st_w - (sr - sl)) / 2 - sl, ry + 2 + (19 - (sb - st_t)) / 2 - st_t), status, font=f_pill_brief, fill="#FFFFFF")

        # Baseline-aligned Region·Topic tag + brief text
        baseline_y = ry + 18
        tag_x = pill_x + st_w + 8
        draw.text((tag_x, baseline_y), tag, font=f_brief_tag, fill=RED_ACCENT, anchor="ls")
        tag_w, _ = text_size(draw, tag, f_brief_tag)

        txt_x = tag_x + tag_w + 8
        avail_w = (brief_x0 + brief_w - 14) - txt_x
        tw, _ = text_size(draw, text, f_brief_txt)
        if tw <= avail_w:
            draw.text((txt_x, baseline_y), text, font=f_brief_txt, fill=INK, anchor="ls")
        else:
            tw2, _ = text_size(draw, text, f_cond_uni)
            assert tw2 <= avail_w, f"Brief {num} overflows single line at 19px: '{text}' ({tw2} > {avail_w})"
            draw.text((txt_x, baseline_y), text, font=f_cond_uni, fill=INK, anchor="ls")

    # 6. Footer (y = 1906..2034)
    dc_x0, dc_y0, dc_w, dc_h = 34, 1906, CANVAS_2X - 68, 72
    draw.rectangle((dc_x0, dc_y0, dc_x0 + dc_w, dc_y0 + dc_h), fill=DATE_BOX_BG, outline=RED_ACCENT, width=3)
    dc1w, _ = text_size(draw, DATE_CHECK_LINE_1, f_date_check)
    dc2w, _ = text_size(draw, DATE_CHECK_LINE_2, f_date_check)
    assert dc1w <= dc_w - 28, f"DATE CHECK line 1 overflows ({dc1w})"
    assert dc2w <= dc_w - 28, f"DATE CHECK line 2 overflows ({dc2w})"
    draw.text((dc_x0 + 14, dc_y0 + 10), DATE_CHECK_LINE_1, font=f_date_check, fill=INK)
    draw.text((dc_x0 + 14, dc_y0 + 38), DATE_CHECK_LINE_2, font=f_date_check, fill=INK)

    # Status legend + sources row (y = 1988..2030)
    leg_y = 1990
    lx = 34
    draw.text((lx, leg_y + 3), "STATUS:", font=f_sec_head, fill=NAVY)
    lx += 108
    for st_name in ("CONFIRMED", "OFFICIAL", "REPORTED", "CLAIM"):
        pw, _ = draw_status_pill(draw, lx, leg_y + 2, st_name, f_pill, pad_x=10, pad_y=4)
        lx += pw + 12

    src_txt = "SOURCES: Reuters · AP · BBC · AFP · Al Jazeera · CNN · France 24 · ESA · Live Science · UKMTO · Cryptonews · RugbyPass"
    sw, _ = text_size(draw, src_txt, f_footer)
    assert lx + 16 + sw <= CANVAS_2X - 34, f"Footer sources overflow ({lx + 16 + sw})"
    draw.text((CANVAS_2X - 34 - sw, leg_y + 5), src_txt, font=f_footer, fill=MUTED_INK)

    if out_art_boxes_1x is not None:
        out_art_boxes_1x.clear()
        for x0, y0, x1, y1 in art_boxes_2x:
            out_art_boxes_1x.append((x0 // 2, y0 // 2, x1 // 2, y1 // 2))
    return img.resize((CANVAS_1X, CANVAS_1X), Image.Resampling.LANCZOS)


def build_entry() -> Path:
    art_boxes_1x: List[Tuple[int, int, int, int]] = []
    base_img = render_canvas(quantize_art_colors=None, out_art_boxes_1x=art_boxes_1x)
    assert base_img.size == (CANVAS_1X, CANVAS_1X)
    base_img.save(OUTPUT_PATH, format="PNG", optimize=True, compress_level=9)
    size = OUTPUT_PATH.stat().st_size
    if size <= MAX_BYTES:
        print(f"Rendered {OUTPUT_PATH} ({size} bytes, lossless RGB)")
        return OUTPUT_PATH

    # Deterministically quantize ONLY the 13 art interiors at 1x while preserving crisp badge corners & all text
    for q_colors in (256, 192, 160, 128):
        out_img = base_img.copy()
        for box in art_boxes_1x:
            badge_box = (box[0], box[1], box[0] + 26, box[1] + 26)
            badge_patch = base_img.crop(badge_box)
            region = out_img.crop(box).quantize(
                colors=q_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
            ).convert("RGB")
            out_img.paste(region, (box[0], box[1]))
            out_img.paste(badge_patch, (badge_box[0], badge_box[1]))
        out_img.save(OUTPUT_PATH, format="PNG", optimize=True, compress_level=9)
        size = OUTPUT_PATH.stat().st_size
        print(f"Try 1x art quantize={q_colors}: {size} bytes")
        if size <= MAX_BYTES:
            print(f"Rendered {OUTPUT_PATH} ({size} bytes, 1x art quantize={q_colors})")
            return OUTPUT_PATH
    raise AssertionError(f"Could not keep {OUTPUT_PATH} <= {MAX_BYTES} bytes")


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-determinism", action="store_true")
    args = parser.parse_args()

    build_entry()
    h1 = sha256_of(OUTPUT_PATH)
    if args.verify_determinism:
        build_entry()
        h2 = sha256_of(OUTPUT_PATH)
        assert h1 == h2, f"Non-deterministic output: {h1} != {h2}"
        print(f"Determinism verified: sha256={h1}")


if __name__ == "__main__":
    main()

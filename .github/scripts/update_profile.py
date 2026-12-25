#!/usr/bin/env python3
"""Generate photorealistic Tokyo Night GitHub profile cards (PNG 3D city skyline + obsidian architectural SVGs)."""

import datetime
import json
import math
import os
import random
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

USERNAME = os.environ.get("GH_USERNAME", "rudravchaudhari167")
OUT_DIR = os.environ.get("OUT_DIR", "assets")

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        forkCount
      }
    }
    followers { totalCount }
    following { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Architectural midnight Tokyo palette (dark asphalt -> cool smoked steel -> warm tungsten/amber tower glow)
PALETTE = ["#1b202b", "#2d3a50", "#4f6789", "#8c9fb8", "#e0a564"]


def fetch_github_data(token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "tokyo-night-profile-updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def level_for_count(count: int, max_count: int) -> int:
    if count <= 0:
        return 0
    if max_count <= 4:
        return min(count, 4)
    ratio = count / max_count
    if ratio <= 0.05:
        return 1
    if ratio <= 0.14:
        return 2
    if ratio <= 0.40:
        return 3
    return 4


def escape_xml(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def load_font(size: int, bold: bool = False):
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def load_cjk_font(size: int):
    candidates = [
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/Supplemental/Hiragino Kaku Gothic ProN.ttc",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return None


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_rgb(c0: tuple, c1: tuple, t: float) -> tuple:
    t = max(0.0, min(1.0, t))
    return (
        int(round(lerp(c0[0], c1[0], t))),
        int(round(lerp(c0[1], c1[1], t))),
        int(round(lerp(c0[2], c1[2], t))),
    )


def clamp(v: float, lo: float = 0.0, hi: float = 255.0) -> int:
    return int(lo if v < lo else (hi if v > hi else v))


def render_stats_svg(repos: int, stars: int, forks: int, followers: int, following: int) -> str:
    icons = [
        '<path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h11A1.5 1.5 0 0 1 18 5.5v11a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 16.5v-11Z" stroke="#9eb3cf" stroke-width="1.4" fill="none"/><path d="M4 8.5h14M8.5 8.5v9.5" stroke="#9eb3cf" stroke-width="1.4"/>',
        '<path d="M11 3.5l2.3 4.66 5.15.75-3.72 3.63.88 5.12L11 15.24l-4.61 2.42.88-5.12-3.72-3.63 5.15-.75L11 3.5Z" stroke="#deb075" stroke-width="1.4" stroke-linejoin="round" fill="none"/>',
        '<circle cx="7" cy="5.5" r="2" stroke="#9eb3cf" stroke-width="1.4" fill="none"/><circle cx="15" cy="5.5" r="2" stroke="#9eb3cf" stroke-width="1.4" fill="none"/><circle cx="11" cy="16.5" r="2" stroke="#9eb3cf" stroke-width="1.4" fill="none"/><path d="M7 7.5v2a3 3 0 0 0 3 3h2a3 3 0 0 0 3-3v-2M11 12.5v2" stroke="#9eb3cf" stroke-width="1.4" stroke-linecap="round"/>',
        '<circle cx="9" cy="7.5" r="2.6" stroke="#c89e82" stroke-width="1.4" fill="none"/><path d="M4 17.2c0-2.6 2.2-4.4 5-4.4s5 1.8 5 4.4" stroke="#c89e82" stroke-width="1.4" stroke-linecap="round" fill="none"/><circle cx="15.5" cy="8.2" r="2" stroke="#c89e82" stroke-width="1.25" fill="none"/><path d="M16 12.9c1.9.3 3.2 1.7 3.2 3.6" stroke="#c89e82" stroke-width="1.25" stroke-linecap="round" fill="none"/>',
        '<circle cx="14.5" cy="7.5" r="2.5" stroke="#8fa6c6" stroke-width="1.4" fill="none"/><path d="M10.5 17c0-2.4 1.8-4 4-4s4 1.6 4 4M3.5 11h6m0 0l-2.3-2.3M9.5 11l-2.3 2.3" stroke="#8fa6c6" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
    ]
    items = [
        (repos, "Repositories"),
        (stars, "Stars"),
        (forks, "Forks"),
        (followers, "Followers"),
        (following, "Following"),
    ]
    width, height = 900, 86
    seg = width / 5.0
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="GitHub Stats">',
        '<defs>',
        '  <linearGradient id="stBg" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#11151d"/>',
        '    <stop offset="100%" stop-color="#0b0e14"/>',
        '  </linearGradient>',
        '</defs>',
        '<rect x="0.75" y="0.75" width="898.5" height="84.5" rx="16" fill="url(#stBg)" stroke="#272e3c" stroke-width="1.2"/>',
        '<line x1="20" y1="1" x2="880" y2="1" stroke="#424d63" stroke-opacity="0.35" stroke-width="1"/>',
    ]
    for idx, ((value, label), icon) in enumerate(zip(items, icons)):
        x0 = idx * seg
        if idx > 0:
            parts.append(f'<line x1="{x0:.1f}" y1="20" x2="{x0:.1f}" y2="66" stroke="#222836" stroke-width="1"/>')
        ix = x0 + 34
        tx = x0 + 68
        parts.append(f'<g transform="translate({ix:.1f}, 31)">{icon}</g>')
        parts.append(
            f'<text x="{tx:.1f}" y="42" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" '
            f'font-size="20" font-weight="600" fill="#e6ecf5">{escape_xml(value)}</text>'
        )
        parts.append(
            f'<text x="{tx:.1f}" y="60" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" '
            f'font-size="11.5" font-weight="500" fill="#7f8ba1">{escape_xml(label)}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def render_contributions_svg(calendar: dict) -> str:
    weeks = calendar.get("weeks", [])
    total = calendar.get("totalContributions", 0)
    all_counts = [d.get("contributionCount", 0) for w in weeks for d in w.get("contributionDays", [])]
    max_count = max(all_counts) if all_counts else 0

    width, height = 900, 212
    cell, gap = 12, 3.2
    step = cell + gap
    grid_w = len(weeks) * step - gap
    grid_x = (width - grid_w) / 2.0 + 18
    grid_y = 66

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Contributions Heatmap">',
        '<defs>',
        '  <linearGradient id="c2Bg" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#11151d"/>',
        '    <stop offset="100%" stop-color="#0b0e14"/>',
        '  </linearGradient>',
        '</defs>',
        f'<rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="16" fill="url(#c2Bg)" stroke="#272e3c" stroke-width="1.2"/>',
        '<g transform="translate(26, 20)">'
        '<rect x="0" y="9" width="4" height="9" rx="0.8" fill="none" stroke="#6f84a3" stroke-width="1.3"/>'
        '<rect x="6" y="4" width="4" height="14" rx="0.8" fill="none" stroke="#9eb3cf" stroke-width="1.3"/>'
        '<rect x="12" y="7" width="4" height="11" rx="0.8" fill="none" stroke="#deb075" stroke-width="1.3"/>'
        '</g>',
        '<text x="50" y="34" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="15.5" font-weight="600" fill="#e6ecf5">Contributions</text>',
        f'<text x="160" y="34" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="12" font-weight="400" fill="#7f8ba1">·  {total} in the last year</text>',
        '<rect x="786" y="17" width="88" height="26" rx="13" fill="#171c26" stroke="#2d3545" stroke-width="1"/>',
        '<text x="830" y="34" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11" font-weight="500" fill="#b7c3d6">Last year</text>',
    ]

    for row_idx, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        ly = grid_y + row_idx * step + cell - 2
        parts.append(
            f'<text x="{grid_x - 10:.1f}" y="{ly:.1f}" text-anchor="end" '
            f'font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6f7b91">{label}</text>'
        )

    last_month = None
    last_label_x = -100.0
    for w_idx, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        if not days:
            continue
        dt = datetime.date.fromisoformat(days[0]["date"])
        if dt.month != last_month:
            mx = grid_x + w_idx * step
            if mx - last_label_x >= 34:
                parts.append(
                    f'<text x="{mx:.1f}" y="{grid_y - 9}" '
                    f'font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6f7b91">{MONTH_NAMES[dt.month - 1]}</text>'
                )
                last_label_x = mx
            last_month = dt.month

    for w_idx, week in enumerate(weeks):
        x = grid_x + w_idx * step
        for d_idx, day in enumerate(week.get("contributionDays", [])):
            cnt = day.get("contributionCount", 0)
            fill = PALETTE[level_for_count(cnt, max_count)]
            y = grid_y + d_idx * step
            tip = f'{day["date"]}: {cnt} contribution{"s" if cnt != 1 else ""}'
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.4" fill="{fill}">'
                f'<title>{escape_xml(tip)}</title></rect>'
            )

    lx = grid_x + grid_w - 132
    ly = grid_y + 7 * step + 10
    parts.append(
        f'<text x="{lx:.1f}" y="{ly + 9:.1f}" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6f7b91">Less</text>'
    )
    sx = lx + 30
    for c in PALETTE:
        parts.append(f'<rect x="{sx:.1f}" y="{ly:.1f}" width="11" height="11" rx="2.2" fill="{c}"/>')
        sx += 14.5
    parts.append(
        f'<text x="{sx + 4:.1f}" y="{ly + 9:.1f}" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6f7b91">More</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def render_tokyo_city_real_png(calendar: dict, backdrop_path: str, out_path: str) -> None:
    """Composite realistic 3D architectural Tokyo skyscrapers onto the photorealistic Tokyo Bay backdrop."""
    W, H = 1800, 824
    if os.path.isfile(backdrop_path):
        bg = Image.open(backdrop_path).convert("RGB")
        if bg.size != (W, H):
            bg = bg.resize((W, H), Image.Resampling.LANCZOS)
    else:
        bg = Image.new("RGB", (W, H), (8, 11, 18))

    weeks = calendar.get("weeks", [])
    total = calendar.get("totalContributions", 0)
    num_w = len(weeks)
    num_d = 7
    all_counts = [d.get("contributionCount", 0) for w in weeks for d in w.get("contributionDays", [])]
    max_count = max(all_counts) if all_counts else 1

    # Isometric ground plane seated cleanly on Tokyo Bay waterfront above bottom legend
    wx, wy = 24.0, 5.2
    dx, dy = -23.0, 13.8
    min_rel_x = (num_d - 1) * dx
    max_rel_x = (num_w - 1) * wx
    ox = (W - (min_rel_x + max_rel_x)) / 2.0
    oy = 326.0

    # Render city geometry at 2x supersampling for razor-sharp anti-aliased architectural lines & windows
    S = 2

    def pt(w: float, d: float, z: float = 0.0) -> tuple:
        return ((ox + w * wx + d * dx) * S, (oy + w * wy + d * dy - z) * S)

    def pt1(w: float, d: float, z: float = 0.0) -> tuple:
        return (ox + w * wx + d * dx, oy + w * wy + d * dy - z)

    city_hi = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    bloom = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(city_hi)
    bd = ImageDraw.Draw(bloom)

    pad = 0.42
    slab_d = 24.0
    t0 = pt(-pad, -pad, 0)
    t1 = pt(num_w - 0.1 + pad, -pad, 0)
    t2 = pt(num_w - 0.1 + pad, num_d - 0.1 + pad, 0)
    t3 = pt(-pad, num_d - 0.1 + pad, 0)
    b1 = pt(num_w - 0.1 + pad, -pad, -slab_d)
    b2 = pt(num_w - 0.1 + pad, num_d - 0.1 + pad, -slab_d)
    b3 = pt(-pad, num_d - 0.1 + pad, -slab_d)

    # Grounded dark wet Tokyo Bay concrete pier & seawall embankment
    water_sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wsd = ImageDraw.Draw(water_sh)
    wsd.polygon([
        pt1(-pad - 0.25, -pad, -slab_d - 12),
        pt1(num_w + pad + 0.15, -pad, -slab_d - 12),
        pt1(num_w + pad + 0.15, num_d + pad + 0.2, -slab_d - 12),
        pt1(-pad - 0.25, num_d + pad + 0.2, -slab_d - 12),
    ], fill=(2, 4, 8, 210))
    water_sh = water_sh.filter(ImageFilter.GaussianBlur(radius=16))
    bg = Image.alpha_composite(bg.convert("RGBA"), water_sh).convert("RGB")

    # Pier asphalt top deck + concrete retaining wall sides
    cd.polygon([t0, t1, t2, t3], fill=(17, 21, 29, 255), outline=(44, 52, 68, 220))
    cd.polygon([t3, t2, b2, b3], fill=(18, 22, 30, 255), outline=(36, 42, 54, 220))
    cd.polygon([t2, t1, b1, b2], fill=(11, 14, 21, 255), outline=(28, 34, 46, 220))

    # Concrete seawall pilasters / vertical weathered joints along front retaining wall
    for i in range(1, num_w, 2):
        pu = pt(i, num_d - 0.1 + pad, 0)
        pd_b = pt(i, num_d - 0.1 + pad, -slab_d)
        cd.line([pu, pd_b], fill=(30, 36, 48, 185), width=S)
        # Subtle warm amber waterfront promenade lamps every few bays
        if i % 4 == 1:
            lamp_p = pt(i + 0.3, num_d - 0.1 + pad, -2.5)
            lp1 = pt1(i + 0.3, num_d - 0.1 + pad, -2.5)
            cd.ellipse([lamp_p[0] - 1.6 * S, lamp_p[1] - 1.2 * S, lamp_p[0] + 1.6 * S, lamp_p[1] + 1.2 * S], fill=(255, 208, 138, 235))
            bd.ellipse([lp1[0] - 8, lp1[1] - 5, lp1[0] + 8, lp1[1] + 10], fill=(255, 178, 92, 64))
            bd.line([(lp1[0], lp1[1] + 20), (lp1[0], lp1[1] + 48)], fill=(255, 172, 92, 34), width=3)

    # Subtle glowing waterfront avenue streetlights along the back boulevard edge
    for i in range(2, num_w - 1, 5):
        bp = pt(i, 0.08, 1.2)
        bp1 = pt1(i, 0.08, 1.2)
        cd.ellipse([bp[0] - 1.1 * S, bp[1] - 1.1 * S, bp[0] + 1.1 * S, bp[1] + 1.1 * S], fill=(255, 214, 152, 165))
        bd.ellipse([bp1[0] - 6, bp1[1] - 4, bp1[0] + 6, bp1[1] + 4], fill=(255, 182, 98, 28))

    # Crisp concrete parapet edge highlighting moonlight along top edge of pier
    cd.line([t3, t2], fill=(66, 78, 102, 188), width=2 * S)
    cd.line([t2, t1], fill=(84, 102, 130, 212), width=2 * S)

    # Subtle asphalt street grid lines across pier
    for w_idx in range(num_w + 1):
        cd.line([pt(w_idx, 0, 0), pt(w_idx, num_d, 0)], fill=(29, 35, 48, 150), width=1)
    for d_idx in range(num_d + 1):
        cd.line([pt(0, d_idx, 0), pt(num_w, d_idx, 0)], fill=(29, 35, 48, 150), width=1)

    # Realistic architectural material palettes (roof concrete, left shadowed facade, right moonlit facade, glass tint)
    MATERIALS = [
        # Smoked blue-grey glass (Marunouchi / Otemachi corporate tower)
        {"left": (24, 30, 42), "right": (36, 46, 64), "roof": (22, 26, 34), "trim": (58, 72, 96), "glass": (66, 86, 118)},
        # Dark anodized gunmetal / steel curtain wall (Shinjuku skyscrapers)
        {"left": (22, 25, 32), "right": (34, 39, 50), "roof": (20, 22, 28), "trim": (56, 64, 78), "glass": (58, 70, 90)},
        # Warm charcoal bronze-granite high-rise (Roppongi Hills vibe)
        {"left": (28, 26, 30), "right": (42, 38, 44), "roof": (24, 22, 26), "trim": (68, 62, 68), "glass": (86, 74, 68)},
        # Sleek deep slate-teal architectural glass (Toranomon Hills vibe)
        {"left": (20, 29, 38), "right": (30, 46, 60), "roof": (20, 26, 34), "trim": (54, 80, 98), "glass": (62, 94, 116)},
    ]

    WIN_WARM = [(255, 212, 146), (248, 194, 118), (255, 228, 178), (240, 176, 102)]
    WIN_COOL = [(186, 212, 240), (218, 232, 248), (156, 188, 224)]

    def draw_box(w0, d0, w1, d1, z0, z1, mat, rng_b, is_crown=False, is_landmark=False, lvl=1):
        """Draw one realistic architectural box volume with spandrel lines, mullions, windows & specular sheen."""
        p0, p1, p2, p3 = pt(w0, d0, z0), pt(w1, d0, z0), pt(w1, d1, z0), pt(w0, d1, z0)
        q0, q1, q2, q3 = pt(w0, d0, z1), pt(w1, d0, z1), pt(w1, d1, z1), pt(w0, d1, z1)
        bh = z1 - z0
        w_span = w1 - w0
        d_span = d1 - d0

        # Subtle vertical lighting gradient via banded polygons (darker street base -> cooler moonlit upper glass)
        bands = max(1, min(6, int(bh / 22)))
        for b in range(bands):
            t0_b = b / bands
            t1_b = (b + 1) / bands
            zb0 = z0 + bh * t0_b
            zb1 = z0 + bh * t1_b
            # Right face receives pale moonlight from upper right; left face picks up faint warm neighbor bounce low
            lt = 0.84 + 0.34 * t0_b
            rt = 0.88 + 0.42 * t0_b
            lc = (clamp(mat["left"][0] * lt + (1.0 - t0_b) * 8), clamp(mat["left"][1] * lt + (1.0 - t0_b) * 5), clamp(mat["left"][2] * lt))
            rc = (clamp(mat["right"][0] * rt), clamp(mat["right"][1] * rt + t0_b * 6), clamp(mat["right"][2] * rt + t0_b * 12))
            cd.polygon([pt(w0, d1, zb0), pt(w1, d1, zb0), pt(w1, d1, zb1), pt(w0, d1, zb1)], fill=(*lc, 255))
            cd.polygon([pt(w1, d0, zb0), pt(w1, d1, zb0), pt(w1, d1, zb1), pt(w1, d0, zb1)], fill=(*rc, 255))

        # Diagonal specular glass reflection sheen on tall upper curtain walls (huge realism cue!)
        if bh > 44:
            sh_z0 = z0 + bh * 0.45
            sh_z1 = z0 + bh * 0.90
            cd.polygon([
                pt(w1, d0 + d_span * 0.12, sh_z0),
                pt(w1, d0 + d_span * 0.52, sh_z1),
                pt(w1, d0 + d_span * 0.78, sh_z1),
                pt(w1, d0 + d_span * 0.38, sh_z0),
            ], fill=(*mat["glass"], 42))

        # Roof slab with dark tar/gravel surface & recessed parapet rim
        cd.polygon([q0, q1, q2, q3], fill=(*mat["roof"], 255), outline=(*mat["trim"], 210))
        # Subtle vertical architectural corner highlights (sharp beveled steel edges!)
        cd.line([p2, q2], fill=(*mat["trim"], 185), width=1)
        cd.line([p1, q1], fill=(*mat["trim"], 145), width=1)

        # Crisp micro floor rows & recessed office windows
        floor_step = 4.6 if bh > 70 else 5.2
        num_floors = max(1, int((bh - 5.5) / floor_step))
        cols_l = 4 if w_span > 0.65 else 3
        cols_r = 4 if d_span > 0.65 else 3

        # Ground floor warm lobby / storefront illumination band (realistic city street glow!)
        if z0 < 1.0 and bh > 22:
            lz0, lz1 = 1.6, 5.6
            cd.polygon([
                pt(w0 + 0.08 * w_span, d1, lz0),
                pt(w1 - 0.08 * w_span, d1, lz0),
                pt(w1 - 0.08 * w_span, d1, lz1),
                pt(w0 + 0.08 * w_span, d1, lz1),
            ], fill=(242, 198, 128, 175))
            cd.polygon([
                pt(w1, d0 + 0.1 * d_span, lz0),
                pt(w1, d1 - 0.1 * d_span, lz0),
                pt(w1, d1 - 0.1 * d_span, lz1),
                pt(w1, d0 + 0.1 * d_span, lz1),
            ], fill=(215, 180, 124, 130))
            bp = pt1((w0 + w1) * 0.5, d1, 3.0)
            bd.ellipse([bp[0] - 10, bp[1] - 5, bp[0] + 10, bp[1] + 5], fill=(255, 190, 108, 42))

        for fl in range(num_floors):
            fz0 = z0 + (6.8 if z0 < 1.0 else 2.2) + fl * floor_step
            fz1 = fz0 + 2.3
            if fz1 >= z1 - 2.6:
                break

            # Subtle horizontal concrete spandrel line
            cd.line([pt(w0, d1, fz0 - 0.8), pt(w1, d1, fz0 - 0.8)], fill=(12, 15, 22, 105), width=1)
            cd.line([pt(w1, d0, fz0 - 0.8), pt(w1, d1, fz0 - 0.8)], fill=(12, 15, 22, 105), width=1)

            # Realistic office lighting: sometimes whole floor lit, otherwise mixed lit & unlit reflective panes
            floor_mode = rng_b.random()
            if floor_mode < 0.08:
                lit_prob = 0.90  # Late-night active office floor
                floor_tone = rng_b.choice(["cool", "warm"])
            elif floor_mode < 0.24:
                lit_prob = 0.06  # Dark mechanical/unoccupied floor
                floor_tone = "warm"
            else:
                lit_prob = 0.44 + (0.12 if is_landmark else 0.0)
                floor_tone = "mixed"

            # Left facade windows
            for c_idx in range(cols_l):
                u0 = 0.09 + c_idx * (0.82 / cols_l)
                u1 = u0 + (0.64 / cols_l)
                if rng_b.random() < lit_prob:
                    if floor_tone == "cool" or (floor_tone == "mixed" and rng_b.random() < 0.34):
                        wc = rng_b.choice(WIN_COOL)
                        wa = rng_b.randint(155, 228)
                    else:
                        wc = rng_b.choice(WIN_WARM)
                        wa = rng_b.randint(165, 240)
                    cd.polygon([
                        pt(w0 + u0 * w_span, d1, fz0),
                        pt(w0 + u1 * w_span, d1, fz0),
                        pt(w0 + u1 * w_span, d1, fz1),
                        pt(w0 + u0 * w_span, d1, fz1),
                    ], fill=(*wc, wa))
                    if wa > 218 and rng_b.random() < 0.38:
                        gp = pt1(w0 + (u0 + u1) * 0.5 * w_span, d1, (fz0 + fz1) * 0.5)
                        bd.ellipse([gp[0] - 4.5, gp[1] - 3.5, gp[0] + 4.5, gp[1] + 3.5], fill=(*wc, 48))
                else:
                    # Unlit dark reflective window pane (essential for real glass look!)
                    cd.polygon([
                        pt(w0 + u0 * w_span, d1, fz0),
                        pt(w0 + u1 * w_span, d1, fz0),
                        pt(w0 + u1 * w_span, d1, fz1),
                        pt(w0 + u0 * w_span, d1, fz1),
                    ], fill=(14, 19, 28, 175))

            # Right facade windows (slightly cooler sky reflections)
            for c_idx in range(cols_r):
                u0 = 0.09 + c_idx * (0.82 / cols_r)
                u1 = u0 + (0.64 / cols_r)
                if rng_b.random() < lit_prob * 0.88:
                    if floor_tone == "cool" or (floor_tone == "mixed" and rng_b.random() < 0.44):
                        wc = rng_b.choice(WIN_COOL)
                        wa = rng_b.randint(140, 212)
                    else:
                        wc = rng_b.choice(WIN_WARM)
                        wa = rng_b.randint(145, 218)
                    cd.polygon([
                        pt(w1, d0 + u0 * d_span, fz0),
                        pt(w1, d0 + u1 * d_span, fz0),
                        pt(w1, d0 + u1 * d_span, fz1),
                        pt(w1, d0 + u0 * d_span, fz1),
                    ], fill=(*wc, wa))
                    if wa > 205 and rng_b.random() < 0.30:
                        gp = pt1(w1, d0 + (u0 + u1) * 0.5 * d_span, (fz0 + fz1) * 0.5)
                        bd.ellipse([gp[0] - 4.0, gp[1] - 3.0, gp[0] + 4.0, gp[1] + 3.0], fill=(*wc, 38))
                else:
                    cd.polygon([
                        pt(w1, d0 + u0 * d_span, fz0),
                        pt(w1, d0 + u1 * d_span, fz0),
                        pt(w1, d0 + u1 * d_span, fz1),
                        pt(w1, d0 + u0 * d_span, fz1),
                    ], fill=(16, 22, 34, 165))

        # Illuminated observation sky-deck band near top of landmark / high-rise crown!
        if is_crown and bh > 18:
            gz0, gz1 = z1 - 6.2, z1 - 2.4
            cd.polygon([pt(w0 + 0.05 * w_span, d1, gz0), pt(w1 - 0.05 * w_span, d1, gz0),
                        pt(w1 - 0.05 * w_span, d1, gz1), pt(w0 + 0.05 * w_span, d1, gz1)],
                       fill=(255, 232, 186, 230))
            cd.polygon([pt(w1, d0 + 0.05 * d_span, gz0), pt(w1, d1 - 0.05 * d_span, gz0),
                        pt(w1, d1 - 0.05 * d_span, gz1), pt(w1, d0 + 0.05 * d_span, gz1)],
                       fill=(235, 222, 192, 210))
            cp = pt1((w0 + w1) * 0.5, (d0 + d1) * 0.5, (gz0 + gz1) * 0.5)
            bd.ellipse([cp[0] - 18, cp[1] - 8, cp[0] + 18, cp[1] + 8], fill=(255, 220, 152, 85))

    # Draw back-to-front painter's order (correct isometric occlusion!)
    gap = 0.09
    span = 1.0 - 2 * gap
    for w_idx, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        for d_idx, day in enumerate(days):
            cnt = day.get("contributionCount", 0)
            if cnt <= 0:
                # Occasional faint warm streetlamp dot at intersection on dark inactive blocks
                if (w_idx * 7 + d_idx) % 19 == 0:
                    lp = pt(w_idx + 0.12, d_idx + 0.88, 0.2)
                    lp1 = pt1(w_idx + 0.12, d_idx + 0.88, 0.2)
                    cd.ellipse([lp[0] - S, lp[1] - S, lp[0] + S, lp[1] + S], fill=(255, 200, 128, 130))
                    bd.ellipse([lp1[0] - 3.5, lp1[1] - 2.5, lp1[0] + 3.5, lp1[1] + 2.5], fill=(255, 180, 92, 24))
                continue

            lvl = level_for_count(cnt, max_count)
            seed_val = int(day["date"].replace("-", ""))
            rng_b = random.Random(seed_val)
            mat = MATERIALS[(seed_val + w_idx) % len(MATERIALS)]

            w0 = w_idx + gap
            d0 = d_idx + gap
            w1 = w0 + span
            d1 = d0 + span

            # Smooth realistic skyscraper skyline topography curve (not flat cubes + 1 red stick!)
            h = 18.0 + ((cnt / max_count) ** 0.44) * 182.0
            is_landmark = lvl == 4

            if is_landmark:
                # Flagship Tokyo supertall: podium + main tower + setback sky-deck + mechanical crown + spire!
                z_podium = h * 0.22
                z_mid = h * 0.72
                z_top = h
                draw_box(w0, d0, w1, d1, 0, z_podium, mat, rng_b, lvl=lvl)
                ins1 = 0.08
                draw_box(w0 + ins1, d0 + ins1, w1 - ins1, d1 - ins1, z_podium, z_mid, mat, rng_b, is_landmark=True, lvl=lvl)
                ins2 = 0.15
                draw_box(w0 + ins2, d0 + ins2, w1 - ins2, d1 - ins2, z_mid, z_top, mat, rng_b, is_crown=True, is_landmark=True, lvl=lvl)
                # Rooftop steel communication mast & red aviation strobe
                rc = pt((w0 + w1) * 0.5, (d0 + d1) * 0.5, z_top)
                rc1 = pt1((w0 + w1) * 0.5, (d0 + d1) * 0.5, z_top)
                rt = (rc[0], rc[1] - 32 * S)
                rt1 = (rc1[0], rc1[1] - 32)
                cd.line([rc, rt], fill=(168, 178, 194, 240), width=2 * S)
                cd.line([(rc[0] - 4 * S, rc[1]), (rc[0] - 1 * S, rc[1] - 16 * S)], fill=(120, 130, 148, 210), width=S)
                cd.line([(rc[0] + 4 * S, rc[1]), (rc[0] + 1 * S, rc[1] - 16 * S)], fill=(120, 130, 148, 210), width=S)
                cd.ellipse([rt[0] - 2.3 * S, rt[1] - 2.3 * S, rt[0] + 2.3 * S, rt[1] + 2.3 * S], fill=(255, 76, 66, 255))
                bd.ellipse([rt1[0] - 11, rt1[1] - 11, rt1[0] + 11, rt1[1] + 11], fill=(255, 62, 54, 140))
            elif lvl == 3 or (lvl == 2 and rng_b.random() < 0.42):
                # Stepped Shinjuku-style high-rise skyscraper!
                z_base = h * 0.74
                draw_box(w0, d0, w1, d1, 0, z_base, mat, rng_b, lvl=lvl)
                ins = rng_b.uniform(0.11, 0.17)
                draw_box(w0 + ins, d0 + ins, w1 - ins, d1 - ins, z_base, h, mat, rng_b, is_crown=(lvl == 3), lvl=lvl)
                if lvl == 3:
                    rc = pt((w0 + w1) * 0.5, (d0 + d1) * 0.5, h)
                    rc1 = pt1((w0 + w1) * 0.5, (d0 + d1) * 0.5, h)
                    spire_h = rng_b.randint(12, 20)
                    rt = (rc[0], rc[1] - spire_h * S)
                    rt1 = (rc1[0], rc1[1] - spire_h)
                    cd.line([rc, rt], fill=(140, 152, 170, 215), width=S)
                    cd.ellipse([rt[0] - 1.6 * S, rt[1] - 1.6 * S, rt[0] + 1.6 * S, rt[1] + 1.6 * S], fill=(255, 82, 72, 240))
                    bd.ellipse([rt1[0] - 7, rt1[1] - 7, rt1[0] + 7, rt1[1] + 7], fill=(255, 68, 60, 105))
            else:
                draw_box(w0, d0, w1, d1, 0, h, mat, rng_b, lvl=lvl)
                # Realistic rooftop HVAC chiller / elevator penthouse box
                if rng_b.random() < 0.75:
                    hw = rng_b.uniform(0.18, 0.30)
                    hd_s = rng_b.uniform(0.18, 0.30)
                    cx = rng_b.uniform(w0 + 0.12, w1 - 0.12 - hw)
                    cy = rng_b.uniform(d0 + 0.12, d1 - 0.12 - hd_s)
                    ph = rng_b.uniform(2.8, 5.2)
                    p_top = [pt(cx, cy, h + ph), pt(cx + hw, cy, h + ph), pt(cx + hw, cy + hd_s, h + ph), pt(cx, cy + hd_s, h + ph)]
                    cd.polygon([pt(cx, cy + hd_s, h), pt(cx + hw, cy + hd_s, h), p_top[2], p_top[3]], fill=(28, 32, 42, 255))
                    cd.polygon([pt(cx + hw, cy, h), pt(cx + hw, cy + hd_s, h), p_top[2], p_top[1]], fill=(20, 24, 32, 255))
                    cd.polygon(p_top, fill=(38, 44, 56, 255))

    # Downsample 2x supersampled architectural city cleanly for razor-sharp anti-aliasing!
    city = city_hi.resize((W, H), Image.Resampling.LANCZOS)

    # Composite subtle real multi-pass optical bloom onto lit skyscraper city!
    bloom_tight = bloom.filter(ImageFilter.GaussianBlur(radius=3.8))
    bloom_wide = bloom.filter(ImageFilter.GaussianBlur(radius=11.0))
    bloom_tight = bloom_tight.point(lambda p: int(p * 0.78))
    bloom_wide = bloom_wide.point(lambda p: int(p * 0.42))

    # Add subtle mirrored skyscraper glow on the dark bay water right beneath the right-hand district!
    water_refl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wrd = ImageDraw.Draw(water_refl)
    wrd.ellipse([1040, 585, 1660, 775], fill=(225, 165, 98, 24))
    wrd.ellipse([1180, 605, 1580, 755], fill=(156, 186, 224, 18))
    water_refl = water_refl.filter(ImageFilter.GaussianBlur(radius=28))

    out = bg.convert("RGBA")
    out = Image.alpha_composite(out, water_refl)
    out = Image.alpha_composite(out, city)
    out = Image.alpha_composite(out, bloom_wide)
    out = Image.alpha_composite(out, bloom_tight)

    # Clean minimal architectural card typography (subtle, no neon pills!)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    f_title = load_font(31, bold=True)
    f_sub = load_font(22, bold=False)
    f_leg = load_font(20, bold=False)
    f_cjk = load_cjk_font(23)

    # Tiny minimal isometric building mark
    od.polygon([(66, 46), (80, 54), (66, 62), (52, 54)], fill=(186, 206, 232, 235))
    od.polygon([(52, 54), (66, 62), (66, 78), (52, 70)], fill=(102, 122, 152, 235))
    od.polygon([(80, 54), (66, 62), (66, 78), (80, 70)], fill=(66, 82, 110, 235))

    od.text((98, 44), "Tokyo Night City", font=f_title, fill=(234, 240, 248, 242))
    od.text((380, 50), f"·  {total} contributions in the last year", font=f_sub, fill=(148, 162, 186, 225))

    # Minimal bottom-left title
    if f_cjk is not None:
        od.text((54, 758), "東京の夜", font=f_cjk, fill=(170, 184, 208, 195))
        od.text((162, 761), "·  Tokyo Bay Waterfront", font=f_leg, fill=(130, 144, 168, 185))
    else:
        od.text((54, 761), "Tokyo Night City  ·  Bay Waterfront", font=f_leg, fill=(142, 156, 180, 195))

    # Subtle bottom-right legend
    od.text((1462, 761), "Less", font=f_leg, fill=(132, 146, 170, 200))
    lx = 1522
    for hex_c in PALETTE:
        rgb = tuple(int(hex_c[i:i + 2], 16) for i in (1, 3, 5))
        od.rounded_rectangle([lx, 762, lx + 20, 782], radius=4, fill=(*rgb, 240))
        lx += 28
    od.text((lx + 8, 761), "More", font=f_leg, fill=(132, 146, 170, 200))

    out = Image.alpha_composite(out, overlay)

    # Very subtle photographic film finish + rounded card mask + hairline slate border
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([2, 2, W - 3, H - 3], radius=34, fill=255)
    final = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    final.paste(out, (0, 0), mask)
    ImageDraw.Draw(final).rounded_rectangle([1, 1, W - 2, H - 2], radius=34, outline=(46, 55, 72, 235), width=2)

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    final.save(out_path, "PNG", optimize=True)


def render_tech_stack_svg() -> str:
    width, height = 900, 112
    row1 = ["C++", "Python", "Java", "JavaScript", "TypeScript"]
    row2 = ["Embedded Systems", "IoT", "Machine Learning", "Web Development"]

    def pill_width(label: str) -> float:
        return max(56.0, len(label) * 7.8 + 30.0)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Tech Stack">',
        '<text x="24" y="24" font-family="Courier New, monospace" font-size="14.5" font-weight="700" fill="#deb075">&lt;/&gt;</text>',
        '<text x="60" y="24" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="15" font-weight="600" fill="#e6ecf5">Tech Stack</text>',
        '<line x1="150" y1="19" x2="876" y2="19" stroke="#232a38" stroke-width="1"/>',
    ]
    for r_idx, row in enumerate([row1, row2]):
        y = 38 + r_idx * 36
        x = 24.0
        for label in row:
            pw = pill_width(label)
            parts.append(
                f'<rect x="{x:.1f}" y="{y}" width="{pw:.1f}" height="28" rx="14" fill="#10141c" stroke="#2b3344" stroke-width="1"/>'
            )
            parts.append(
                f'<text x="{x + pw / 2:.1f}" y="{y + 18}" text-anchor="middle" '
                f'font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="12" font-weight="500" fill="#cdd7e6">{escape_xml(label)}</text>'
            )
            x += pw + 10.0
    parts.append("</svg>")
    return "\n".join(parts)


def render_footer_svg() -> str:
    width, height = 900, 72
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Footer">
  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="14" fill="#0d1118" stroke="#262d3b" stroke-width="1"/>
  <path d="M0 54 Q220 42 450 56 T900 48 L900 72 L0 72 Z" fill="#131822" opacity="0.85"/>
  <text x="450" y="34" text-anchor="middle" font-family="Hiragino Mincho ProN, Yu Mincho, Georgia, serif" font-size="14.5" letter-spacing="4" fill="#cfd8e6">一歩ずつ</text>
  <text x="450" y="52" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" letter-spacing="1.4" fill="#8fa0ba">One step at a time</text>
</svg>"""


def generate_from_payload(data: dict) -> None:
    user = data["data"]["user"]
    repos = user["repositories"]["totalCount"]
    stars = sum(n["stargazerCount"] for n in user["repositories"]["nodes"])
    forks = sum(n["forkCount"] for n in user["repositories"]["nodes"])
    followers = user["followers"]["totalCount"]
    following = user["following"]["totalCount"]
    calendar = user["contributionsCollection"]["contributionCalendar"]

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "tokyo-stats-real.svg"), "w", encoding="utf-8") as f:
        f.write(render_stats_svg(repos, stars, forks, followers, following))
    with open(os.path.join(OUT_DIR, "tokyo-contributions-real.svg"), "w", encoding="utf-8") as f:
        f.write(render_contributions_svg(calendar))
    backdrop_path = os.path.join(OUT_DIR, "tokyo-backdrop.png")
    render_tokyo_city_real_png(calendar, backdrop_path, os.path.join(OUT_DIR, "tokyo-city-real.png"))
    with open(os.path.join(OUT_DIR, "tokyo-tech-stack-real.svg"), "w", encoding="utf-8") as f:
        f.write(render_tech_stack_svg())
    with open(os.path.join(OUT_DIR, "tokyo-footer-real.svg"), "w", encoding="utf-8") as f:
        f.write(render_footer_svg())
    print(
        f"Generated realistic Tokyo Night assets in {OUT_DIR}: repos={repos}, stars={stars}, "
        f"forks={forks}, followers={followers}, following={following}, contribs={calendar['totalContributions']}"
    )


def main() -> None:
    if len(sys.argv) == 2 and os.path.isfile(sys.argv[1]):
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            generate_from_payload(json.load(f))
        return

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("Missing GITHUB_TOKEN environment variable (or pass a JSON file path).")
    generate_from_payload(fetch_github_data(token))


if __name__ == "__main__":
    main()

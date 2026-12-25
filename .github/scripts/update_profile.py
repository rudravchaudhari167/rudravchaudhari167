#!/usr/bin/env python3
"""Generate Tokyo Night themed GitHub profile SVGs with a 3D isometric lit skyscraper city."""

import datetime
import json
import os
import random
import sys
import urllib.request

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

# Classic Tokyo Night palette (low -> peak neon)
PALETTE = ["#24283b", "#3d59a1", "#7aa2f7", "#bb9af7", "#f7768e"]

# 3D skyscraper face colors (roof, left glass facade, right shaded glass facade, roof glow trim)
TOWER_3D = [
    ("#222638", "#1a1d2b", "#141622", "none"),       # 0: dark city block / street
    ("#3b528d", "#28365e", "#1d2745", "#5679c7"),    # 1: low mid-rise building
    ("#5a7be0", "#30447a", "#213058", "#7aa2f7"),    # 2: blue glass tower
    ("#9a7de0", "#453370", "#2f224f", "#bb9af7"),    # 3: violet neon skyscraper
    ("#e05e78", "#6b2b42", "#4b1c2e", "#f7768e"),    # 4: sakura-crimson landmark tower
]

WINDOW_COLORS = ["#ffd580", "#ffe6a7", "#7dcfff", "#c0caf5", "#f7768e", "#ff9e64"]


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
    if ratio <= 0.2:
        return 1
    if ratio <= 0.45:
        return 2
    if ratio <= 0.72:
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


def render_stats_svg(repos: int, stars: int, forks: int, followers: int, following: int) -> str:
    icons = [
        ("#7dcfff", '<path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h11A1.5 1.5 0 0 1 18 5.5v11a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 16.5v-11Z" stroke="#7dcfff" stroke-width="1.5" fill="none"/><path d="M4 8.5h14M8.5 8.5v9.5" stroke="#7dcfff" stroke-width="1.5"/>'),
        ("#e0af68", '<path d="M11 3.5l2.3 4.66 5.15.75-3.72 3.63.88 5.12L11 15.24l-4.61 2.42.88-5.12-3.72-3.63 5.15-.75L11 3.5Z" stroke="#e0af68" stroke-width="1.5" stroke-linejoin="round" fill="none"/>'),
        ("#bb9af7", '<circle cx="7" cy="5.5" r="2" stroke="#bb9af7" stroke-width="1.5" fill="none"/><circle cx="15" cy="5.5" r="2" stroke="#bb9af7" stroke-width="1.5" fill="none"/><circle cx="11" cy="16.5" r="2" stroke="#bb9af7" stroke-width="1.5" fill="none"/><path d="M7 7.5v2a3 3 0 0 0 3 3h2a3 3 0 0 0 3-3v-2M11 12.5v2" stroke="#bb9af7" stroke-width="1.5" stroke-linecap="round"/>'),
        ("#f7768e", '<circle cx="9" cy="7.5" r="2.6" stroke="#f7768e" stroke-width="1.5" fill="none"/><path d="M4 17.2c0-2.6 2.2-4.4 5-4.4s5 1.8 5 4.4" stroke="#f7768e" stroke-width="1.5" stroke-linecap="round" fill="none"/><circle cx="15.5" cy="8.2" r="2" stroke="#f7768e" stroke-width="1.3" fill="none"/><path d="M16 12.9c1.9.3 3.2 1.7 3.2 3.6" stroke="#f7768e" stroke-width="1.3" stroke-linecap="round" fill="none"/>'),
        ("#7aa2f7", '<circle cx="14.5" cy="7.5" r="2.5" stroke="#7aa2f7" stroke-width="1.5" fill="none"/><path d="M10.5 17c0-2.4 1.8-4 4-4s4 1.6 4 4M3.5 11h6m0 0l-2.3-2.3M9.5 11l-2.3 2.3" stroke="#7aa2f7" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'),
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
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Tokyo Night GitHub Stats">',
        '<defs>',
        '  <linearGradient id="stBg" x1="0" y1="0" x2="1" y2="1">',
        '    <stop offset="0%" stop-color="#13141f"/>',
        '    <stop offset="50%" stop-color="#1a1b26"/>',
        '    <stop offset="100%" stop-color="#202336"/>',
        '  </linearGradient>',
        '  <linearGradient id="stGlow" x1="0" y1="0" x2="1" y2="0">',
        '    <stop offset="0%" stop-color="#7dcfff" stop-opacity="0.55"/>',
        '    <stop offset="50%" stop-color="#bb9af7" stop-opacity="0.55"/>',
        '    <stop offset="100%" stop-color="#f7768e" stop-opacity="0.55"/>',
        '  </linearGradient>',
        '</defs>',
        '<rect x="1" y="1" width="898" height="84" rx="18" fill="url(#stBg)" stroke="url(#stGlow)" stroke-width="1.3"/>',
        # Twinkling micro stars
        '<circle cx="164" cy="14" r="1.1" fill="#c0caf5" opacity="0.65"><animate attributeName="opacity" values="0.2;0.9;0.2" dur="3.4s" repeatCount="indefinite"/></circle>',
        '<circle cx="520" cy="70" r="1.0" fill="#7dcfff" opacity="0.55"><animate attributeName="opacity" values="0.15;0.85;0.15" dur="4.1s" repeatCount="indefinite"/></circle>',
        '<circle cx="860" cy="18" r="1.1" fill="#f7768e" opacity="0.55"><animate attributeName="opacity" values="0.2;0.85;0.2" dur="2.9s" repeatCount="indefinite"/></circle>',
    ]
    for idx, ((value, label), (_, icon)) in enumerate(zip(items, icons)):
        x0 = idx * seg
        if idx > 0:
            parts.append(f'<line x1="{x0:.1f}" y1="18" x2="{x0:.1f}" y2="68" stroke="#323750" stroke-width="1.2"/>')
        ix = x0 + 34
        tx = x0 + 68
        parts.append(f'<g transform="translate({ix:.1f}, 31)">{icon}</g>')
        parts.append(
            f'<text x="{tx:.1f}" y="42" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" '
            f'font-size="20" font-weight="700" fill="#e0e8ff">{escape_xml(value)}</text>'
        )
        parts.append(
            f'<text x="{tx:.1f}" y="60" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" '
            f'font-size="12" font-weight="500" fill="#8f9bbd">{escape_xml(label)}</text>'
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
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Tokyo Night Contributions">',
        '<defs>',
        '  <linearGradient id="c2Bg" x1="0" y1="0" x2="1" y2="1">',
        '    <stop offset="0%" stop-color="#13141f"/>',
        '    <stop offset="55%" stop-color="#1a1b26"/>',
        '    <stop offset="100%" stop-color="#221f35"/>',
        '  </linearGradient>',
        '</defs>',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="18" fill="url(#c2Bg)" stroke="#414868" stroke-width="1.3"/>',
        '<g transform="translate(26, 20)">'
        '<rect x="0" y="9" width="4" height="9" rx="1" fill="none" stroke="#7dcfff" stroke-width="1.4"/>'
        '<rect x="6" y="4" width="4" height="14" rx="1" fill="none" stroke="#bb9af7" stroke-width="1.4"/>'
        '<rect x="12" y="7" width="4" height="11" rx="1" fill="none" stroke="#f7768e" stroke-width="1.4"/>'
        '</g>',
        '<text x="50" y="34" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="16" font-weight="700" fill="#e0e8ff">Contributions</text>',
        f'<text x="165" y="34" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="12" font-weight="500" fill="#8f9bbd">•  {total} in the last year</text>',
        '<rect x="786" y="17" width="88" height="26" rx="13" fill="#24283b" stroke="#414868" stroke-width="1"/>',
        '<text x="830" y="34" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11.5" font-weight="600" fill="#c0caf5">Last year</text>',
    ]

    for row_idx, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        ly = grid_y + row_idx * step + cell - 2
        parts.append(
            f'<text x="{grid_x - 10:.1f}" y="{ly:.1f}" text-anchor="end" '
            f'font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#7c87a6">{label}</text>'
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
                    f'font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#7c87a6">{MONTH_NAMES[dt.month - 1]}</text>'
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
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.8" fill="{fill}">'
                f'<title>{escape_xml(tip)}</title></rect>'
            )

    lx = grid_x + grid_w - 132
    ly = grid_y + 7 * step + 10
    parts.append(
        f'<text x="{lx:.1f}" y="{ly + 9:.1f}" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#7c87a6">Less</text>'
    )
    sx = lx + 30
    for c in PALETTE:
        parts.append(f'<rect x="{sx:.1f}" y="{ly:.1f}" width="11" height="11" rx="2.6" fill="{c}"/>')
        sx += 14.5
    parts.append(
        f'<text x="{sx + 4:.1f}" y="{ly + 9:.1f}" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#7c87a6">More</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def render_contributions_3d_svg(calendar: dict) -> str:
    """3D Isometric Tokyo Night City Skyline — every contribution day is a lit skyscraper with windows & beacons."""
    weeks = calendar.get("weeks", [])
    total = calendar.get("totalContributions", 0)
    num_w = len(weeks)
    num_d = 7
    all_counts = [d.get("contributionCount", 0) for w in weeks for d in w.get("contributionDays", [])]
    max_count = max(all_counts) if all_counts else 1

    width, height = 900, 412
    wx, wy = 12.2, 2.7
    dx, dy = -12.0, 7.1

    min_rel_x = (num_d - 1) * dx
    max_rel_x = (num_w - 1) * wx
    ox = (width - (min_rel_x + max_rel_x)) / 2.0
    oy = 156.0

    def pt(w: float, d: float, z: float = 0.0) -> tuple:
        return (ox + w * wx + d * dx, oy + w * wy + d * dy - z)

    def fmt(p: tuple) -> str:
        return f"{p[0]:.1f},{p[1]:.1f}"

    def poly(points: list, fill: str, stroke: str = "none", sw: float = 0.0) -> str:
        pts = " ".join(fmt(p) for p in points)
        st = f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"' if stroke != "none" else ""
        return f'<polygon points="{pts}" fill="{fill}"{st}/>'

    rng = random.Random(2026)

    # Twinkling stars in midnight Tokyo sky
    stars_svg = []
    for _ in range(38):
        sx = rng.randint(18, width - 18)
        sy = rng.randint(16, 175)
        sr = round(rng.uniform(0.7, 1.5), 1)
        sc = rng.choice(["#e0e8ff", "#c0caf5", "#7dcfff", "#f7768e", "#ffd580"])
        sdur = round(rng.uniform(2.2, 5.2), 1)
        sdel = round(rng.uniform(0.0, 3.0), 1)
        stars_svg.append(
            f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{sc}" opacity="0.6">'
            f'<animate attributeName="opacity" values="0.18;0.95;0.18" dur="{sdur}s" begin="{sdel}s" repeatCount="indefinite"/>'
            f'</circle>'
        )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Tokyo Night 3D Contributions City">',
        '<defs>',
        '  <linearGradient id="nightSky" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#0b0d17"/>',
        '    <stop offset="52%" stop-color="#161826"/>',
        '    <stop offset="82%" stop-color="#221d38"/>',
        '    <stop offset="100%" stop-color="#181529"/>',
        '  </linearGradient>',
        '  <radialGradient id="moonGlow" cx="50%" cy="50%" r="50%">',
        '    <stop offset="0%" stop-color="#dce4ff" stop-opacity="0.34"/>',
        '    <stop offset="55%" stop-color="#7aa2f7" stop-opacity="0.12"/>',
        '    <stop offset="100%" stop-color="#161826" stop-opacity="0"/>',
        '  </radialGradient>',
        '  <radialGradient id="cityGlow" cx="50%" cy="50%" r="50%">',
        '    <stop offset="0%" stop-color="#f7768e" stop-opacity="0.22"/>',
        '    <stop offset="50%" stop-color="#bb9af7" stop-opacity="0.10"/>',
        '    <stop offset="100%" stop-color="#161826" stop-opacity="0"/>',
        '  </radialGradient>',
        '  <linearGradient id="fujiNight" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#3a335c"/>',
        '    <stop offset="55%" stop-color="#202136"/>',
        '    <stop offset="100%" stop-color="#161826" stop-opacity="0"/>',
        '  </linearGradient>',
        '  <linearGradient id="neonEdge" x1="0" y1="0" x2="1" y2="0">',
        '    <stop offset="0%" stop-color="#7dcfff"/>',
        '    <stop offset="50%" stop-color="#bb9af7"/>',
        '    <stop offset="100%" stop-color="#f7768e"/>',
        '  </linearGradient>',
        '  <clipPath id="cityClip"><rect x="1" y="1" width="898" height="410" rx="20"/></clipPath>',
        '</defs>',
        '<g clip-path="url(#cityClip)">',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="20" fill="url(#nightSky)"/>',
        # Ambient neon horizon glow behind Tokyo skyline
        '<ellipse cx="520" cy="248" rx="420" ry="110" fill="url(#cityGlow)"/>',
        # Twinkling stars
        "\n".join(stars_svg),
        # Glowing night moon + halo
        '<circle cx="718" cy="88" r="88" fill="url(#moonGlow)"><animate attributeName="r" values="82;94;82" dur="6s" repeatCount="indefinite"/></circle>',
        '<circle cx="718" cy="88" r="36" fill="#e8ecff" opacity="0.90"/>',
        '<circle cx="705" cy="80" r="6" fill="#cfd6f2" opacity="0.35"/>',
        '<circle cx="732" cy="98" r="4" fill="#cfd6f2" opacity="0.30"/>',
        # Distant Mt. Fuji midnight silhouette with subtle purple rim light
        '<path d="M472 224 Q568 164 612 108 Q628 98 644 108 Q688 164 786 224 Z" fill="url(#fujiNight)"/>',
        '<path d="M598 128 Q612 108 628 103 Q644 108 658 128 Q640 120 628 131 Q616 120 598 128 Z" fill="#9ea8d6" opacity="0.55"/>',
        # Iconic Tokyo Tower silhouette glowing softly amber/red on right horizon
        '<g transform="translate(792, 62)" opacity="0.72">',
        '  <path d="M18 0 L19.5 34 L25 78 L34 128 L26 128 L18 92 L10 128 L2 128 L11 78 L16.5 34 Z" fill="#ff5f6d" opacity="0.65"/>',
        '  <rect x="9" y="58" width="18" height="4" rx="1" fill="#ffd580"/>',
        '  <rect x="13" y="34" width="10" height="3" rx="1" fill="#ffd580"/>',
        '  <circle cx="18" cy="1" r="2.4" fill="#ff4d6d"><animate attributeName="opacity" values="1;0.15;1" dur="1.6s" repeatCount="indefinite"/></circle>',
        '</g>',
        # Subtle glowing city header
        '<g transform="translate(26, 22)">'
        '<polygon points="9,1 17,5.5 9,10 1,5.5" fill="#7dcfff"/>'
        '<polygon points="1,5.5 9,10 9,18 1,13.5" fill="#7aa2f7"/>'
        '<polygon points="17,5.5 9,10 9,18 17,13.5" fill="#bb9af7"/>'
        '</g>',
        '<text x="52" y="36" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="16" font-weight="700" fill="#e0e8ff">Tokyo Night City • 3D Contributions</text>',
        f'<text x="342" y="36" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="12" font-weight="500" fill="#9aa5ce">•  {total} in the last year</text>',
        '<rect x="752" y="18" width="122" height="26" rx="13" fill="#24283b" fill-opacity="0.88" stroke="#7dcfff" stroke-opacity="0.55" stroke-width="1"/>',
        '<text x="813" y="35" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11" font-weight="600" fill="#7dcfff">Live 3D Skyline</text>',
    ]

    # Floating city drop shadow (pulsing softly with neon aura)
    sh_p = [pt(-0.6, -0.6, -24), pt(num_w + 0.1, -0.6, -24), pt(num_w + 0.1, num_d + 0.1, -24), pt(-0.6, num_d + 0.1, -24)]
    parts.append('<g opacity="0.32">')
    parts.append(poly(sh_p, "#06070d"))
    parts.append('<animate attributeName="opacity" values="0.26;0.40;0.26" dur="5s" repeatCount="indefinite"/>')
    parts.append('</g>')

    # Hovering 3D city island
    parts.append('<g>')
    parts.append('<animateTransform attributeName="transform" type="translate" values="0,0; 0,-3.5; 0,0" dur="5.5s" repeatCount="indefinite"/>')

    pad = 0.35
    slab_d = 17.0
    t0 = pt(-pad, -pad, 0)
    t1 = pt(num_w - 0.1 + pad, -pad, 0)
    t2 = pt(num_w - 0.1 + pad, num_d - 0.1 + pad, 0)
    t3 = pt(-pad, num_d - 0.1 + pad, 0)
    b1 = pt(num_w - 0.1 + pad, -pad, -slab_d)
    b2 = pt(num_w - 0.1 + pad, num_d - 0.1 + pad, -slab_d)
    b3 = pt(-pad, num_d - 0.1 + pad, -slab_d)

    parts.append(poly([t0, t1, t2, t3], "#1d2033", "#323759", 0.9))
    parts.append(poly([t3, t2, b2, b3], "#141726", "#292e4a", 0.8))
    parts.append(poly([t2, t1, b1, b2], "#0e101c", "#22263d", 0.8))
    # Glowing neon rim line along front edges of floating city platform
    parts.append(f'<line x1="{t3[0]:.1f}" y1="{t3[1]:.1f}" x2="{t2[0]:.1f}" y2="{t2[1]:.1f}" stroke="url(#neonEdge)" stroke-width="1.8" opacity="0.85"/>')
    parts.append(f'<line x1="{t2[0]:.1f}" y1="{t2[1]:.1f}" x2="{t1[0]:.1f}" y2="{t1[1]:.1f}" stroke="url(#neonEdge)" stroke-width="1.4" opacity="0.68"/>')

    # Render every contribution day as a real 3D Tokyo skyscraper tower with lit windows!
    gap = 0.11
    span = 1.0 - 2 * gap
    for w_idx, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        for d_idx, day in enumerate(days):
            cnt = day.get("contributionCount", 0)
            lvl = level_for_count(cnt, max_count)
            top_c, left_c, right_c, trim_c = TOWER_3D[lvl]

            w0 = w_idx + gap
            d0 = d_idx + gap
            w1 = w0 + span
            d1 = d0 + span

            if cnt == 0:
                h = 2.4
            else:
                # Taller dramatic skyline heights!
                h = 15.0 + (cnt / max_count) * 76.0

            p0, p1, p2, p3 = pt(w0, d0, 0), pt(w1, d0, 0), pt(w1, d1, 0), pt(w0, d1, 0)
            q0, q1, q2, q3 = pt(w0, d0, h), pt(w1, d0, h), pt(w1, d1, h), pt(w0, d1, h)
            tip = f'{day["date"]}: {cnt} contribution{"s" if cnt != 1 else ""}'

            b_parts = [f'<g><title>{escape_xml(tip)}</title>']
            b_parts.append(poly([p3, p2, q2, q3], left_c))
            b_parts.append(poly([p2, p1, q1, q2], right_c))
            b_parts.append(poly([q0, q1, q2, q3], top_c, trim_c, 0.55 if lvl > 0 else 0.0))

            # Add lit isometric skyscraper WINDOWS on BOTH visible vertical faces!
            if cnt > 0:
                floors = max(2, int(h / 7.2))
                for fl in range(floors):
                    z_bot = 3.2 + fl * ((h - 6.0) / max(1, floors))
                    z_top = z_bot + 2.6
                    # Left facade: 2 columns of tiny isometric windows
                    for cw in (0.18, 0.58):
                        if rng.random() < 0.78:
                            wc = rng.choice(WINDOW_COLORS)
                            wa = pt(w0 + cw * span, d1, z_bot)
                            wb = pt(w0 + (cw + 0.24) * span, d1, z_bot)
                            wc_p = pt(w0 + (cw + 0.24) * span, d1, z_top)
                            wd = pt(w0 + cw * span, d1, z_top)
                            b_parts.append(poly([wa, wb, wc_p, wd], wc))
                    # Right facade: 2 columns of tiny isometric windows (slightly dimmer shadow side)
                    for cd in (0.18, 0.58):
                        if rng.random() < 0.65:
                            wc = rng.choice(["#ffd580", "#7dcfff", "#bb9af7", "#a9b1d6"])
                            wa = pt(w1, d0 + cd * span, z_bot)
                            wb = pt(w1, d0 + (cd + 0.24) * span, z_bot)
                            wc_p = pt(w1, d0 + (cd + 0.24) * span, z_top)
                            wd = pt(w1, d0 + cd * span, z_top)
                            b_parts.append(poly([wa, wb, wc_p, wd], wc))

                # Glowing rooftop beacon / antenna spire on tallest towers (Level 3 & 4)
                if lvl >= 3:
                    rc = pt((w0 + w1) / 2, (d0 + d1) / 2, h)
                    rt = (rc[0], rc[1] - (10 if lvl == 4 else 6))
                    b_parts.append(f'<line x1="{rc[0]:.1f}" y1="{rc[1]:.1f}" x2="{rt[0]:.1f}" y2="{rt[1]:.1f}" stroke="#c0caf5" stroke-width="0.9"/>')
                    b_del = round(rng.uniform(0.0, 2.0), 1)
                    beacon_c = "#ff4d6d" if lvl == 4 else "#7dcfff"
                    b_parts.append(
                        f'<circle cx="{rt[0]:.1f}" cy="{rt[1]:.1f}" r="1.7" fill="{beacon_c}">'
                        f'<animate attributeName="opacity" values="1;0.15;1" dur="1.7s" begin="{b_del}s" repeatCount="indefinite"/>'
                        f'</circle>'
                    )

            b_parts.append('</g>')
            parts.append("".join(b_parts))

    parts.append('</g>')  # End hovering city

    # Bottom-left Tokyo motto & bottom-right legend
    parts.append('<text x="28" y="392" font-family="Hiragino Mincho ProN, Yu Mincho, Georgia, serif" font-size="12" fill="#9aa5ce">東京の夜 • Tokyo Night City</text>')
    parts.append('<text x="720" y="392" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#7c87a6">Less</text>')
    lx = 750.0
    for c in PALETTE:
        parts.append(f'<rect x="{lx:.1f}" y="383" width="11" height="11" rx="2.6" fill="{c}"/>')
        lx += 14.5
    parts.append(f'<text x="{lx + 4:.1f}" y="392" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#7c87a6">More</text>')

    parts.append('</g>')
    parts.append(f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="20" fill="none" stroke="#414868" stroke-width="1.3"/>')
    parts.append("</svg>")
    return "\n".join(parts)


def render_tech_stack_svg() -> str:
    width, height = 900, 112
    row1 = ["C++", "Python", "Java", "JavaScript", "TypeScript"]
    row2 = ["Embedded Systems", "IoT", "Machine Learning", "Web Development"]

    def pill_width(label: str) -> float:
        return max(56.0, len(label) * 7.8 + 30.0)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Tech Stack">',
        '<text x="24" y="24" font-family="Courier New, monospace" font-size="15" font-weight="700" fill="#7dcfff">&lt;/&gt;</text>',
        '<text x="60" y="24" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="15.5" font-weight="700" fill="#e0e8ff">Tech Stack</text>',
        '<line x1="150" y1="19" x2="876" y2="19" stroke="#323750" stroke-width="1"/>',
    ]
    colors = ["#7dcfff", "#bb9af7", "#f7768e", "#7aa2f7", "#e0af68"]
    ci = 0
    for r_idx, row in enumerate([row1, row2]):
        y = 38 + r_idx * 36
        x = 24.0
        for label in row:
            pw = pill_width(label)
            ac = colors[ci % len(colors)]
            ci += 1
            parts.append(
                f'<rect x="{x:.1f}" y="{y}" width="{pw:.1f}" height="28" rx="14" fill="#1a1b26" stroke="{ac}" stroke-opacity="0.55" stroke-width="1.2"/>'
            )
            parts.append(
                f'<text x="{x + pw / 2:.1f}" y="{y + 18}" text-anchor="middle" '
                f'font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="12" font-weight="600" fill="#dce4ff">{escape_xml(label)}</text>'
            )
            x += pw + 10.0
    parts.append("</svg>")
    return "\n".join(parts)


def render_footer_svg() -> str:
    width, height = 900, 72
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Footer">
  <rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="#16161e" stroke="#323750" stroke-width="1"/>
  <path d="M0 54 Q220 42 450 56 T900 48 L900 72 L0 72 Z" fill="#1f2335" opacity="0.85"/>
  <g transform="translate(808, 12)" fill="#f7768e" opacity="0.55">
    <path d="M0 8 Q30 2 60 8 L58 12 Q30 7 2 12 Z"/>
    <rect x="8" y="16" width="44" height="3.5" rx="1"/>
    <rect x="13" y="10" width="5" height="38"/>
    <rect x="42" y="10" width="5" height="38"/>
    <rect x="28" y="11" width="4" height="6"/>
  </g>
  <text x="450" y="34" text-anchor="middle" font-family="Hiragino Mincho ProN, Yu Mincho, Georgia, serif" font-size="15" letter-spacing="4" fill="#c0caf5">一歩ずつ</text>
  <text x="450" y="52" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11" letter-spacing="1.2" fill="#7dcfff">One step at a time</text>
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
    with open(os.path.join(OUT_DIR, "tokyo-stats.svg"), "w", encoding="utf-8") as f:
        f.write(render_stats_svg(repos, stars, forks, followers, following))
    with open(os.path.join(OUT_DIR, "tokyo-contributions.svg"), "w", encoding="utf-8") as f:
        f.write(render_contributions_svg(calendar))
    with open(os.path.join(OUT_DIR, "tokyo-city-3d.svg"), "w", encoding="utf-8") as f:
        f.write(render_contributions_3d_svg(calendar))
    with open(os.path.join(OUT_DIR, "tokyo-tech-stack.svg"), "w", encoding="utf-8") as f:
        f.write(render_tech_stack_svg())
    with open(os.path.join(OUT_DIR, "tokyo-footer.svg"), "w", encoding="utf-8") as f:
        f.write(render_footer_svg())
    print(
        f"Generated Tokyo Night SVGs in {OUT_DIR}: repos={repos}, stars={stars}, "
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

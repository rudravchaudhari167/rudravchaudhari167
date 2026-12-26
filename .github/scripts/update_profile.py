#!/usr/bin/env python3
"""Generate sakura-themed 2D & animated 3D GitHub profile SVGs from real GitHub data."""

import base64
import datetime
import json
import math
import os
import re
import sys
import urllib.request

USERNAME = os.environ.get("GH_USERNAME", "rudravchaudhari167")
OUT_DIR = os.environ.get("OUT_DIR", "assets")

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    bio
    location
    websiteUrl
    company
    pinnedItems(first: 4, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          description
          primaryLanguage { name }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        description
        isFork
        isArchived
        pushedAt
        stargazerCount
        forkCount
        primaryLanguage { name }
        languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name }
          }
        }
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

# Friendly fallback descriptions only used when a GitHub repo has no description set yet
KNOWN_DESCRIPTIONS = {
    "Examia": "Graph-coloring exam scheduler",
    "FROST": "Interactive winter web exp.",
    "Java_DSA": "Data structures & algorithms",
    "FreeCanvas": "Creative TypeScript canvas app",
    "Memoir-": "Personal memoir web app",
    "ExpensesTracker": "Expense tracking web app",
}

SKIP_MARKUP_LANGS = {"HTML", "CSS", "SCSS", "Less", "Shell", "Makefile", "PLpgSQL", "Procfile"}

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Exact sakura blush -> rose -> crimson palette matching the mockup
PALETTE = ["#f2e7e5", "#f6cbd1", "#ee97a4", "#e16379", "#c73a52"]

# 3D isometric face colors (top sunlit, left rose, right crimson shadow)
PALETTE_3D = [
    ("#f5ebe8", "#e8d8d5", "#d9c5c2"),  # 0 contributions (base tile)
    ("#fcdce0", "#f4bcc4", "#e49ea9"),  # level 1
    ("#f7aeb9", "#ec8595", "#d56779"),  # level 2
    ("#ef7f92", "#dc586f", "#bc3f56"),  # level 3
    ("#dc526a", "#c03750", "#962439"),  # level 4 (peak)
]


def fetch_github_data(token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "sakura-profile-updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_level_thresholds(counts: list) -> tuple:
    """Compute GitHub-style non-zero quartile thresholds so a single outlier day never washes out the heatmap."""
    nz = sorted(c for c in counts if c > 0)
    if not nz:
        return (1, 2, 3)
    if nz[-1] <= 4:
        return (1, 2, 3)
    n = len(nz)
    t1 = nz[int(n * 0.25)]
    t2 = max(t1 + 1, nz[int(n * 0.50)])
    t3 = max(t2 + 1, nz[int(n * 0.75)])
    return (t1, t2, t3)


def level_for_count(count: int, thresholds: tuple) -> int:
    if count <= 0:
        return 0
    t1, t2, t3 = thresholds
    if count <= t1:
        return 1
    if count <= t2:
        return 2
    if count <= t3:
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


def sakura_petal_group(petals: list) -> str:
    """Create drifting, rotating parallax sakura petals via pure SMIL."""
    out = []
    for (x0, y0, x1, y1, rx, ry, dur, delay, fill, op) in petals:
        out.append(
            f'<g opacity="{op}">'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="{x0},{y0}; {(x0+x1)/2:.1f},{(y0+y1)/2+16:.1f}; {x1},{y1}" '
            f'dur="{dur}s" begin="{delay}s" repeatCount="indefinite"/>'
            f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="{fill}">'
            f'<animateTransform attributeName="transform" type="rotate" '
            f'from="0" to="360" dur="{dur*0.7:.1f}s" begin="{delay}s" repeatCount="indefinite"/>'
            f'</ellipse></g>'
        )
    return "\n".join(out)


def render_stats_svg(repos: int, stars: int, forks: int, followers: int, following: int) -> str:
    icons = [
        '<path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h11A1.5 1.5 0 0 1 18 5.5v11a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 16.5v-11Z" stroke="#2d2226" stroke-width="1.5" fill="none"/><path d="M4 8.5h14M8.5 8.5v9.5" stroke="#2d2226" stroke-width="1.5"/>',
        '<path d="M11 3.5l2.3 4.66 5.15.75-3.72 3.63.88 5.12L11 15.24l-4.61 2.42.88-5.12-3.72-3.63 5.15-.75L11 3.5Z" stroke="#2d2226" stroke-width="1.5" stroke-linejoin="round" fill="none"/>',
        '<circle cx="7" cy="5.5" r="2" stroke="#2d2226" stroke-width="1.5" fill="none"/><circle cx="15" cy="5.5" r="2" stroke="#2d2226" stroke-width="1.5" fill="none"/><circle cx="11" cy="16.5" r="2" stroke="#2d2226" stroke-width="1.5" fill="none"/><path d="M7 7.5v2a3 3 0 0 0 3 3h2a3 3 0 0 0 3-3v-2M11 12.5v2" stroke="#2d2226" stroke-width="1.5" stroke-linecap="round"/>',
        '<circle cx="9" cy="7.5" r="2.6" stroke="#2d2226" stroke-width="1.5" fill="none"/><path d="M4 17.2c0-2.6 2.2-4.4 5-4.4s5 1.8 5 4.4" stroke="#2d2226" stroke-width="1.5" stroke-linecap="round" fill="none"/><circle cx="15.5" cy="8.2" r="2" stroke="#2d2226" stroke-width="1.3" fill="none"/><path d="M16 12.9c1.9.3 3.2 1.7 3.2 3.6" stroke="#2d2226" stroke-width="1.3" stroke-linecap="round" fill="none"/>',
        '<circle cx="14.5" cy="7.5" r="2.5" stroke="#2d2226" stroke-width="1.5" fill="none"/><path d="M10.5 17c0-2.4 1.8-4 4-4s4 1.6 4 4M3.5 11h6m0 0l-2.3-2.3M9.5 11l-2.3 2.3" stroke="#2d2226" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
    ]
    items = [
        (repos, "Repositories"),
        (stars, "Stars"),
        (forks, "Forks"),
        (followers, "Followers"),
        (following, "Following"),
    ]
    width = 900
    height = 86
    seg = width / 5.0
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="GitHub Stats">',
        '<rect x="1" y="1" width="898" height="84" rx="18" fill="#fbf4f2" stroke="#e2d1ce" stroke-width="1.4"/>',
        '<ellipse cx="86" cy="18" rx="6" ry="3" transform="rotate(-25 86 18)" fill="#f4b5bf" opacity="0.38"/>',
        '<ellipse cx="788" cy="68" rx="5" ry="2.6" transform="rotate(20 788 68)" fill="#f4b5bf" opacity="0.38"/>',
        '<ellipse cx="445" cy="72" rx="4.5" ry="2.3" transform="rotate(-15 445 72)" fill="#f4b5bf" opacity="0.32"/>',
    ]
    for idx, ((value, label), icon) in enumerate(zip(items, icons)):
        x0 = idx * seg
        if idx > 0:
            parts.append(f'<line x1="{x0:.1f}" y1="18" x2="{x0:.1f}" y2="68" stroke="#dfcfcc" stroke-width="1.2"/>')
        ix = x0 + 34
        tx = x0 + 68
        parts.append(f'<g transform="translate({ix:.1f}, 31)">{icon}</g>')
        parts.append(
            f'<text x="{tx:.1f}" y="42" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" '
            f'font-size="20" font-weight="700" fill="#231a1d">{escape_xml(value)}</text>'
        )
        parts.append(
            f'<text x="{tx:.1f}" y="60" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" '
            f'font-size="12" font-weight="500" fill="#6b565c">{escape_xml(label)}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def render_contributions_svg(calendar: dict) -> str:
    weeks = calendar.get("weeks", [])
    total = calendar.get("totalContributions", 0)
    all_counts = [
        d.get("contributionCount", 0)
        for w in weeks
        for d in w.get("contributionDays", [])
    ]
    thresholds = compute_level_thresholds(all_counts)

    width = 900
    height = 212
    cell = 12
    gap = 3.2
    step = cell + gap
    grid_w = len(weeks) * step - gap
    grid_x = (width - grid_w) / 2.0 + 18
    grid_y = 66

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Contributions">',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="18" fill="#fbf4f2" stroke="#e2d1ce" stroke-width="1.4"/>',
        '<g transform="translate(26, 20)">'
        '<rect x="0" y="9" width="4" height="9" rx="1" fill="none" stroke="#2d2226" stroke-width="1.4"/>'
        '<rect x="6" y="4" width="4" height="14" rx="1" fill="none" stroke="#2d2226" stroke-width="1.4"/>'
        '<rect x="12" y="7" width="4" height="11" rx="1" fill="none" stroke="#2d2226" stroke-width="1.4"/>'
        '</g>',
        '<text x="50" y="34" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="16" font-weight="700" fill="#231a1d">Contributions</text>',
        f'<text x="165" y="34" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="12" font-weight="500" fill="#7c636a">•  {total} in the last year</text>',
        '<rect x="786" y="17" width="88" height="26" rx="13" fill="#f3e6e4" stroke="#dfcfcc" stroke-width="1"/>',
        '<text x="830" y="34" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11.5" font-weight="600" fill="#3a2c30">Last year</text>',
    ]

    for row_idx, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        ly = grid_y + row_idx * step + cell - 2
        parts.append(
            f'<text x="{grid_x - 10:.1f}" y="{ly:.1f}" text-anchor="end" '
            f'font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6b565c">{label}</text>'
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
                    f'font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6b565c">{MONTH_NAMES[dt.month - 1]}</text>'
                )
                last_label_x = mx
            last_month = dt.month

    for w_idx, week in enumerate(weeks):
        x = grid_x + w_idx * step
        for d_idx, day in enumerate(week.get("contributionDays", [])):
            cnt = day.get("contributionCount", 0)
            fill = PALETTE[level_for_count(cnt, thresholds)]
            y = grid_y + d_idx * step
            tip = f'{day["date"]}: {cnt} contribution{"s" if cnt != 1 else ""}'
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.8" fill="{fill}">'
                f'<title>{escape_xml(tip)}</title></rect>'
            )

    lx = grid_x + grid_w - 132
    ly = grid_y + 7 * step + 10
    parts.append(
        f'<text x="{lx:.1f}" y="{ly + 9:.1f}" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6b565c">Less</text>'
    )
    sx = lx + 30
    for c in PALETTE:
        parts.append(f'<rect x="{sx:.1f}" y="{ly:.1f}" width="11" height="11" rx="2.6" fill="{c}"/>')
        sx += 14.5
    parts.append(
        f'<text x="{sx + 4:.1f}" y="{ly + 9:.1f}" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6b565c">More</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def render_contributions_3d_svg(calendar: dict) -> str:
    """True animated 3D isometric contribution island with cascading wave & drifting sakura petals."""
    weeks = calendar.get("weeks", [])
    total = calendar.get("totalContributions", 0)
    num_w = len(weeks)
    num_d = 7
    all_counts = [
        d.get("contributionCount", 0)
        for w in weeks
        for d in w.get("contributionDays", [])
    ]
    max_count = max(all_counts) if all_counts else 1
    thresholds = compute_level_thresholds(all_counts)

    width = 900
    height = 390

    # Scenic isometric basis vectors (exact bounding-box centering inside 900x390)
    wx, wy = 12.2, 2.7
    dx, dy = -12.0, 7.1

    min_rel_x = (num_d - 1) * dx
    max_rel_x = (num_w - 1) * wx
    ox = (width - (min_rel_x + max_rel_x)) / 2.0
    oy = 136.0

    def pt(w: float, d: float, z: float = 0.0) -> tuple:
        return (ox + w * wx + d * dx, oy + w * wy + d * dy - z)

    def fmt(p: tuple) -> str:
        return f"{p[0]:.1f},{p[1]:.1f}"

    def poly(points: list, fill: str, stroke: str = "none", sw: float = 0.0) -> str:
        pts = " ".join(fmt(p) for p in points)
        st = f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"' if stroke != "none" else ""
        return f'<polygon points="{pts}" fill="{fill}"{st}/>'

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="3D Animated Contributions">',
        '<defs>',
        '  <linearGradient id="sky3d" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#fdf4f2"/>',
        '    <stop offset="65%" stop-color="#f9eae7"/>',
        '    <stop offset="100%" stop-color="#f5e2df"/>',
        '  </linearGradient>',
        '  <radialGradient id="sunGlow" cx="50%" cy="50%" r="50%">',
        '    <stop offset="0%" stop-color="#e84a5f" stop-opacity="0.34"/>',
        '    <stop offset="65%" stop-color="#f28494" stop-opacity="0.12"/>',
        '    <stop offset="100%" stop-color="#f9eae7" stop-opacity="0"/>',
        '  </radialGradient>',
        '  <linearGradient id="fujiGrad" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#ffffff" stop-opacity="0.72"/>',
        '    <stop offset="38%" stop-color="#d9cfd3" stop-opacity="0.45"/>',
        '    <stop offset="100%" stop-color="#f5e2df" stop-opacity="0.0"/>',
        '  </linearGradient>',
        '  <clipPath id="cardClip3d">',
        f'    <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="20"/>',
        '  </clipPath>',
        '</defs>',
        '<g clip-path="url(#cardClip3d)">',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="20" fill="url(#sky3d)"/>',
        # Pulsing crimson rising sun + halo
        '<circle cx="718" cy="96" r="88" fill="url(#sunGlow)">',
        '  <animate attributeName="r" values="82;96;82" dur="6s" repeatCount="indefinite"/>',
        '</circle>',
        '<circle cx="718" cy="96" r="46" fill="#df4b5c" opacity="0.86">',
        '  <animate attributeName="opacity" values="0.82;0.92;0.82" dur="5s" repeatCount="indefinite"/>',
        '</circle>',
        # Soft distant Mt. Fuji silhouette
        '<path d="M510 210 Q598 158 636 106 Q652 98 666 106 Q706 158 796 210 Z" fill="url(#fujiGrad)"/>',
        '<path d="M622 126 Q636 106 651 102 Q666 106 680 126 Q664 119 656 130 Q646 118 636 128 Z" fill="#ffffff" opacity="0.72"/>',
        # Drifting distant birds
        '<g stroke="#4c3a40" stroke-width="1.3" fill="none" opacity="0.45" stroke-linecap="round">',
        '  <animateTransform attributeName="transform" type="translate" values="-20,0; 60,-8; -20,0" dur="18s" repeatCount="indefinite"/>',
        '  <path d="M540 82 q6 -6 12 0 q6 -6 12 0"/>',
        '  <path d="M578 64 q5 -5 10 0 q5 -5 10 0"/>',
        '  <path d="M518 102 q4 -4 8 0 q4 -4 8 0"/>',
        '</g>',
        # Background drifting sakura petals
        sakura_petal_group([
            (-30, 58, 930, 142, 4.5, 2.1, 16, 0, "#f2b2be", 0.52),
            (-20, 110, 920, 220, 5.2, 2.4, 21, 4, "#e894a3", 0.45),
            (-35, 36, 935, 92, 3.8, 1.8, 19, 8, "#f6c9d1", 0.55),
        ]),
        # Header badge
        '<g transform="translate(26, 22)">'
        '<polygon points="9,1 17,5.5 9,10 1,5.5" fill="#e16379"/>'
        '<polygon points="1,5.5 9,10 9,18 1,13.5" fill="#c73a52"/>'
        '<polygon points="17,5.5 9,10 9,18 17,13.5" fill="#962439"/>'
        '</g>',
        '<text x="52" y="36" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="16" font-weight="700" fill="#231a1d">3D Contributions</text>',
        f'<text x="192" y="36" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="12" font-weight="500" fill="#7c636a">•  {total} in the last year</text>',
        '<rect x="760" y="18" width="114" height="26" rx="13" fill="#fff7f5" fill-opacity="0.88" stroke="#dfc8c4" stroke-width="1"/>',
        '<text x="817" y="35" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11" font-weight="600" fill="#3a2c30">Live Isometric</text>',
    ]

    # Floating island drop shadow (pulsing softly)
    sh_p = [pt(-0.6, -0.6, -24), pt(num_w + 0.1, -0.6, -24), pt(num_w + 0.1, num_d + 0.1, -24), pt(-0.6, num_d + 0.1, -24)]
    parts.append('<g opacity="0.20">')
    parts.append(poly(sh_p, "#7a4c57"))
    parts.append('<animate attributeName="opacity" values="0.16;0.24;0.16" dur="5s" repeatCount="indefinite"/>')
    parts.append('</g>')

    # Entire floating island hovers very gently up and down in 3D space
    parts.append('<g>')
    parts.append('<animateTransform attributeName="transform" type="translate" values="0,0; 0,-4.5; 0,0" dur="5s" repeatCount="indefinite"/>')

    # Floating slab base (3D platform)
    pad = 0.35
    slab_d = 15.0
    t0 = pt(-pad, -pad, 0)
    t1 = pt(num_w - 0.1 + pad, -pad, 0)
    t2 = pt(num_w - 0.1 + pad, num_d - 0.1 + pad, 0)
    t3 = pt(-pad, num_d - 0.1 + pad, 0)
    b1 = pt(num_w - 0.1 + pad, -pad, -slab_d)
    b2 = pt(num_w - 0.1 + pad, num_d - 0.1 + pad, -slab_d)
    b3 = pt(-pad, num_d - 0.1 + pad, -slab_d)

    parts.append(poly([t0, t1, t2, t3], "#fcf6f4", "#e3d1ce", 0.9))   # Top platform
    parts.append(poly([t3, t2, b2, b3], "#e6d2cf", "#d7bfbc", 0.8))   # Front-left face
    parts.append(poly([t2, t1, b1, b2], "#d1b5b2", "#c4a7a4", 0.8))   # Front-right face

    # 3D Contribution bars in exact painter's order
    gap = 0.12
    bar_span = 1.0 - 2 * gap
    for w_idx, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        for d_idx, day in enumerate(days):
            cnt = day.get("contributionCount", 0)
            lvl = level_for_count(cnt, thresholds)
            top_c, left_c, right_c = PALETTE_3D[lvl]
            if cnt == 0:
                h = 2.6
            else:
                h = 8.0 + ((cnt / max_count) ** 0.48) * 60.0

            w0 = w_idx + gap
            d0 = d_idx + gap
            w1 = w0 + bar_span
            d1 = d0 + bar_span

            # Bottom corners
            p0 = pt(w0, d0, 0)
            p1 = pt(w1, d0, 0)
            p2 = pt(w1, d1, 0)
            p3 = pt(w0, d1, 0)
            # Top corners
            q0 = pt(w0, d0, h)
            q1 = pt(w1, d0, h)
            q2 = pt(w1, d1, h)
            q3 = pt(w0, d1, h)

            tip = f'{day["date"]}: {cnt} contribution{"s" if cnt != 1 else ""}'
            if cnt > 0:
                # Subtle cascading 3D breathing wave on active contribution towers
                delay = round((w_idx * 0.08 + d_idx * 0.14) % 4.0, 2)
                amp = round(1.8 + lvl * 1.15, 2)
                parts.append(
                    f'<g><title>{escape_xml(tip)}</title>'
                    f'{poly([p3, p2, q2, q3], left_c)}'
                    f'{poly([p2, p1, q1, q2], right_c)}'
                    f'{poly([q0, q1, q2, q3], top_c)}'
                    f'<animateTransform attributeName="transform" type="translate" '
                    f'values="0,0; 0,-{amp}; 0,0" dur="4s" begin="{delay}s" repeatCount="indefinite"/>'
                    f'</g>'
                )
            else:
                parts.append(
                    f'<g><title>{escape_xml(tip)}</title>'
                    f'{poly([p3, p2, q2, q3], left_c)}'
                    f'{poly([p2, p1, q1, q2], right_c)}'
                    f'{poly([q0, q1, q2, q3], top_c)}'
                    f'</g>'
                )

    parts.append('</g>')  # End hovering island

    # Foreground tumbling sakura petals (parallax depth)
    parts.append(
        sakura_petal_group([
            (-40, 140, 940, 290, 6.2, 2.8, 12, 1.5, "#f4a8b6", 0.72),
            (-40, 220, 940, 360, 5.5, 2.5, 14, 5.2, "#ed8ea0", 0.65),
            (-30, 80, 940, 210, 4.8, 2.2, 10, 3.0, "#f7c1cb", 0.75),
            (-50, 290, 940, 370, 6.8, 3.1, 15, 7.5, "#f19dae", 0.58),
        ])
    )

    # Bottom-right legend
    parts.append('<text x="720" y="368" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6b565c">Less</text>')
    lx = 750.0
    for c in PALETTE:
        parts.append(f'<rect x="{lx:.1f}" y="359" width="11" height="11" rx="2.6" fill="{c}"/>')
        lx += 14.5
    parts.append(f'<text x="{lx + 4:.1f}" y="368" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6b565c">More</text>')

    # Subtle bottom-left motto
    parts.append('<text x="28" y="368" font-family="Hiragino Mincho ProN, Yu Mincho, Georgia, serif" font-size="12" fill="#7c5f68">一歩ずつ • One step at a time</text>')

    parts.append('</g>')  # End clipPath
    parts.append(f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="20" fill="none" stroke="#e2d1ce" stroke-width="1.4"/>')
    parts.append("</svg>")
    return "\n".join(parts)


def render_sakura_3d_crystal_svg(total_contribs: int, repos: int) -> str:
    """True perspective-projected rotating 3D octahedron crystal + orbiting rings in pure SMIL."""
    width = 900
    height = 196
    cx, cy = 152.0, 98.0
    frames = 24
    dur = 8.0

    # Octahedron vertices (classic crisp 3D gem)
    base_verts = [
        (0.0, -1.25, 0.0),   # 0 top
        (0.92, 0.0, 0.0),    # 1 +X
        (0.0, 0.0, 0.92),    # 2 +Z
        (-0.92, 0.0, 0.0),   # 3 -X
        (0.0, 0.0, -0.92),   # 4 -Z
        (0.0, 1.25, 0.0),    # 5 bottom
    ]
    faces = [
        (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
        (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4),
    ]
    face_rgb = [
        (246, 179, 192), (239, 148, 165), (229, 114, 136), (242, 162, 177),
        (214, 92, 116), (199, 68, 93), (178, 52, 77), (224, 108, 130),
    ]

    def rot(v, ay, ax):
        x, y, z = v
        # Y rotation
        x1 = x * math.cos(ay) + z * math.sin(ay)
        z1 = -x * math.sin(ay) + z * math.cos(ay)
        # X tilt
        y2 = y * math.cos(ax) - z1 * math.sin(ax)
        z2 = y * math.sin(ax) + z1 * math.cos(ax)
        return (x1, y2, z2)

    def proj(v, scale=54.0, dist=4.2):
        x, y, z = v
        f = dist / (dist - z)
        return (cx + x * scale * f, cy + y * scale * f, z)

    # Pre-compute keyframe strings for each face (points + fill opacity for clean depth illusion)
    face_pts_frames = [[] for _ in faces]
    face_op_frames = [[] for _ in faces]
    ring_orb_x, ring_orb_y, ring_orb_r = [], [], []
    ring2_orb_x, ring2_orb_y = [], []

    for fi in range(frames + 1):
        t = fi / frames
        ay = t * 2.0 * math.pi
        ax = 0.42 + 0.16 * math.sin(t * 2.0 * math.pi)
        rv = [rot(v, ay, ax) for v in base_verts]
        pv = [proj(v) for v in rv]

        for idx, (a, b, c) in enumerate(faces):
            pts = f"{pv[a][0]:.1f},{pv[a][1]:.1f} {pv[b][0]:.1f},{pv[b][1]:.1f} {pv[c][0]:.1f},{pv[c][1]:.1f}"
            face_pts_frames[idx].append(pts)
            # Compute face normal Z for smooth front/back opacity shading
            ux, uy, uz = rv[b][0] - rv[a][0], rv[b][1] - rv[a][1], rv[b][2] - rv[a][2]
            vx, vy, vz = rv[c][0] - rv[a][0], rv[c][1] - rv[a][1], rv[c][2] - rv[a][2]
            nz = ux * vy - uy * vx
            op = 0.88 if nz > 0 else 0.14
            face_op_frames[idx].append(f"{op:.2f}")

        # Orbiting 3D pearl 1
        oa = t * 2.0 * math.pi
        ov1 = rot((1.42 * math.cos(oa), 0.22 * math.sin(oa), 1.42 * math.sin(oa)), 0.0, 0.35)
        p1 = proj(ov1, scale=54.0, dist=4.2)
        ring_orb_x.append(f"{p1[0]:.1f}")
        ring_orb_y.append(f"{p1[1]:.1f}")
        ring_orb_r.append(f"{3.2 + (ov1[2] + 1.5) * 1.1:.1f}")

        # Orbiting 3D pearl 2
        oa2 = t * 2.0 * math.pi + math.pi
        ov2 = rot((1.15 * math.cos(oa2), 0.65 * math.sin(oa2), 1.15 * math.sin(oa2)), 0.5, -0.45)
        p2 = proj(ov2, scale=54.0, dist=4.2)
        ring2_orb_x.append(f"{p2[0]:.1f}")
        ring2_orb_y.append(f"{p2[1]:.1f}")

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="3D Sakura Crystal">',
        '<defs>',
        '  <radialGradient id="gemGlow" cx="50%" cy="50%" r="50%">',
        '    <stop offset="0%" stop-color="#f2889b" stop-opacity="0.34"/>',
        '    <stop offset="100%" stop-color="#fbf4f2" stop-opacity="0"/>',
        '  </radialGradient>',
        '</defs>',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="18" fill="#fbf4f2" stroke="#e2d1ce" stroke-width="1.4"/>',
        # Soft radial halo behind 3D gem
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="80" fill="url(#gemGlow)">',
        '  <animate attributeName="r" values="72;84;72" dur="4s" repeatCount="indefinite"/>',
        '</circle>',
        # Perspective elliptic orbit rings
        f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="82" ry="25" transform="rotate(-14 {cx:.1f} {cy:.1f})" fill="none" stroke="#e0a9b4" stroke-width="1.1" stroke-dasharray="4,4"/>',
        f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="68" ry="21" transform="rotate(22 {cx:.1f} {cy:.1f})" fill="none" stroke="#e8bfc7" stroke-width="0.9"/>',
        # Ground reflection shadow under gem
        f'<ellipse cx="{cx:.1f}" cy="172" rx="34" ry="7" fill="#b87e89" opacity="0.22">',
        '  <animate attributeName="rx" values="30;38;30" dur="3.6s" repeatCount="indefinite"/>',
        '</ellipse>',
        # Floating 3D rotating octahedron
        '<g>',
        '  <animateTransform attributeName="transform" type="translate" values="0,-3; 0,4; 0,-3" dur="3.6s" repeatCount="indefinite"/>',
    ]

    for idx, (r, g, b) in enumerate(face_rgb):
        pts_vals = ";".join(face_pts_frames[idx])
        op_vals = ";".join(face_op_frames[idx])
        parts.append(
            f'  <polygon fill="rgb({r},{g},{b})" stroke="#7c2839" stroke-width="0.85" stroke-linejoin="round">'
            f'<animate attributeName="points" values="{pts_vals}" dur="{dur}s" repeatCount="indefinite"/>'
            f'<animate attributeName="fill-opacity" values="{op_vals}" dur="{dur}s" repeatCount="indefinite"/>'
            f'</polygon>'
        )

    parts.append('</g>')

    # Orbiting glowing sakura pearls
    parts.append(
        '<circle fill="#d94f68" stroke="#fff7f5" stroke-width="1.2">'
        f'<animate attributeName="cx" values="{";".join(ring_orb_x)}" dur="{dur}s" repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{";".join(ring_orb_y)}" dur="{dur}s" repeatCount="indefinite"/>'
        f'<animate attributeName="r" values="{";".join(ring_orb_r)}" dur="{dur}s" repeatCount="indefinite"/>'
        '</circle>'
    )
    parts.append(
        '<circle r="3.4" fill="#f3a6b5" stroke="#fff7f5" stroke-width="1">'
        f'<animate attributeName="cx" values="{";".join(ring2_orb_x)}" dur="{dur*0.85:.1f}s" repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{";".join(ring2_orb_y)}" dur="{dur*0.85:.1f}s" repeatCount="indefinite"/>'
        '</circle>'
    )

    # Right side editorial text + live micro-telemetry
    parts.append('<line x1="274" y1="36" x2="274" y2="160" stroke="#e2d1ce" stroke-width="1.2"/>')
    parts.append('<text x="308" y="64" font-family="Hiragino Mincho ProN, Yu Mincho, Georgia, serif" font-size="26" letter-spacing="4" fill="#231a1d">夢を追え</text>')
    parts.append('<text x="488" y="61" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="13" font-style="italic" fill="#7c636a">Chase your dreams</text>')
    parts.append('<text x="308" y="96" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="17" font-weight="700" fill="#231a1d">Rudra Chaudhari  &lt;/&gt;</text>')
    parts.append('<text x="308" y="120" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="12.5" fill="#5e4950">Engineering Student  •  Turning ideas into reality</text>')
    parts.append(
        f'<rect x="308" y="138" width="166" height="24" rx="12" fill="#f6e6e4" stroke="#e0c8c4" stroke-width="1"/>'
        f'<text x="391" y="154" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11" font-weight="600" fill="#8f2d42">{total_contribs} contributions / yr</text>'
    )
    parts.append(
        f'<rect x="484" y="138" width="128" height="24" rx="12" fill="#f6e6e4" stroke="#e0c8c4" stroke-width="1"/>'
        f'<text x="548" y="154" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11" font-weight="600" fill="#3a2c30">{repos} public repos</text>'
    )

    # Subtle animated equalizer / activity pulse bars on the far right
    bar_x = 768
    bar_defs = [(24, 1.3), (38, 0.9), (18, 1.6), (46, 1.1), (30, 1.4), (40, 0.8), (22, 1.2)]
    for i, (bh, bdur) in enumerate(bar_defs):
        x = bar_x + i * 14
        fill = PALETTE[1 + (i % 4)]
        parts.append(
            f'<rect x="{x}" y="120" width="8" rx="4" height="{bh}" fill="{fill}">'
            f'<animate attributeName="height" values="{bh//2};{bh};{bh//2}" dur="{bdur}s" repeatCount="indefinite"/>'
            f'<animate attributeName="y" values="{148 - bh//2};{148 - bh};{148 - bh//2}" dur="{bdur}s" repeatCount="indefinite"/>'
            f'</rect>'
        )

    parts.append(
        sakura_petal_group([
            (280, 16, 890, 180, 4.4, 2.0, 14, 0.5, "#f3b1be", 0.48),
            (610, 12, 895, 118, 3.8, 1.8, 11, 3.2, "#e894a3", 0.42),
        ])
    )
    parts.append("</svg>")
    return "\n".join(parts)


def render_neofetch_pixel_svg(repos: int, stars: int, forks: int, followers: int, following: int, total_contribs: int) -> str:
    """Dark terminal rounded window framing ONLY the crisp 16-bit sakura pixel art (no side info text)."""
    _ = (repos, stars, forks, followers, following, total_contribs)
    width = 960
    height = 602
    art_path = os.path.join(OUT_DIR, "banner-pixel.png")
    if not os.path.isfile(art_path):
        art_path = os.path.join(OUT_DIR, "neofetch-art.png")
    art_b64 = ""
    if os.path.isfile(art_path):
        with open(art_path, "rb") as af:
            art_b64 = base64.b64encode(af.read()).decode("ascii")

    font = "Consolas, 'Liberation Mono', Menlo, Courier, monospace"

    # Subtle drifting square pixel petals over the scene
    px_petals = []
    for (x0, y0, x1, y1, sz, dur, delay, fill, op) in [
        (30, 56, 260, 564, 5, 14, 0.0, "#f4b7c2", 0.58),
        (240, 48, 520, 564, 4, 17, 3.2, "#eb93a5", 0.50),
        (560, 52, 860, 564, 5, 15, 6.0, "#f4b7c2", 0.52),
        (760, 48, 930, 564, 4, 18, 2.0, "#db6c83", 0.42),
    ]:
        px_petals.append(
            f'<rect width="{sz}" height="{sz}" fill="{fill}" opacity="{op}">'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="{x0},{y0}; {x1},{y1}" dur="{dur}s" begin="{delay}s" repeatCount="indefinite"/>'
            f'</rect>'
        )

    art_el = (
        f'<image href="data:image/png;base64,{art_b64}" x="24" y="54" width="912" height="511" '
        f'preserveAspectRatio="xMidYMid meet" style="image-rendering:pixelated;"/>'
        if art_b64
        else ""
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Sakura &amp; Mt. Fuji Pixel Art">',
        '<defs>',
        '  <clipPath id="artClip"><rect x="24" y="54" width="912" height="511" rx="8"/></clipPath>',
        '  <clipPath id="termClip"><rect x="6" y="6" width="948" height="590" rx="14"/></clipPath>',
        '</defs>',
        # Outer dark terminal frame (Andrew6rant aesthetic)
        '<rect x="6" y="6" width="948" height="590" rx="14" fill="#161b22" stroke="#30363d" stroke-width="1.6"/>',
        '<g clip-path="url(#termClip)">',
        # Terminal top bar
        '<rect x="6" y="6" width="948" height="36" fill="#0d1117"/>',
        '<line x1="6" y1="42" x2="954" y2="42" stroke="#21262d" stroke-width="1.2"/>',
        '<circle cx="28" cy="24" r="5.5" fill="#ff5f56"/>',
        '<circle cx="46" cy="24" r="5.5" fill="#ffbd2e"/>',
        '<circle cx="64" cy="24" r="5.5" fill="#27c93f"/>',
        f'<text x="86" y="28" font-family="{font}" font-size="12" fill="#8b949e">rudravchaudhari167 / README.md</text>',
        f'<text x="932" y="28" text-anchor="end" font-family="{font}" font-size="11.5" fill="#f4b7c2">sakura-pixel.png</text>',
        # Inner pixel-art frame border
        '<rect x="21" y="51" width="918" height="517" rx="10" fill="#0d1117" stroke="#f4b7c2" stroke-opacity="0.48" stroke-width="1.5"/>',
        f'<g clip-path="url(#artClip)">{art_el}{"".join(px_petals)}</g>',
        # Minimal bottom status bar with 7-color palette swatches
        '<text x="26" y="585" font-family="Hiragino Mincho ProN, Yu Mincho, Georgia, serif" font-size="11.5" fill="#f4b7c2">夢を追え</text>',
        f'<text x="86" y="585" font-family="{font}" font-size="11" fill="#8b949e">•  Chase your dreams</text>',
        '<rect x="768" y="578" width="22" height="6" fill="#fcf6f3"/>',
        '<rect x="792" y="578" width="22" height="6" fill="#f4b7c2"/>',
        '<rect x="816" y="578" width="22" height="6" fill="#db6c83"/>',
        '<rect x="840" y="578" width="22" height="6" fill="#e34b38"/>',
        '<rect x="864" y="578" width="22" height="6" fill="#87939e"/>',
        '<rect x="888" y="578" width="22" height="6" fill="#5c6773"/>',
        '<rect x="912" y="578" width="22" height="6" fill="#3fb950"/>',
        '</g>',
        '</svg>',
    ]
    return "\n".join(parts)


def render_tech_stack_svg() -> str:
    width = 900
    height = 112
    row1 = ["C++", "Python", "Java", "JavaScript", "TypeScript"]
    row2 = ["Embedded Systems", "IoT", "Machine Learning", "Web Development"]

    def pill_width(label: str) -> float:
        return max(56.0, len(label) * 7.8 + 30.0)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Tech Stack">',
        '<text x="24" y="24" font-family="Courier New, monospace" font-size="15" font-weight="700" fill="#2d2226">&lt;/&gt;</text>',
        '<text x="60" y="24" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="15.5" font-weight="700" fill="#231a1d">Tech Stack</text>',
        '<line x1="150" y1="19" x2="876" y2="19" stroke="#e4d4d1" stroke-width="1"/>',
        sakura_petal_group([
            (740, 26, 885, 96, 5.2, 2.4, 11, 0, "#f4b5bf", 0.52),
            (660, 40, 860, 108, 4.4, 2.0, 13, 3.5, "#e894a2", 0.44),
        ]),
    ]

    for r_idx, row in enumerate([row1, row2]):
        y = 38 + r_idx * 36
        x = 24.0
        for label in row:
            pw = pill_width(label)
            parts.append(
                f'<rect x="{x:.1f}" y="{y}" width="{pw:.1f}" height="28" rx="14" fill="#fbf4f2" stroke="#d9c6c3" stroke-width="1.2"/>'
            )
            parts.append(
                f'<text x="{x + pw / 2:.1f}" y="{y + 18}" text-anchor="middle" '
                f'font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="12" font-weight="600" fill="#2c2125">{escape_xml(label)}</text>'
            )
            x += pw + 10.0

    parts.append("</svg>")
    return "\n".join(parts)


def render_footer_svg() -> str:
    width = 900
    height = 72
    petals = sakura_petal_group([
        (30, 14, 240, 62, 5.0, 2.2, 9, 0, "#f2b2be", 0.65),
        (580, 10, 790, 58, 4.5, 2.0, 11, 2.5, "#e894a3", 0.55),
    ])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Footer">
  <rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="#fbf4f2"/>
  <path d="M0 54 Q220 42 450 56 T900 48 L900 72 L0 72 Z" fill="#f3e5e3" opacity="0.78"/>
  <g transform="translate(808, 12)" fill="#3e3034" opacity="0.76">
    <path d="M0 8 Q30 2 60 8 L58 12 Q30 7 2 12 Z"/>
    <rect x="8" y="16" width="44" height="3.5" rx="1"/>
    <rect x="13" y="10" width="5" height="38"/>
    <rect x="42" y="10" width="5" height="38"/>
    <rect x="28" y="11" width="4" height="6"/>
  </g>
  {petals}
  <text x="450" y="34" text-anchor="middle" font-family="Hiragino Mincho ProN, Yu Mincho, Georgia, serif" font-size="15" letter-spacing="4" fill="#3a2a2f">一歩ずつ</text>
  <text x="450" y="52" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11" letter-spacing="1.2" fill="#775f66">One step at a time</text>
</svg>"""


def clean_description(name: str, desc: str, primary_lang: str, max_len: int = 44) -> str:
    """Turn a live GitHub repo description into a crisp single-line label for the card."""
    text = (desc or "").strip()
    if text:
        # Remove leading decorative symbols/emojis & duplicate "NAME — " prefixes
        text = re.sub(r"^[^\w\(\[\"'`]+", "", text).strip()
        text = re.sub(rf"^{re.escape(name)}\s*[-—–:]\s*", "", text, flags=re.IGNORECASE).strip()
        text = re.sub(r"\s+", " ", text)
    if not text:
        if name in KNOWN_DESCRIPTIONS:
            return KNOWN_DESCRIPTIONS[name]
        return f"{primary_lang} project" if primary_lang else "GitHub repository"
    if len(text) <= max_len:
        return text
    cut = text[: max_len - 1].rsplit(" ", 1)[0].rstrip(" ,;:-—–")
    if len(cut) < 16:
        cut = text[: max_len - 1].rstrip()
    return cut + "…"


def extract_live_profile_fields(user: dict) -> dict:
    """Extract live name, location, bio/focus, top languages, and top 4 projects (pinned first, then recently pushed)."""
    login = user.get("login") or USERNAME
    name = (user.get("name") or "").strip() or "Rudra Chaudhari"
    location = (user.get("location") or "").strip() or "India"
    bio = re.sub(r"\s+", " ", (user.get("bio") or "")).strip() or "Turning ideas into reality... </>"
    if len(bio) > 52:
        bio = bio[:51].rsplit(" ", 1)[0].rstrip() + "…"
    website = (user.get("websiteUrl") or "").strip()

    all_nodes = user.get("repositories", {}).get("nodes", [])
    own_repos = [
        r for r in all_nodes
        if not r.get("isFork") and not r.get("isArchived") and (r.get("name") or "").lower() != login.lower()
    ]

    # Aggregate real programming language byte counts across all non-fork public repos
    lang_bytes = {}
    for r in own_repos:
        for edge in r.get("languages", {}).get("edges", []):
            lname = edge.get("node", {}).get("name")
            size = edge.get("size", 0)
            if lname and size > 0:
                lang_bytes[lname] = lang_bytes.get(lname, 0) + size

    ranked_langs = [l for l, _ in sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)]
    code_langs = [l for l in ranked_langs if l not in SKIP_MARKUP_LANGS]
    top_langs = (code_langs if len(code_langs) >= 3 else ranked_langs)[:4]
    languages_line = ", ".join(top_langs) if top_langs else "Java, JavaScript, TypeScript"

    # Build up to 4 projects: pinned repos first, then most recently pushed non-fork repos
    projects = []
    seen = set()
    for p in user.get("pinnedItems", {}).get("nodes", []) or []:
        pname = p.get("name")
        if not pname or pname.lower() == login.lower() or pname in seen:
            continue
        plang = (p.get("primaryLanguage") or {}).get("name", "")
        projects.append((pname, clean_description(pname, p.get("description") or "", plang)))
        seen.add(pname)
        if len(projects) >= 4:
            break

    if len(projects) < 4:
        for r in own_repos:
            rname = r.get("name")
            if not rname or rname in seen:
                continue
            rlang = (r.get("primaryLanguage") or {}).get("name", "")
            projects.append((rname, clean_description(rname, r.get("description") or "", rlang)))
            seen.add(rname)
            if len(projects) >= 4:
                break

    return {
        "login": login,
        "name": name,
        "location": location,
        "focus": bio,
        "website": website,
        "top_langs": top_langs,
        "languages_line": languages_line,
        "projects": projects,
    }


def render_sakura_neofetch_svg(
    repos: int,
    stars: int,
    forks: int,
    followers: int,
    following: int,
    total_contribs: int,
    profile: dict,
) -> str:
    """Light Japanese Sakura neofetch info card matching the 3D sakura card theme & drifting petal effects."""
    width = 900
    height = 328
    left_x = 32
    right_x = 868
    mono = "JetBrains Mono, Fira Code, SFMono-Regular, Menlo, Consolas, monospace"
    sans = "Segoe UI, Helvetica Neue, Arial, sans-serif"

    def estimate_w(text: str, font_size: float = 10.6) -> float:
        return len(text) * font_size * 0.61

    def row(y: int, key: str, val: str, val_color: str = "#2d2124", val_weight: str = "600", key_color: str = "#b8364e") -> str:
        label = f"{key}:"
        lx = left_x + 14
        dot_start = lx + estimate_w(label) + 10
        dot_end = right_x - estimate_w(val) - 10
        out = [
            f'<circle cx="{left_x + 5}" cy="{y - 3.5}" r="1.7" fill="#dc7d8e" opacity="0.85"/>',
            f'<text x="{lx}" y="{y}" font-family="{mono}" font-size="10.6" font-weight="600" fill="{key_color}">{escape_xml(label)}</text>',
        ]
        if dot_end > dot_start + 10:
            out.append(
                f'<line x1="{dot_start:.1f}" y1="{y - 3.0}" x2="{dot_end:.1f}" y2="{y - 3.0}" '
                f'stroke="#d8c0be" stroke-width="1" stroke-dasharray="1.3 5" stroke-linecap="round"/>'
            )
        out.append(
            f'<text x="{right_x}" y="{y}" text-anchor="end" font-family="{mono}" '
            f'font-size="10.6" font-weight="{val_weight}" fill="{val_color}">{escape_xml(val)}</text>'
        )
        return "\n".join(out)

    def section(y: int, title: str) -> str:
        end_text = left_x + 18 + len(title) * 7.2 + 12
        return "\n".join([
            f'<rect x="{left_x}" y="{y - 5}" width="10" height="2" rx="1" fill="#c73a52"/>',
            f'<text x="{left_x + 17}" y="{y}" font-family="{mono}" font-size="11.2" font-weight="700" fill="#231a1d">{escape_xml(title)}</text>',
            f'<line x1="{end_text:.1f}" y1="{y - 3.5}" x2="{right_x}" y2="{y - 3.5}" stroke="#e3cecc" stroke-width="0.9"/>',
        ])

    petals = sakura_petal_group([
        (-28, 46, 930, 128, 4.2, 2.0, 17, 0, "#f2b2be", 0.50),
        (-20, 148, 924, 240, 4.6, 2.1, 21, 5, "#e894a3", 0.42),
        (-34, 226, 936, 294, 3.8, 1.8, 19, 9, "#f6c9d1", 0.48),
    ])

    contact_val = f"github.com/{profile['login']}"
    if profile["website"]:
        clean_web = re.sub(r"^https?://", "", profile["website"]).rstrip("/")
        if len(clean_web) <= 28:
            contact_val = f"{contact_val}  ·  {clean_web}"

    project_rows = []
    project_ys = [171, 187, 203, 219]
    for idx, (pname, pdesc) in enumerate(profile["projects"][:4]):
        project_rows.append(row(project_ys[idx], pname, pdesc, "#962439", "600"))
    while len(project_rows) < 4:
        project_rows.append(row(project_ys[len(project_rows)], "—", "Add a public repo on GitHub", "#a48c90", "500"))

    body = [
        # Compact header
        f'<text x="{left_x}" y="30" font-family="{mono}" font-size="13.5" font-weight="700" fill="#231a1d">{escape_xml(profile["login"].split("v")[0] if profile["login"] == "rudravchaudhari167" else profile["login"])}<tspan fill="#c73a52">@</tspan>github</text>',
        f'<line x1="146" y1="26" x2="762" y2="26" stroke="#e2ccca" stroke-width="0.9" stroke-dasharray="2 5"/>',
        f'<rect x="774" y="14" width="94" height="22" rx="11" fill="#fff7f5" fill-opacity="0.90" stroke="#dfc8c4" stroke-width="0.9"/>',
        f'<circle cx="790" cy="25" r="2.8" fill="#df4b5c"><animate attributeName="opacity" values="1;0.35;1" dur="2.6s" repeatCount="indefinite"/></circle>',
        f'<text x="829" y="28.5" text-anchor="middle" font-family="{sans}" font-size="9.8" font-weight="600" fill="#3a2c30">Live Profile</text>',

        # Live profile identity rows
        row(52, "Name", profile["name"], "#231a1d", "700"),
        row(68, "Role", "Engineering Student", "#c73a52", "600"),
        row(84, "Location", profile["location"], "#2d2124", "600"),
        row(100, "Focus", profile["focus"], "#a63a4f", "600"),
        row(116, "Languages", profile["languages_line"], "#2d2124", "500"),
        row(132, "Interests", "Web Dev, DSA, IoT, AI/ML, C++, Python", "#2d2124", "500"),

        # Live projects (pinned first, then most recently pushed public repos)
        section(154, "Projects"),
        *project_rows,

        # Contact
        section(240, "Contact"),
        row(257, "GitHub", contact_val, "#231a1d", "600"),

        # Live GitHub Stats
        section(276, "GitHub Stats"),
        row(292, "Activity", f"Repos: {repos} (Public) | Stars: {stars}  ·  Forks: {forks} | Followers: {followers} | Following: {following}", "#7a3b47", "600"),
        row(306, "Contributions (last year)", f"{total_contribs} contributions", "#c73a52", "700"),
    ]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Rudra Chaudhari Sakura Profile Card">',
        '<defs>',
        '  <linearGradient id="nfSky" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#fdf4f2"/>',
        '    <stop offset="65%" stop-color="#f9eae7"/>',
        '    <stop offset="100%" stop-color="#f5e2df"/>',
        '  </linearGradient>',
        '  <radialGradient id="nfSunGlow" cx="50%" cy="50%" r="50%">',
        '    <stop offset="0%" stop-color="#e84a5f" stop-opacity="0.22"/>',
        '    <stop offset="65%" stop-color="#f28494" stop-opacity="0.08"/>',
        '    <stop offset="100%" stop-color="#f9eae7" stop-opacity="0"/>',
        '  </radialGradient>',
        '  <linearGradient id="nfFuji" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#ffffff" stop-opacity="0.58"/>',
        '    <stop offset="45%" stop-color="#d9cfd3" stop-opacity="0.30"/>',
        '    <stop offset="100%" stop-color="#f5e2df" stop-opacity="0.0"/>',
        '  </linearGradient>',
        f'  <clipPath id="nfClip"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="18"/></clipPath>',
        '</defs>',
        '<g clip-path="url(#nfClip)">',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="18" fill="url(#nfSky)"/>',
        # Soft pulsing crimson rising sun behind Mt. Fuji
        '<circle cx="728" cy="108" r="76" fill="url(#nfSunGlow)">',
        '  <animate attributeName="r" values="70;82;70" dur="6s" repeatCount="indefinite"/>',
        '</circle>',
        '<circle cx="728" cy="108" r="36" fill="#df4b5c" opacity="0.26">',
        '  <animate attributeName="opacity" values="0.22;0.31;0.22" dur="5s" repeatCount="indefinite"/>',
        '</circle>',
        # Soft Mt. Fuji silhouette
        '<path d="M562 214 Q628 168 660 124 Q672 117 684 124 Q716 168 782 214 Z" fill="url(#nfFuji)"/>',
        '<path d="M648 140 Q660 124 672 121 Q684 124 696 140 Q682 134 675 143 Q667 134 659 142 Z" fill="#ffffff" opacity="0.46"/>',
        # Subtle drifting distant ink birds
        '<g stroke="#4c3a40" stroke-width="1.1" fill="none" opacity="0.28" stroke-linecap="round">',
        '  <animateTransform attributeName="transform" type="translate" values="-16,0; 48,-6; -16,0" dur="19s" repeatCount="indefinite"/>',
        '  <path d="M590 92 q4.5 -4.5 9 0 q4.5 -4.5 9 0"/>',
        '  <path d="M620 79 q4 -4 8 0 q4 -4 8 0"/>',
        '  <path d="M570 107 q3.5 -3.5 7 0 q3.5 -3.5 7 0"/>',
        '</g>',
        petals,
        "\n".join(body),
        '</g>',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="18" fill="none" stroke="#e3d1ce" stroke-width="1.2"/>',
        '</svg>',
    ]
    return "\n".join(parts)


def generate_from_payload(data: dict) -> None:
    user = data["data"]["user"]
    repos = user["repositories"]["totalCount"]
    stars = sum(n["stargazerCount"] for n in user["repositories"]["nodes"])
    forks = sum(n["forkCount"] for n in user["repositories"]["nodes"])
    followers = user["followers"]["totalCount"]
    following = user["following"]["totalCount"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    total_contribs = calendar["totalContributions"]

    profile = extract_live_profile_fields(user)

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "sakura-neofetch-sm.svg"), "w", encoding="utf-8") as f:
        f.write(render_sakura_neofetch_svg(repos, stars, forks, followers, following, total_contribs, profile))
    with open(os.path.join(OUT_DIR, "sakura-stats.svg"), "w", encoding="utf-8") as f:
        f.write(render_stats_svg(repos, stars, forks, followers, following))
    with open(os.path.join(OUT_DIR, "sakura-contributions-v2.svg"), "w", encoding="utf-8") as f:
        f.write(render_contributions_svg(calendar))
    with open(os.path.join(OUT_DIR, "sakura-3d-v2.svg"), "w", encoding="utf-8") as f:
        f.write(render_contributions_3d_svg(calendar))
    with open(os.path.join(OUT_DIR, "sakura-tech-stack.svg"), "w", encoding="utf-8") as f:
        f.write(render_tech_stack_svg())
    with open(os.path.join(OUT_DIR, "sakura-footer.svg"), "w", encoding="utf-8") as f:
        f.write(render_footer_svg())
    print(
        f"Generated 2D + 3D SVGs in {OUT_DIR}: repos={repos}, stars={stars}, "
        f"forks={forks}, followers={followers}, following={following}, contribs={total_contribs}"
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

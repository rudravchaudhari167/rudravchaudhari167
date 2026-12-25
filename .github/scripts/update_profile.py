#!/usr/bin/env python3
"""Generate sakura-themed GitHub profile SVGs from real GitHub GraphQL data."""

import datetime
import json
import os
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

# Exact sakura blush -> rose -> crimson palette matching the mockup
PALETTE = ["#f2e7e5", "#f6cbd1", "#ee97a4", "#e16379", "#c73a52"]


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


def color_for_count(count: int, max_count: int) -> str:
    if count <= 0:
        return PALETTE[0]
    if max_count <= 4:
        return PALETTE[min(count, 4)]
    ratio = count / max_count
    if ratio <= 0.2:
        return PALETTE[1]
    if ratio <= 0.45:
        return PALETTE[2]
    if ratio <= 0.72:
        return PALETTE[3]
    return PALETTE[4]


def escape_xml(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_stats_svg(repos: int, stars: int, forks: int, followers: int, following: int) -> str:
    # Minimalist inline vector icons (stroke style)
    icons = [
        # Repo box
        '<path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h11A1.5 1.5 0 0 1 18 5.5v11a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 16.5v-11Z" stroke="#2d2226" stroke-width="1.5" fill="none"/><path d="M4 8.5h14M8.5 8.5v9.5" stroke="#2d2226" stroke-width="1.5"/>',
        # Star
        '<path d="M11 3.5l2.3 4.66 5.15.75-3.72 3.63.88 5.12L11 15.24l-4.61 2.42.88-5.12-3.72-3.63 5.15-.75L11 3.5Z" stroke="#2d2226" stroke-width="1.5" stroke-linejoin="round" fill="none"/>',
        # Fork
        '<circle cx="7" cy="5.5" r="2" stroke="#2d2226" stroke-width="1.5" fill="none"/><circle cx="15" cy="5.5" r="2" stroke="#2d2226" stroke-width="1.5" fill="none"/><circle cx="11" cy="16.5" r="2" stroke="#2d2226" stroke-width="1.5" fill="none"/><path d="M7 7.5v2a3 3 0 0 0 3 3h2a3 3 0 0 0 3-3v-2M11 12.5v2" stroke="#2d2226" stroke-width="1.5" stroke-linecap="round"/>',
        # Followers (people)
        '<circle cx="9" cy="7.5" r="2.6" stroke="#2d2226" stroke-width="1.5" fill="none"/><path d="M4 17.2c0-2.6 2.2-4.4 5-4.4s5 1.8 5 4.4" stroke="#2d2226" stroke-width="1.5" stroke-linecap="round" fill="none"/><circle cx="15.5" cy="8.2" r="2" stroke="#2d2226" stroke-width="1.3" fill="none"/><path d="M16 12.9c1.9.3 3.2 1.7 3.2 3.6" stroke="#2d2226" stroke-width="1.3" stroke-linecap="round" fill="none"/>',
        # Following (arrow + person)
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
        # Subtle sakura petals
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
    max_count = max(all_counts) if all_counts else 0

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
        # Header icon + title
        '<g transform="translate(26, 20)">'
        '<rect x="0" y="9" width="4" height="9" rx="1" fill="none" stroke="#2d2226" stroke-width="1.4"/>'
        '<rect x="6" y="4" width="4" height="14" rx="1" fill="none" stroke="#2d2226" stroke-width="1.4"/>'
        '<rect x="12" y="7" width="4" height="11" rx="1" fill="none" stroke="#2d2226" stroke-width="1.4"/>'
        '</g>',
        '<text x="50" y="34" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="16" font-weight="700" fill="#231a1d">Contributions</text>',
        f'<text x="165" y="34" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="12" font-weight="500" fill="#7c636a">•  {total} in the last year</text>',
        # Last year pill
        '<rect x="786" y="17" width="88" height="26" rx="13" fill="#f3e6e4" stroke="#dfcfcc" stroke-width="1"/>',
        '<text x="830" y="34" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11.5" font-weight="600" fill="#3a2c30">Last year</text>',
        # Subtle petals
        '<ellipse cx="730" cy="28" rx="5.5" ry="2.6" transform="rotate(-18 730 28)" fill="#f4b5bf" opacity="0.4"/>',
        '<ellipse cx="42" cy="184" rx="5" ry="2.5" transform="rotate(24 42 184)" fill="#f4b5bf" opacity="0.35"/>',
    ]

    # Day labels
    for row_idx, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        ly = grid_y + row_idx * step + cell - 2
        parts.append(
            f'<text x="{grid_x - 10:.1f}" y="{ly:.1f}" text-anchor="end" '
            f'font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="10.5" fill="#6b565c">{label}</text>'
        )

    # Month labels (placed on first week where a month changes)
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

    # Contribution squares
    for w_idx, week in enumerate(weeks):
        x = grid_x + w_idx * step
        for d_idx, day in enumerate(week.get("contributionDays", [])):
            cnt = day.get("contributionCount", 0)
            fill = color_for_count(cnt, max_count)
            y = grid_y + d_idx * step
            tip = f'{day["date"]}: {cnt} contribution{"s" if cnt != 1 else ""}'
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.8" fill="{fill}">'
                f'<title>{escape_xml(tip)}</title></rect>'
            )

    # Legend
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
        # Decorative sakura petals
        '<ellipse cx="835" cy="54" rx="6" ry="2.8" transform="rotate(-28 835 54)" fill="#f4b5bf" opacity="0.45"/>',
        '<ellipse cx="785" cy="86" rx="5" ry="2.4" transform="rotate(18 785 86)" fill="#f4b5bf" opacity="0.38"/>',
        '<ellipse cx="860" cy="82" rx="4.5" ry="2.1" transform="rotate(-12 860 82)" fill="#e894a2" opacity="0.35"/>',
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
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Footer">
  <rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="#fbf4f2"/>
  <path d="M0 54 Q220 42 450 56 T900 48 L900 72 L0 72 Z" fill="#f3e5e3" opacity="0.75"/>
  <!-- Minimalist Torii gate silhouette on right -->
  <g transform="translate(808, 12)" fill="#3e3034" opacity="0.72">
    <path d="M0 8 Q30 2 60 8 L58 12 Q30 7 2 12 Z"/>
    <rect x="8" y="16" width="44" height="3.5" rx="1"/>
    <rect x="13" y="10" width="5" height="38"/>
    <rect x="42" y="10" width="5" height="38"/>
    <rect x="28" y="11" width="4" height="6"/>
  </g>
  <!-- Drifting sakura petals -->
  <ellipse cx="95" cy="24" rx="5.5" ry="2.5" transform="rotate(-22 95 24)" fill="#f2b2be" opacity="0.65"/>
  <ellipse cx="148" cy="44" rx="4.5" ry="2.1" transform="rotate(18 148 44)" fill="#e894a3" opacity="0.5"/>
  <ellipse cx="690" cy="28" rx="5" ry="2.3" transform="rotate(-15 690 28)" fill="#f2b2be" opacity="0.6"/>
  <ellipse cx="742" cy="46" rx="4" ry="2" transform="rotate(26 742 46)" fill="#e894a3" opacity="0.45"/>
  <text x="450" y="34" text-anchor="middle" font-family="Hiragino Mincho ProN, Yu Mincho, Georgia, serif" font-size="15" letter-spacing="4" fill="#3a2a2f">一歩ずつ</text>
  <text x="450" y="52" text-anchor="middle" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" font-size="11" letter-spacing="1.2" fill="#775f66">One step at a time</text>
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
    with open(os.path.join(OUT_DIR, "stats.svg"), "w", encoding="utf-8") as f:
        f.write(render_stats_svg(repos, stars, forks, followers, following))
    with open(os.path.join(OUT_DIR, "contributions.svg"), "w", encoding="utf-8") as f:
        f.write(render_contributions_svg(calendar))
    with open(os.path.join(OUT_DIR, "tech-stack.svg"), "w", encoding="utf-8") as f:
        f.write(render_tech_stack_svg())
    with open(os.path.join(OUT_DIR, "footer.svg"), "w", encoding="utf-8") as f:
        f.write(render_footer_svg())
    print(f"Generated SVGs in {OUT_DIR}: repos={repos}, stars={stars}, forks={forks}, followers={followers}, following={following}, contribs={calendar['totalContributions']}")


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

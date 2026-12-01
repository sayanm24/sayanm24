"""Regenerates assets/stats.svg and assets/langs.svg from live GitHub data.

Run by .github/workflows/stats.yml (daily + on push). Locally:
    GITHUB_TOKEN=... python .github/scripts/gen_stats.py
    python .github/scripts/gen_stats.py --seed seed.json   # offline render
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from neon import *  # noqa

USER = os.environ.get("GH_USER", "sayanm24")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ASSETS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets"))

LANG_COLORS = {
    "JavaScript": "#F7DF1E", "TypeScript": "#3178C6", "Python": "#3776AB", "Java": "#F89820",
    "C++": "#F34B7D", "C": "#A8B9CC", "HTML": "#FF6A3D", "CSS": "#9B4DFF", "SCSS": "#CF649A",
    "PLpgSQL": "#22D3EE", "Shell": "#3BFF8A", "Lua": "#5C7CFF", "Luau": "#00A2FF", "Jupyter Notebook": "#F37626",
}
CYCLE = [PINK, CYAN, SUN, PURPLE, "#3BFF8A", ORANGE]


def api(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-stats")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch():
    user = api(f"https://api.github.com/users/{USER}")
    repos, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"]]
    langs = {}
    for r in own:
        if r["name"].lower() == USER.lower():
            continue  # skip this profile repo
        for k, v in api(r["languages_url"]).items():
            langs[k] = langs.get(k, 0) + v
    data = dict(
        user=USER,
        public_repos=user["public_repos"],
        followers=user["followers"],
        stars=sum(r["stargazers_count"] for r in own),
        forks=sum(r["forks_count"] for r in own),
        languages=langs,
        contributions=None, commits=None, prs=None,
    )
    if TOKEN:
        year = dt.date.today().year
        q = """query($u:String!,$f:DateTime!){user(login:$u){contributionsCollection(from:$f){
              totalCommitContributions totalPullRequestContributions
              contributionCalendar{totalContributions}}}}"""
        try:
            res = api("https://api.github.com/graphql", {"query": q, "variables": {"u": USER, "f": f"{year}-01-01T00:00:00Z"}})
            cc = res["data"]["user"]["contributionsCollection"]
            data.update(
                contributions=cc["contributionCalendar"]["totalContributions"],
                commits=cc["totalCommitContributions"],
                prs=cc["totalPullRequestContributions"],
            )
        except Exception as e:  # keep the card even if GraphQL is unavailable
            print("graphql skipped:", e)
    return data


def fmt(v):
    if v is None:
        return "—"
    return f"{v/1000:.1f}k" if v >= 10000 else f"{v:,}"


def _tile_icon(kind, c):
    """Small line icons drawn around 0,0 (about 16px)."""
    if kind == "repo":
        return (f'<rect x="-7" y="-8" width="14" height="16" rx="2" fill="none" stroke="{c}" stroke-width="1.8"/>'
                f'<line x1="-3" y1="-3" x2="4" y2="-3" stroke="{c}" stroke-width="1.6"/><line x1="-3" y1="1" x2="4" y2="1" stroke="{c}" stroke-width="1.6"/>')
    if kind == "star":
        pts = " ".join(f"{(8 if i % 2 == 0 else 3.6)*math.cos(math.radians(-90 + 36*i)):.1f},{(8 if i % 2 == 0 else 3.6)*math.sin(math.radians(-90 + 36*i)):.1f}" for i in range(10))
        return f'<polygon points="{pts}" fill="{c}"/>'
    if kind == "user":
        return f'<circle cx="0" cy="-3.5" r="3.6" fill="{c}"/><path d="M-7,8 a7,6 0 0 1 14,0Z" fill="{c}"/>'
    if kind == "fork":
        return (f'<g fill="none" stroke="{c}" stroke-width="1.8"><circle cx="-4.5" cy="-6" r="2"/><circle cx="4.5" cy="-6" r="2"/><circle cx="0" cy="6.5" r="2"/>'
                f'<path d="M-4.5,-4 v2 a3,3 0 0 0 3,3 h3 a3,3 0 0 0 3,-3 v-2 M0,1 v3.5"/></g>')
    if kind == "commit":
        return (f'<line x1="-9" y1="0" x2="-4" y2="0" stroke="{c}" stroke-width="1.8"/><line x1="4" y1="0" x2="9" y2="0" stroke="{c}" stroke-width="1.8"/>'
                f'<circle r="4" fill="none" stroke="{c}" stroke-width="1.8"/>')
    # pull request
    return (f'<g fill="none" stroke="{c}" stroke-width="1.8"><circle cx="-5" cy="-6" r="2"/><circle cx="-5" cy="6" r="2"/><circle cx="5" cy="6" r="2"/>'
            f'<line x1="-5" y1="-4" x2="-5" y2="4"/><path d="M5,4 v-6 a3,3 0 0 0 -3,-3 h-2"/></g>')


def stats_svg(d, stamp):
    W, H, u = 460, 210, "st"
    yr = dt.date.today().year
    s = [svg_open(W, H, f"GitHub stats for {d['user']}", ("orb900", "orb700", "mono400", "mono700"))]
    s.append("<defs>" + neon_defs(u, PINK, PURPLE) + f'<clipPath id="{u}C"><rect width="{W}" height="{H}" rx="14"/></clipPath>'
             f'<linearGradient id="{u}Arc" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{PINK}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>'
             f'<linearGradient id="{u}Tile" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#211842"/><stop offset="1" stop-color="#140F28"/></linearGradient>'
             f'<radialGradient id="{u}Core"><stop offset="0" stop-color="{HOT}" stop-opacity=".45"/><stop offset="1" stop-color="{HOT}" stop-opacity="0"/></radialGradient>'
             f'</defs><g clip-path="url(#{u}C)">')
    s.append(frame(u, W, H))
    s.append(header(u, 20, 32, "PLAYER STATS", PINK, 14))
    s.append(f'<text x="440" y="31" text-anchor="end" class="m" font-weight="700" font-size="10" fill="{DIM}">'
             f'<tspan fill="#3BFF8A">●<animate attributeName="opacity" values="1;.25;1" dur="1.2s" repeatCount="indefinite"/></tspan> LIVE</text>')

    tiles = [
        ("REPOS", d["public_repos"], CYAN, "repo"),
        ("STARS", d["stars"], SUN, "star"),
        ("FOLLOWERS", d["followers"], PINK, "user"),
        ("FORKS", d.get("forks"), PURPLE, "fork"),
        (f"COMMITS {yr}", d.get("commits"), "#3BFF8A", "commit"),
        (f"PRs {yr}", d.get("prs"), ORANGE, "pr"),
    ]
    TW, TH, GX, GY, X0, Y0 = 92, 66, 7, 8, 18, 46
    for i, (lab, val, c, kind) in enumerate(tiles):
        x = X0 + (i % 3) * (TW + GX)
        y = Y0 + (i // 3) * (TH + GY)
        s.append(f'<g>')
        s.append(f'<rect x="{x}" y="{y}" width="{TW}" height="{TH}" rx="10" fill="url(#{u}Tile)" stroke="{EDGE}" stroke-width="1.2"/>')
        # sequential highlight around the tiles
        t0 = i / 6
        s.append(f'<rect x="{x}" y="{y}" width="{TW}" height="{TH}" rx="10" fill="{c}" fill-opacity=".07" stroke="{c}" stroke-width="1.6" opacity=".2">'
                 f'<animate attributeName="opacity" values=".2;.2;1;.2;.2" keyTimes="0;{t0:.3f};{t0+.07:.3f};{t0+.17:.3f};1" dur="7s" repeatCount="indefinite"/></rect>')
        s.append(f'<rect x="{x+12}" y="{y}" width="{TW-24}" height="2.5" rx="1.25" fill="{c}"/>')
        s.append(f'<g transform="translate({x+18},{y+22})">{_tile_icon(kind, c)}</g>')
        s.append(f'<text x="{x+TW-10}" y="{y+29}" text-anchor="end" class="d" font-weight="900" font-size="22" fill="#FFFFFF">{fmt(val)}</text>')
        s.append(f'<text x="{x+10}" y="{y+53}" class="m" font-weight="700" font-size="10" fill="{c}" letter-spacing=".6">{esc(lab)}</text>')
        s.append("</g>")

    # contributions ring
    cx, cy, r = 381, 112, 44
    tot = d.get("contributions")
    yday = dt.date.today().timetuple().tm_yday
    frac = 0 if tot is None else min(1, tot / max(yday, 1))  # one contribution per day fills the ring
    circ = 2 * math.pi * r
    s.append(f'<circle cx="{cx}" cy="{cy}" r="{r+18}" fill="url(#{u}Core)"><animate attributeName="r" values="{r+10};{r+22};{r+10}" dur="3s" repeatCount="indefinite"/></circle>')
    s.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{BG}" stroke="{EDGE}" stroke-width="9"/>')
    if frac > 0:
        s.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#{u}Arc)" stroke-width="9" stroke-linecap="round" '
                 f'stroke-dasharray="{circ*frac:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})" filter="url(#{u}Glow)"/>')
    s.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="2" stroke-dasharray="14 {circ:.1f}">'
             f'<animateTransform attributeName="transform" type="rotate" values="0 {cx} {cy};360 {cx} {cy}" dur="4s" repeatCount="indefinite"/></circle>')
    s.append(f'<circle cx="{cx}" cy="{cy}" r="{r+13}" fill="none" stroke="{CYAN}" stroke-opacity=".5" stroke-dasharray="2 6">'
             f'<animateTransform attributeName="transform" type="rotate" values="360 {cx} {cy};0 {cx} {cy}" dur="20s" repeatCount="indefinite"/></circle>')
    s.append(f'<text x="{cx}" y="{cy+5}" text-anchor="middle" class="d" font-weight="900" font-size="24" fill="#FFFFFF">{fmt(tot)}</text>')
    s.append(f'<text x="{cx}" y="{cy+20}" text-anchor="middle" class="m" font-weight="700" font-size="9" fill="{DIM}">{yr}</text>')
    s.append(f'<text x="{cx}" y="{cy+r+30}" text-anchor="middle" class="m" font-weight="700" font-size="10.5" fill="{PINK}" letter-spacing="1">CONTRIBUTIONS</text>')
    s.append(f'<text x="20" y="{H-11}" class="m" font-size="9.5" fill="{MUTED}">// synced {stamp} · refreshes daily</text>')
    s.append(particles(320, 450, H, n=5, seed=9))
    s.append(shine(u, W, H, dur="8s", begin="1s"))
    s.append("</g>" + close())
    return "".join(s)


def langs_svg(d, stamp):
    W, H, u = 460, 210, "lg"
    s = [svg_open(W, H, "Most used languages", ("orb900", "orb700", "mono400", "mono700"))]
    s.append("<defs>" + neon_defs(u, CYAN, PURPLE) + f'<clipPath id="{u}C"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs><g clip-path="url(#{u}C)">')
    s.append(frame(u, W, H, begin=".8s"))
    s.append(header(u, 22, 36, "LANGUAGE LOADOUT", CYAN, 14))
    langs = sorted(d["languages"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs) or 1
    top = langs[:5]
    rest = total - sum(v for _, v in top)
    if rest / total >= 0.005:
        top.append(("Other", rest))
    if not top:
        top = [("No data yet", 0)]
    s.append(f'<text x="438" y="36" text-anchor="end" class="m" font-size="10" fill="{MUTED}">by bytes · own repos</text>')
    # stacked bar
    x = 22
    for i, (name, v) in enumerate(top):
        w = 416 * v / total
        c = LANG_COLORS.get(name, CYCLE[i % len(CYCLE)])
        s.append(f'<rect x="{x:.1f}" y="50" width="{max(w,0):.1f}" height="8" fill="{c}"/>')
        x += w
    s.append('<rect x="22" y="50" width="416" height="8" rx="4" fill="none" stroke="#000" stroke-opacity=".3"/>')
    for i, (name, v) in enumerate(top):
        y = 80 + i * 21
        pct = 100 * v / total
        c = LANG_COLORS.get(name, CYCLE[i % len(CYCLE)])
        bw = 220 * pct / 100
        s.append(f'<circle cx="27" cy="{y-4}" r="4" fill="{c}"/>')
        s.append(f'<text x="38" y="{y}" class="m" font-weight="700" font-size="11.5" fill="{TEXT}">{esc(name)}</text>')
        s.append(f'<rect x="160" y="{y-8}" width="220" height="6" rx="3" fill="{EDGE}"/>')
        s.append(f'<rect x="160" y="{y-8}" width="{max(bw,1.5):.1f}" height="6" rx="3" fill="{c}"><animate attributeName="opacity" values=".7;1;.7" dur="2.4s" begin="{i*.3}s" repeatCount="indefinite"/></rect>')
        s.append(f'<text x="438" y="{y}" text-anchor="end" class="m" font-weight="700" font-size="11" fill="{c}">{pct:.1f}%</text>')
    s.append(f'<text x="22" y="{H-14}" class="m" font-size="9.5" fill="{MUTED}">// loadout.equip() <tspan fill="{CYAN}">▌<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></tspan></text>')
    s.append(shine(u, W, H, dur="8s", begin="3s"))
    s.append("</g>" + close())
    return "".join(s)


def main():
    if "--seed" in sys.argv:
        d = json.load(open(sys.argv[sys.argv.index("--seed") + 1]))
    else:
        d = fetch()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    open(os.path.join(ASSETS, "stats.svg"), "w").write(stats_svg(d, stamp))
    open(os.path.join(ASSETS, "langs.svg"), "w").write(langs_svg(d, stamp))
    print(json.dumps({k: v for k, v in d.items() if k != "languages"}))


if __name__ == "__main__":
    main()

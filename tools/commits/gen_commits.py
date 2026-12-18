#!/usr/bin/env python3
"""COMMITS.EXE — contribution grid pulled into a ray-traced black hole.
usage: gen_commits.py --user sayanm24 --out commits.svg   (GITHUB_TOKEN env → real data, else synthetic)
stdlib only, so it runs as-is in GitHub Actions."""
import argparse, base64, json, math, os, random, urllib.request
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE if os.path.isdir(os.path.join(HERE, "assets")) else os.path.dirname(HERE)
L = 16.0                       # loop length (s)
CX, CY, ROLL = 500.0, 190.0, -7.0
SPR_W, SPR_H = 550.0, 300.0    # sprite display size (sprite px * 0.5)
PANEL = (20, 84, 960, 216)     # x, y, w, h
LEVEL_COL = ["#0b1826", "#0f3a5c", "#1b6699", "#e0782c", "#ffae5c"]
HOT1, HOT2 = "#ff9a3c", "#ffe9c7"


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


# ---------------- data ----------------
def fetch(user, token):
    q = {"query": 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions '
                  'weeks{contributionDays{date contributionCount contributionLevel}}}}}}', "variables": {"u": user}}
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps(q).encode(),
                                 headers={"Authorization": "bearer " + token, "Content-Type": "application/json"})
    cal = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    lv = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    weeks = [[(d["contributionCount"], lv[d["contributionLevel"]]) for d in w["contributionDays"]] for w in cal["weeks"]]
    return cal["totalContributions"], weeks[-53:]


def synthetic():
    rnd = random.Random(7); weeks = []; tot = 0
    for w in range(53):
        days = []
        for d in range(7 if w < 52 else 4):
            act = rnd.random() < (0.25 + 0.5 * (w / 52) ** 2)
            c = rnd.choice([1, 1, 2, 3, 5, 8, 13]) if act else 0
            tot += c; days.append((c, 0 if c == 0 else 1 if c < 3 else 2 if c < 5 else 3 if c < 9 else 4))
        weeks.append(days)
    return tot, weeks


# ---------------- black hole screen map ----------------
def load_map():
    lines = open(os.path.join(ROOT, "assets", "bh_map.txt")).read().split("\n")
    NR, NPH, RIN, ROUT, W, H = lines[0].split()
    NR, NPH, RIN, ROUT, W, H = int(NR), int(NPH), float(RIN), float(ROUT), int(W), int(H)
    m = {}
    for l in lines[1:]:
        if l:
            a = l.split(); m[(int(a[0]), int(a[1]))] = (float(a[2]), float(a[3]), float(a[4]))
    cr, sr = math.cos(math.radians(ROLL)), math.sin(math.radians(ROLL))
    sx, sy = SPR_W / W, SPR_H / H

    def to_svg(px, py):
        x, y = (px - W / 2) * sx, (py - H / 2) * sy
        return CX + x * cr - y * sr, CY + x * sr + y * cr

    # table of screen points per (radius bin, angle bin); fill small gaps, median-smooth outliers
    T = [[None] * NPH for _ in range(NR)]
    for (a, b), v in m.items():
        if 0 <= a < NR: T[a][b] = v
    for a in range(NR):
        row = T[a]; valid = [i for i in range(NPH) if row[i]]
        if not valid: continue
        filled = list(row)
        for i in range(NPH):
            if row[i]: continue
            lo = next((k for k in range(1, 7) if row[(i - k) % NPH]), None); hi = next((k for k in range(1, 7) if row[(i + k) % NPH]), None)
            if lo and hi:
                p0, p1, w = row[(i - lo) % NPH], row[(i + hi) % NPH], lo / (lo + hi)
                filled[i] = tuple(p0[j] + (p1[j] - p0[j]) * w for j in range(3))
        sm = list(filled)
        for i in range(NPH):
            if not filled[i]: continue
            win = [filled[(i + k) % NPH] for k in range(-4, 5) if filled[(i + k) % NPH]]
            sm[i] = tuple(sorted(q[j] for q in win)[len(win) // 2] for j in range(3))
        T[a] = sm

    def look(r, ph):
        """screen point + doppler g for disk radius r, angle ph (rad); None if hidden."""
        rf = min(max((r - RIN) / (ROUT - RIN) * NR - 0.5, 0), NR - 1.001)
        pf = ((ph + math.pi) % (2 * math.pi)) / (2 * math.pi) * NPH - 0.5
        r0, p0 = int(rf), math.floor(pf); fr, fp = rf - r0, pf - p0
        acc = [0, 0, 0]; wt = 0
        for dr, wr in ((0, 1 - fr), (1, fr)):
            for dp, wp in ((0, 1 - fp), (1, fp)):
                q = T[min(r0 + dr, NR - 1)][(p0 + dp) % NPH]
                if q and wr * wp > 0:
                    for j in range(3): acc[j] += q[j] * wr * wp
                    wt += wr * wp
        if wt < 0.35: return None
        x, y = to_svg(acc[0] / wt, acc[1] / wt); return x, y, acc[2] / wt
    return look, RIN, ROUT


def f1(v): return ("%.1f" % v).rstrip("0").rstrip(".")


# ---------------- svg ----------------
def build(user, total, weeks, out):
    look, RIN, ROUT = load_map()
    rnd = random.Random(42)
    P = []
    vb_y, vb_h = 34, 296
    font_t, font_m = b64(os.path.join(ROOT, "fonts", "silkscreen-latin-700-normal.woff2")), b64(os.path.join(ROOT, "fonts", "jetbrains-mono-latin-400-normal.woff2"))
    P.append(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 {vb_y} 1000 {vb_h}" width="1000" height="{vb_h}" role="img" aria-label="{user} contribution graph pulled into a ray-traced black hole">')
    P.append('<style>@font-face{font-family:SK;src:url(data:font/woff2;base64,' + font_t + ')}@font-face{font-family:JB;src:url(data:font/woff2;base64,' + font_m + ')}'
             '.t{font-family:SK,monospace;font-weight:700}.m{font-family:JB,monospace}</style>')
    px, py, pw, ph = PANEL
    P.append(f'''<defs>
<linearGradient id="bd" x1="0" x2="1"><stop offset="0" stop-color="#ff8c2a"/><stop offset=".5" stop-color="#1d5f8f"/><stop offset="1" stop-color="#ff8c2a"/></linearGradient>
<clipPath id="pc"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14"/></clipPath>
<pattern id="sl" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" opacity=".55"/></pattern>
<filter id="gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6"/></filter>
<filter id="gs" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="2.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<radialGradient id="hs"><stop offset="0" stop-color="#fff6e0"/><stop offset=".4" stop-color="#ffc46b" stop-opacity=".8"/><stop offset="1" stop-color="#ff7a1a" stop-opacity="0"/></radialGradient>''')

    # shared accretion spirals (relative to entry point)
    variants = [(r, -math.pi + d) for r, d in ((18.0, .06), (17.1, .16), (16.2, .26), (15.3, .36), (14.4, .46), (13.5, .56))] + \
               [(r, d) for r, d in ((18.0, .06), (17.1, .16), (16.2, .26), (15.3, .36), (14.4, .46), (13.5, .56))]
    entries = []
    for vi, (re, pe) in enumerate(variants):
        n = 70; pts = []; ph_acc = 0.0
        rs = [re - (re - (RIN + 0.25)) * (s / n) ** 1.25 for s in range(n + 1)]
        w = [r ** -1.5 for r in rs]; tw = sum(w)
        for s in range(n + 1):
            ph_acc += w[s] / tw * 2 * math.pi * 1.3
            p = look(rs[s], pe + ph_acc)
            if p: pts.append(p)
        ex, ey = pts[0][0], pts[0][1]; entries.append((ex, ey))
        d = "M0,0h.01" + "".join(f"L{f1(x - ex)},{f1(y - ey)}" for x, y, _ in pts[1:])
        P.append(f'<path id="sp{vi}" d="{d}"/>')
    P.append('</defs>')

    # panel
    P.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="#05090f"/>')
    P.append('<g clip-path="url(#pc)">')
    P.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="#003153" opacity=".16"/>')
    st = []
    for i in range(150):
        x, y = rnd.uniform(px, px + pw), rnd.uniform(py, py + ph); r = rnd.choice([.45, .55, .7, .9, 1.1])
        o = rnd.uniform(.25, .9)
        if i % 6 == 0:
            st.append(f'<circle cx="{f1(x)}" cy="{f1(y)}" r="{r}" fill="#fff" opacity="{o:.2f}"><animate attributeName="opacity" values="{o:.2f};.08;{o:.2f}" dur="{rnd.uniform(2.5,6):.1f}s" begin="-{rnd.uniform(0,6):.1f}s" repeatCount="indefinite"/></circle>')
        else:
            st.append(f'<circle cx="{f1(x)}" cy="{f1(y)}" r="{r}" fill="#{rnd.choice(["fff","dbe9f7","bcd7ef","ffe2c4"])}" opacity="{o:.2f}"/>')
    P.append("".join(st))
    P.append('</g>')
    # header / footer text
    P.append(f'<text x="44" y="114" class="t" font-size="15" fill="#ff8c2a">//</text><text x="68" y="114" class="t" font-size="15" fill="#eef4fb" letter-spacing="1">COMMITS.EXE</text>')
    P.append('<text x="44" y="133" class="m" font-size="10" fill="#7fa3c4">// gravity always wins</text>')
    tot_txt = f"{total:,} contributions"
    P.append(f'<text x="44" y="262" class="t" font-size="13" fill="#ffa040" filter="url(#gs)">{tot_txt}</text>')
    lx = 700
    P.append(f'<text x="{f1(lx)}" y="261" class="m" font-size="9.5" fill="#5f84a6">last 12 months · less</text>')
    for i, c in enumerate(LEVEL_COL):
        P.append(f'<rect x="{f1(lx + 127 + i*10)}" y="253" width="7.5" height="7.5" rx="1.5" fill="{c}"/>')
    P.append(f'<text x="{f1(lx + 180)}" y="261" class="m" font-size="9.5" fill="#5f84a6">more</text>')
    P.append(f'<text x="44" y="288" class="m" font-size="10" fill="#5f84a6">&gt; git push --into singularity <tspan fill="#ff9a3c">[ ACCRETING ]</tspan></text>')

    # black hole: back layer inside the panel window, near-side disk drawn over the frame (pops out)
    spr = lambda f: (f'<g transform="rotate({ROLL} {CX} {CY})"><image x="{CX-SPR_W/2}" y="{CY-SPR_H/2}" width="{SPR_W}" height="{SPR_H}" '
                     f'xlink:href="data:image/webp;base64,{b64(os.path.join(ROOT, "assets", f))}"/></g>')
    P.append(spr("bh.webp"))
    P.append(f'<rect x="{px+.5}" y="{py+.5}" width="{pw-1}" height="{ph-1}" rx="14" fill="none" stroke="url(#bd)" stroke-width="1.4" opacity=".9"/>')
    P.append('<g style="filter:drop-shadow(0 6px 6px rgba(0,0,0,.55))">' + spr("bh_front.webp") + '</g>')

    # orbiting hot spots (disk rotation; brightness follows doppler g)
    hs = []
    for r in (5.0, 5.6, 6.3, 7.1, 8.0, 9.2, 10.6, 12.2, 14.0, 16.0, 17.8):
        pts = []; ops = []
        for k in range(121):
            p = look(r, -math.pi + 2 * math.pi * k / 120)
            if p:
                pts.append(f"{f1(p[0])},{f1(p[1])}"); ops.append(max(0.0, min(1.0, 0.3 + 1.1 * (p[2] - 0.6))))
            else:
                pts.append(pts[-1] if pts else f"{CX},{CY}"); ops.append(0)
        per = 0.45 * r ** 1.5
        vals = ";".join(pts); ov = ";".join(f"{o:.2f}" for o in ops)
        for j in range(2 if r < 9 else 3):
            beg = -rnd.uniform(0, per); sz = rnd.uniform(0.7, 1.25) * (1.3 if r < 7 else 1.0)
            hs.append(f'<g opacity="0"><animateMotion values="{vals}" dur="{per:.2f}s" begin="{beg:.2f}s" repeatCount="indefinite" rotate="auto"/>'
                      f'<animate attributeName="opacity" values="{ov}" dur="{per:.2f}s" begin="{beg:.2f}s" repeatCount="indefinite"/>'
                      f'<ellipse rx="{f1(8*sz)}" ry="{f1(1.8*sz)}" fill="url(#hs)"/></g>')
    P.append('<g style="mix-blend-mode:screen">' + "".join(hs) + '</g>')

    # contribution squares
    pitch, cell = 9.6, 7.8
    gy0 = 194.0 - 3.5 * pitch
    nw = len(weeks); half = nw // 2
    sq = []
    for c, wk in enumerate(weeks):
        for rI, (cnt, lv) in enumerate(wk):
            left = c < half
            x0 = (40.0 + c * pitch if left else 960.0 - (nw - c) * pitch) + pitch / 2; y0 = gy0 + rI * pitch + pitch / 2
            vi = (rI + c) % 6 + (0 if left else 6); ex, ey = entries[vi]
            far = (half - 1 - c) / max(1, half - 1) if left else (c - half) / max(1, nw - 1 - half)
            td = 0.7 + far * 7.6 + rI * 0.05 + rnd.uniform(0, 0.3)
            tf, te = td + 1.5, td + 3.9
            tr = 13.3 + (abs(c - half) / max(1, half)) * 1.6 + rI * 0.03
            k = lambda t: f"{t / L:.3f}"
            cx1, cy1 = x0 + (ex - x0) * 0.55, y0 - 10 - rnd.uniform(0, 26)
            base = LEVEL_COL[lv]
            o_on = "1" if lv else ".85"
            sq.append(
                f'<g><animateMotion path="M{f1(x0)},{f1(y0)}Q{f1(cx1)},{f1(cy1)} {f1(ex)},{f1(ey)}" dur="{L}s" repeatCount="indefinite" calcMode="spline" '
                f'keyPoints="0;0;1;1;0;0" keyTimes="0;{k(td)};{k(tf)};{k(tr-.06)};{k(tr)};1" keySplines="0 0 1 1;.55 0 1 1;0 0 1 1;0 0 1 1;0 0 1 1"/>'
                f'<g><animateMotion dur="{L}s" repeatCount="indefinite" rotate="auto" calcMode="spline" keyPoints="0;0;1;1;0;0" '
                f'keyTimes="0;{k(tf)};{k(te)};{k(tr-.06)};{k(tr)};1" keySplines="0 0 1 1;.45 0 .95 .7;0 0 1 1;0 0 1 1;0 0 1 1"><mpath xlink:href="#sp{vi}"/></animateMotion>'
                f'<rect x="{-cell/2}" y="{-cell/2}" width="{cell}" height="{cell}" rx="1.4" fill="{base}">'
                f'<animate attributeName="fill" dur="{L}s" repeatCount="indefinite" values="{base};{base};{HOT1};{HOT2};#fff;#fff;{base};{base}" '
                f'keyTimes="0;{k(td+0.9)};{k(td+2.2)};{k(te-0.4)};{k(te)};{k(tr)};{k(tr+0.45)};1"/>'
                f'<animate attributeName="opacity" dur="{L}s" repeatCount="indefinite" values="{o_on};{o_on};1;.55;0;0;1;{o_on};{o_on}" '
                f'keyTimes="0;{k(td)};{k(tf)};{k(te-0.12)};{k(te)};{k(tr)};{k(tr+0.25)};{k(tr+0.45)};1"/>'
                f'<animateTransform attributeName="transform" type="scale" dur="{L}s" repeatCount="indefinite" values="1 1;1 1;.8 .6;.9 .32;.8 .14;.15 .15;1.35 1.35;1 1;1 1" '
                f'keyTimes="0;{k(td+0.8)};{k(tf)};{k(te-1.0)};{k(te)};{k(tr)};{k(tr+0.25)};{k(tr+0.45)};1"/></rect></g></g>')
    P.append('<g style="mix-blend-mode:screen">' + "".join(sq) + '</g>')
    P.append('</svg>')
    with open(out, "w") as f:
        f.write("".join(P))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--user", default="sayanm24"); ap.add_argument("--out", default="commits.svg"); ap.add_argument("--synthetic", action="store_true")
    a = ap.parse_args()
    tok = os.environ.get("GITHUB_TOKEN")
    total, weeks = fetch(a.user, tok) if tok and not a.synthetic else synthetic()
    build(a.user, total, weeks, a.out)
    print("wrote", a.out, os.path.getsize(a.out), "bytes,", total, "contributions")

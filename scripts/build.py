"""Draws the README cards (assets/*.svg) and refreshes the numbers in README.md.

With GITHUB_TOKEN set (GitHub does this for you) it uses live data.
Without it, it uses scripts/snapshot.json. No extra packages needed.
"""
import json, os, re, urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

# ---------------- EDIT ME ----------------
USER = "wassamk"
NAME = "Wassam Khan"
BIO = "Techxican"
PROJECTS = [  # name must match the repo name on GitHub
    {"name": "Algolens", "lines": ["A webapp that visualises how", "CS and AI/ML algorithms work."],
     "short": ["A webapp that visualises", "how algorithms work"]},
    {"name": "ChatApp", "lines": ["A simple texting app to chat", "in realtime and share pictures."]},
]
# The pixel character. "#" = filled square, "." = empty. 5 x 5.
CHARACTER = ["##.##",
             ".#.#.",
             ".###.",
             ".....",
             "....."]
CHARACTER_COLOR = "#d2c56b"
# -----------------------------------------

ROOT = Path(__file__).resolve().parent.parent
SNAP = ROOT / "scripts" / "snapshot.json"
FONT = "'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Consolas,'Liberation Mono',monospace"
MINT, PALE, LINE = "#5eeabf", "#ccffec", "#2a8a6c"
W = 1168

QUERY = """query($u:String!){user(login:$u){
 followers{totalCount}
 repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount nodes{
  name isFork stargazerCount forkCount pushedAt
  languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
 contributionsCollection{contributionCalendar{totalContributions
  weeks{contributionDays{weekday contributionLevel}}}}}}"""


def fetch(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        {"Authorization": f"Bearer {token}", "User-Agent": USER})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return parse(body["data"]["user"], datetime.now(timezone.utc))


def parse(u, now):
    repos = u["repositories"]["nodes"]
    sizes, colors, projects = {}, {}, {}
    for r in repos:
        edges = r["languages"]["edges"]
        for e in edges:
            colors[e["node"]["name"]] = e["node"]["color"] or MINT
        # skip forks and this profile repo, so its script doesn't count as your stack
        if not r["isFork"] and r["name"].lower() != USER.lower():
            for e in edges:
                n = e["node"]["name"]
                sizes[n] = sizes.get(n, 0) + e["size"]
        total = sum(e["size"] for e in edges)
        days = (now - datetime.fromisoformat(r["pushedAt"].replace("Z", "+00:00"))).days
        projects[r["name"].lower()] = {
            "stars": r["stargazerCount"], "forks": r["forkCount"],
            "lang": edges[0]["node"]["name"] if edges else "Code",
            "pct": round(100 * edges[0]["size"] / total) if total else None,
            "updated": "updated today" if days < 1 else f"updated {days}d ago"}
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda x: -x[1])[:5]
    cal = u["contributionsCollection"]["contributionCalendar"]
    levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    weeks = []
    for w in cal["weeks"]:
        col = [None] * 7
        for d in w["contributionDays"]:
            col[d["weekday"]] = levels.index(d["contributionLevel"])
        weeks.append(col)
    return {"followers": u["followers"]["totalCount"], "repos": u["repositories"]["totalCount"],
            "stars": sum(r["stargazerCount"] for r in repos),
            "contributions": cal["totalContributions"],
            "languages": [[n, round(100 * s / total), colors[n]] for n, s in top],
            "projects": projects, "weeks": weeks}


def text(x, y, s, size, fill=MINT, weight=600, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" {extra}>{escape(str(s))}</text>'


def box(x, y, w, h, r=22, op=.72):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="#04100f" fill-opacity="{op}" stroke="{LINE}" stroke-width="2"/>'


def card(name, h, body, label, css=""):
    glow = lambda i, c, o: (f'<radialGradient id="{i}"><stop stop-color="{c}" stop-opacity="{o}"/>'
                            f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="{escape(label, True)}" font-family="{FONT}">
<style>
@keyframes grow{{from{{transform:scaleX(0)}}}}
@keyframes show{{from{{opacity:0}}}}
@keyframes blink{{50%{{opacity:0}}}}
@keyframes drift{{50%{{transform:translateX(60px)}}}}
.bar{{transform-box:fill-box;transform-origin:left;animation:grow 1.2s cubic-bezier(.2,.8,.2,1) backwards}}
.show{{animation:show .6s ease-out backwards}}
.blink{{animation:blink 1.2s steps(1) infinite}}
.drift{{animation:drift 9s ease-in-out infinite}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
<linearGradient id="bg" x2="1" y2="1"><stop stop-color="#12473a"/><stop offset=".5" stop-color="#164a40"/><stop offset="1" stop-color="#1d5a4b"/></linearGradient>
{glow("g1", "#36b48b", .8)}{glow("g2", "#20777a", .75)}{glow("g3", "#31609f", .9)}{glow("g4", "#3a4f7c", .7)}
<clipPath id="c"><rect width="{W}" height="{h}" rx="26"/></clipPath>
</defs>
<g clip-path="url(#c)"><rect width="{W}" height="{h}" fill="url(#bg)"/>
<g class="drift"><ellipse cx="205" cy="{h*.1:.0f}" rx="210" ry="{h*.36:.0f}" fill="url(#g1)"/></g>
<ellipse cx="880" cy="{h*.2:.0f}" rx="380" ry="{h*.45:.0f}" fill="url(#g2)"/>
<ellipse cx="790" cy="{h}" rx="330" ry="{h*.3:.0f}" fill="url(#g3)"/>
<ellipse cx="{W}" cy="{h*.85:.0f}" rx="200" ry="{h*.42:.0f}" fill="url(#g4)"/></g>
<rect x="1" y="1" width="{W-2}" height="{h-2}" rx="25" fill="none" stroke="{LINE}" stroke-width="2"/>
{body}
</svg>
'''
    (ROOT / "assets" / f"{name}.svg").write_text(svg, encoding="utf-8")


def cells(x, y, s, sy=None):
    sy = sy or s
    return "".join(f'<rect x="{x+c*s:g}" y="{y+r*sy:g}" width="{s+.3:g}" height="{sy+.3:g}"/>'
                   for r, row in enumerate(CHARACTER) for c, ch in enumerate(row) if ch == "#")


def hero(d):
    chips = "".join(box(61 + i*171, 225, 150, 38, 19, .3).replace("#04100f", "#5a7a78") +
                    text(82 + i*171, 251, n, 17, PALE, 700) for i, (n, *_) in enumerate(d["languages"][:4]))
    card("hero", 324, box(35, 35, 1098, 254, 28) + f'''
<clipPath id="a"><circle cx="130" cy="126" r="60"/></clipPath>
<circle cx="130" cy="126" r="60" fill="#eeeeec"/><g clip-path="url(#a)" fill="{CHARACTER_COLOR}">{cells(77.5, 74, 21)}</g>
<circle cx="130" cy="126" r="64" fill="none" stroke="#2fb592" stroke-width="3"/>
<path d="M226 101Q392 51 557 104" fill="none" stroke="#2fb592" stroke-opacity=".5" stroke-width="2" pathLength="1" class="draw"/>
<circle cx="998" cy="158" r="42" fill="none" stroke="#2fb592" stroke-opacity=".15" stroke-width="2"/>
<g class="orbit"><circle cx="1063" cy="119" r="6" fill="#2fb592" fill-opacity=".8"/></g>
{text(226, 93, "@" + USER, 16, MINT, 800, 'letter-spacing="3.4"')}
{text(225, 165, NAME, 60, PALE, 900, 'letter-spacing="-1.5"')}
{text(228, 202, BIO, 21, MINT, 500)}{chips}''', f"{NAME}, @{USER}, {BIO}",
         ".draw{stroke-dasharray:1;animation:draw 1.6s ease-out backwards}@keyframes draw{from{stroke-dashoffset:1}}"
         ".orbit{transform-origin:998px 158px;animation:orbit 14s linear infinite}@keyframes orbit{to{transform:rotate(360deg)}}")


def character():
    dots = cells(45, 28, 61, 42)
    (ROOT / "assets" / "character.svg").write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 392 257" width="784" height="514" role="img" aria-label="Pixel character of {escape(NAME, True)}">
<style>.scan{{animation:s 4.5s ease-in-out infinite}}@keyframes s{{0%{{transform:translateX(-160px)}}70%,to{{transform:translateX(420px)}}}}
.in{{animation:i 1.4s ease-out backwards}}@keyframes i{{from{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><pattern id="p" width="5.08" height="5.08" x="45" y="28" patternUnits="userSpaceOnUse"><rect width="5.08" height="5.08" fill="#000"/><circle cx="2.54" cy="2.54" r="1.9" fill="#fff"/></pattern>
<mask id="m"><g fill="url(#p)">{dots}</g></mask>
<linearGradient id="l"><stop stop-color="#fffbd0" stop-opacity="0"/><stop offset=".5" stop-color="#fffbd0" stop-opacity=".85"/><stop offset="1" stop-color="#fffbd0" stop-opacity="0"/></linearGradient></defs>
<rect width="392" height="257" rx="16" fill="#030a10"/>
<g mask="url(#m)" class="in"><rect width="392" height="257" fill="{CHARACTER_COLOR}" fill-opacity=".85"/><rect class="scan" x="-10" width="130" height="257" fill="url(#l)"/></g>
</svg>
''', encoding="utf-8")


def highlights(d):
    active = sum(1 for w in d["weeks"] for v in w if v)
    p = PROJECTS[0]
    items = [(d["languages"][0][0], [f'{d["repos"]} public repositories'], "#4fe0b0"),
             (p["name"], p["short"], "#3fd3dc"),
             ("Impact", [f'{d["stars"]} stars · {active} active days'], "#5b7cf0")]
    b = text(40, 60, "HIGHLIGHTS", 16, MINT, 900, 'letter-spacing="4"')
    for i, (t, ls, c) in enumerate(items):
        x = 38 + i*371
        b += (f'<g class="show" style="animation-delay:{i*.2:.1f}s">' + box(x, 82, 349, 131) +
              f'<rect x="{x-1}" y="112" width="6" height="70" rx="3" fill="{c}"/>' + text(x+32, 135, t, 23, PALE, 800) +
              "".join(text(x+32, 167 + j*24, s, 18.5, MINT, 500) for j, s in enumerate(ls)) + "</g>")
    card("highlights", 244, b, "Highlights")


def projects(d):
    b = (f'<g font-family="{MONO}">' + text(38, 55, "PROJECTS.LIST", 15, MINT, 700, 'letter-spacing="3"') +
         text(244, 55, "./projects.sh --all", 15, MINT, 500) +
         text(W-38, 55, f"{len(PROJECTS)} projects", 15, MINT, 500, 'text-anchor="end"') +
         f'<path d="M38 71H{W-38}" stroke="{LINE}" stroke-width="2"/>')
    colors = {n: c for n, _, c in d["languages"]}
    for i, p in enumerate(PROJECTS[:2]):
        x, q = 38 + i*556, d["projects"].get(p["name"].lower(), {})
        lang, pct, circ = q.get("lang", "Code"), q.get("pct"), 2*3.14159*33
        part = circ * (pct if pct is not None else 77) / 100
        lab = f"{pct}%" if pct is not None else "TS"
        b += (box(x, 119, 536, 218, 14) + f'<path d="M{x} 157h536" stroke="{LINE}" stroke-opacity=".6"/>' +
              text(x+24, 145, "› " + p["name"], 14, MINT, 700) + f'<circle cx="{x+514}" cy="138" r="5" fill="#3fb950"/>' +
              text(x+24, 197, p["name"], 23, PALE, 800) +
              f'<rect class="blink" x="{x+38+len(p["name"])*14}" y="196" width="12" height="3" fill="{MINT}"/>' +
              "".join(text(x+24, 224 + j*22, s, 15.5, MINT, 600) for j, s in enumerate(p["lines"])) +
              f'<rect x="{x+24}" y="268" width="{len(lang)*9+30}" height="26" rx="13" fill="{LINE}" fill-opacity=".35" stroke="{LINE}"/>' +
              text(x+39, 286, lang, 14, MINT, 600) + f'<circle cx="{x+30}" cy="316" r="4" fill="{colors.get(lang, MINT)}"/>' +
              text(x+44, 321, f'★ {q.get("stars", 0)}  {q.get("updated", "")}', 14, MINT, 500) +
              f'<g fill="none" stroke-width="13" transform="rotate(-90 {x+474} 242)"><circle cx="{x+474}" cy="242" r="33" stroke="#e8df55"/>'
              f'<circle cx="{x+474}" cy="242" r="33" stroke="{colors.get(lang, "#3178c6")}" stroke-dasharray="{part:.1f} {circ:.1f}"/></g>' +
              text(x+474, 247, lab, 14, PALE, 800, 'text-anchor="middle"'))
    card("projects", 370, b + "</g>", "Projects: " + ", ".join(p["name"] for p in PROJECTS))


def signal(d):
    items = [("Stars", d["stars"], "#5eeabf"), ("Contributions", d["contributions"], "#9a63f0"),
             ("Repos", d["repos"], "#5b86f5"), ("Followers", d["followers"], "#45d6e3")]
    top = max(v for _, v, _ in items) or 1
    b = box(37, 35, 1092, 280, 28) + text(61, 84, "Profile Signal", 37, PALE, 900, 'letter-spacing="-.6"') + \
        text(64, 113, "Live GitHub stats, refreshed daily", 18.5, MINT, 700, 'letter-spacing="1"') + \
        f'<circle class="blink" cx="1101" cy="55" r="6" fill="#2fb592"/>'
    for i, (l, v, c) in enumerate(items):
        x = 46 + i*277
        b += (box(x, 124, 246, 166, 26, .6) + text(x+30, 171, l, 19, MINT, 700, 'letter-spacing=".6"') +
              text(x+30, 224, f"{v:,}", 46, c, 800) + f'<rect x="{x+30}" y="252" width="185" height="10" rx="5" fill="#fff" fill-opacity=".12"/>'
              f'<rect class="bar" style="animation-delay:{i*.15:.2f}s" x="{x+30}" y="252" width="{max(15, 185*v/top):.0f}" height="10" rx="5" fill="{c}"/>')
    card("signal", 352, b, ", ".join(f"{v} {l.lower()}" for l, v, _ in items))


def stack(d):
    b = box(37, 35, 1092, 305, 28) + text(61, 83, "Language Stack", 37, PALE, 900, 'letter-spacing="-.6"') + \
        text(64, 114, "Repository-weighted technologies", 18.5, MINT, 700, 'letter-spacing="1"') + \
        text(930, 84, "> stack.scan", 19, MINT, 600) + f'<rect class="blink" x="1067" y="85" width="9" height="2.5" fill="{MINT}"/>'
    for i, (n, p, c) in enumerate(d["languages"]):
        y = i*43.4
        b += (f'<circle cx="73" cy="{145+y:.1f}" r="7" fill="{c}"/>' + text(97, f"{152+y:.1f}", n, 19, PALE, 800) +
              text(415, f"{152+y:.1f}", f"{p}%", 19, c, 700, 'text-anchor="end"') +
              f'<rect x="448" y="{139+y:.1f}" width="633" height="12" rx="6" fill="#fff" fill-opacity=".15"/>'
              f'<rect class="bar" style="animation-delay:{i*.15:.2f}s" x="448" y="{139+y:.1f}" width="{max(26, 6.33*p):.0f}" height="12" rx="6" fill="{c}"/>')
    card("stack", 378, b, ", ".join(f"{n} {p}%" for n, p, _ in d["languages"]))


def activity(d):
    ops = [.13, .4, .58, .78, 1]
    sq = lambda x, y, s, v, e="": f'<rect x="{x:.1f}" y="{y}" width="{s}" height="{s}" rx="3" fill="{MINT}" fill-opacity="{ops[v]}"{e}/>'
    b = box(37, 35, 1092, 241, 28) + text(61, 83, "Contribution Activity", 37, PALE, 900, 'letter-spacing="-.6"') + \
        text(64, 114, f'{d["contributions"]:,} contributions in the last year', 18.5, MINT, 700, 'letter-spacing=".6"') + \
        text(852, 98, "Less", 15) + "".join(sq(890 + i*20.4, 86, 14, i) for i in range(5)) + text(1000, 98, "More", 15)
    for i, w in enumerate(d["weeks"]):
        b += f'<g class="show" style="animation-delay:{i*.07:.2f}s">' + \
             "".join(sq(62 + i*19.05, 136 + j*19, 15, v) for j, v in enumerate(w) if v is not None) + "</g>"
    b += '<rect class="sweep" x="62" y="133" width="3" height="135" fill="#3fc79f"/>'
    card("activity", 312, b, f'{d["contributions"]} contributions in the last year',
         ".sweep{opacity:0;animation:sweep 3.9s linear}@keyframes sweep{from{opacity:1}95%{opacity:1}to{opacity:0;transform:translateX(1010px)}}")


def readme(d):
    f = ROOT / "README.md"
    s = f.read_text(encoding="utf-8")
    vals = {k: f"{d[k]:,}" for k in ("followers", "repos", "stars", "contributions")}
    for n, p in d["projects"].items():
        vals[f"{n}-stars"], vals[f"{n}-forks"] = p["stars"], p["forks"]
    for k, v in vals.items():
        s = re.sub(rf"(<!--{re.escape(k)}-->).*?(<!--/-->)", rf"\g<1>{v}\g<2>", s)
    f.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    tok = os.environ.get("GITHUB_TOKEN")
    data = fetch(tok) if tok else json.loads(SNAP.read_text(encoding="utf-8"))
    if not data["languages"]:
        data["languages"] = [["Code", 100, MINT]]
    (ROOT / "assets").mkdir(exist_ok=True)
    hero(data); character(); highlights(data); projects(data); signal(data); stack(data); activity(data); readme(data)
    print("done")

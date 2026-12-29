"""Draws the career map in assets/ and points README.md at it. To add a project, add a line to NODES and run:

    pip install fonttools brotli uharfbuzz
    python build_map.py FONT_DIR     # folder with the @fontsource .woff2 files

Text becomes outlines, because GitHub does not load fonts inside images.
"""
import sys, io, re, hashlib, pathlib
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
import uharfbuzz as hb

FONTS = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets"

# side, title, short date, when on the timeline (year, month), line below, id
NODES = [
    ("c", "Codeforces", "2018 to 2020", (2018, 11), "271 solved, peak 1622 (Expert)", "codeforces"),
    ("c", "Quera", "2022 to 2024", (2022, 8), "109 problems solved", "quera"),
    ("b", "GeekVP", "2021 to 2023", (2021, 8), "Django REST APIs and SQL schemas", "geekvp"),
    ("b", "Fabrinow", "2025 to 2026", (2025, 5), "Multi-tenant web app in Django", "fabrinow"),
    ("b", "Shenakht", "2026", (2026, 2), "Learning platform, about 1000 users", "shenakht"),
    ("b", "django-actlog", "Jul 2026", (2026, 7), "Event logging for Django, on PyPI", "actlog"),
    ("b", "TopicMail", "Dec 2026", (2026, 12), "Your Gmail as a Telegram group", "topicmail"),
    ("a", "TinyTimeTransformer", "Jun 2025", (2025, 6), "Small forecasting transformer", "ttt"),
    ("a", "Aladdin", "2025 to 2026", (2025, 8), "Assistant for email, tasks, meetings", "aladdin"),
    ("a", "EEGMamba", "Nov 2025", (2025, 11), "Emotion from EEG, for my MSc", "eeg"),
    ("a", "LangChain", "Dec 2025", (2025, 12), "Google Tasks toolkit, merged", "langchain"),
    ("a", "Shenakht AI", "2026", (2026, 2.5), "RAG chatbot and smart reports", "rag"),
    ("e", "BSc", "Sep 2018", (2018, 9), "Computer Engineering", "bsc"),
    ("e", "MSc", "Sep 2023", (2023, 9), "Computer Science", "msc"),
]
HEAD = {"b": "Backend", "a": "AI agents and ML", "c": "Algorithms", "e": "Education"}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
START, END = 2018.0, 2027.0
STEP = 2.2                          # seconds each stop is lit

THEMES = {
    "dark": dict(bg="#0f1419", card="#171e26", line="#2c3640", ink="#eef2f5", mute="#9aa7b3", b="#4cc3a0", a="#f2a65a", c="#82b4f5", e="#e893b5"),
    "light": dict(bg="#f8faf9", card="#ffffff", line="#cfd8d4", ink="#17211d", mute="#56645e", b="#0d7a5c", a="#b2560b", c="#1f5fae", e="#a5386a"),
}


class Face:
    def __init__(self, name):
        f = TTFont(FONTS / name); f.flavor = None
        buf = io.BytesIO(); f.save(buf)
        self.tt, self.gs, self.order = f, f.getGlyphSet(), f.getGlyphOrder()
        self.hb = hb.Font(hb.Face(buf.getvalue())); self.upm = f["head"].unitsPerEm

    def run(self, text, size):
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(self.hb, b)
        s, x, pen = size / self.upm, 0, SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for i, p in zip(b.glyph_infos, b.glyph_positions):
            self.gs[self.order[i.codepoint]].draw(TransformPen(pen, (s, 0, 0, -s, (x + p.x_offset) * s, 0)))
            x += p.x_advance
        return pen.getCommands(), x * s


BOLD = Face("bricolage-grotesque-latin-700-normal.woff2")
BODY = Face("bricolage-grotesque-latin-400-normal.woff2")
MONO = Face("martian-mono-latin-400-normal.woff2")


def text(face, s, size, x, y, fill, anchor="start", extra=""):
    d, w = face.run(s, size)
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    return f'<path {extra} fill="{fill}" transform="translate({x:.1f} {y:.1f})" d="{d}"/>'


def when(n):
    return n[3][0] + (n[3][1] - 1) / 12


def build(theme, narrow):
    c, o = THEMES[theme], []
    seq = sorted(NODES, key=when); total = STEP * len(seq); slot = 100 / len(seq)
    idx = {n[5]: i for i, n in enumerate(seq)}
    NH, GAP = 60, 14
    if narrow:
        W, NW, M = 440, 372, 20
        root = (M, 20, W - 2 * M, 84)
    else:
        W, NW, M = 960, 286, 26
        root = (375, 0, 210, 104)
    pos, heads, y = {}, {}, 0
    if narrow:
        y = root[1] + root[3] + 26
        for side in "cbae":
            heads[side] = (W - M - NW, y + 16); y += 32
            for n in [n for n in NODES if n[0] == side]:
                pos[n[5]] = (W - M - NW, y); y += NH + 10
            y += 14
        ty = y + 40
    else:
        for side in "ba":
            x = M if side == "b" else W - M - NW
            heads[side] = (x, 46)
            for k, n in enumerate([n for n in NODES if n[0] == side]):
                pos[n[5]] = (x, 64 + k * 92.5)
        heads["c"], pos["codeforces"], pos["quera"] = (355, 46), (355, 64), (355, 64 + NH + GAP)   # above the name
        heads["e"] = (363, 344)                                   # and below it
        pos["bsc"], pos["msc"] = (355, 64 + 4 * (NH + GAP)), (355, 64 + 5 * (NH + GAP))
        root = (375, 218, 210, 92)
        ty = 64 + 6 * (NH + GAP) + 54
    H = ty + 40
    rx, ry, rw, rh = root
    width = lambda n: 250 if n[0] in "ce" and not narrow else NW

    # one lit window per stop; the resting state stays readable without animation
    css = [f".e{{opacity:.45}}.r,.l,.t{{opacity:0}}.e,.r,.l,.t{{animation:{total:g}s linear infinite}}.p{{animation:p {total:g}s cubic-bezier(.6,0,.2,1) infinite}}"]
    TX = lambda v: M + 14 + (v - START) / (END - START) * (W - 2 * M - 28)
    pk = []
    for i, n in enumerate(seq):
        a, b = i * slot, (i + 1) * slot
        f = 1.6
        css.append(f"@keyframes k{i}{{0%,{a:.2f}%{{opacity:0}}{a+f:.2f}%,{b-f:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}.k{i}{{animation-name:k{i}}}")
        pk.append(f"{a+f:.2f}%,{b-.3:.2f}%{{transform:translateX({TX(when(n)):.1f}px)}}")
    css.append(f"@keyframes p{{0%{{transform:translateX({TX(when(seq[0])):.1f}px)}}{''.join(pk)}100%{{transform:translateX({TX(when(seq[0])):.1f}px)}}}}")
    css.append(f".p{{transform:translateX({TX(when(seq[-1])):.1f}px)}}")
    css.append("@media (prefers-reduced-motion:reduce){.r,.l,.t,.p{animation:none}.last{opacity:1}}")

    title = "Map of Abtin Dahaei's work in backend, AI agents and algorithms, and studies"
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:g}" width="{W}" height="{H:g}" role="img" aria-label="{title}"><title>{title}</title><style>{"".join(css)}</style>')
    o.append(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1:g}" rx="14" fill="{c["bg"]}" stroke="{c["line"]}"/>')

    def edge(n):
        x, y = pos[n[5]]; cy = y + NH / 2
        if narrow:
            tx = M + {"c": 3, "b": 10, "a": 17, "e": 24}[n[0]]
            return f"M{tx} {ry+rh}V{cy-10:g}Q{tx} {cy:g} {tx+10} {cy:g}H{x}"
        if n[0] == "c":
            return f"M{W / 2:g} {ry:g}V{y + NH}"
        if n[0] == "e":
            return f"M{W / 2:g} {ry + rh:g}V{y}"
        x0, x1 = (rx, x + NW) if n[0] == "b" else (rx + rw, x)
        # leave the root spread out, so that the lines do not pile up
        k = [m for m in NODES if m[0] == n[0]].index(n)
        y0 = ry + rh / 2 + (k - 2) * 15; mx = (x0 + x1) / 2
        return f"M{x0} {y0:g}C{mx} {y0:g} {mx} {cy:g} {x1} {cy:g}"

    for n in seq:
        d, i = edge(n), idx[n[5]]
        o.append(f'<path d="{d}" fill="none" stroke="{c[n[0]]}" stroke-width="1.5" opacity=".45"/>')
        o.append(f'<path class="l k{i}" d="{d}" fill="none" stroke="{c[n[0]]}" stroke-width="3"/>')
    o.append(f'<rect x="{rx}" y="{ry:g}" width="{rw}" height="{rh}" rx="10" fill="{c["ink"]}"/>')
    cx = rx + rw / 2
    o.append(text(BOLD, "Abtin Dahaei", 33 if narrow else 28, cx, ry + rh / 2 + 2, c["bg"], "middle"))
    o.append(text(BODY, "Yerevan, Armenia", 16, cx, ry + rh / 2 + 27, c["bg"], "middle"))

    for side, (x, yy) in heads.items():
        at, anchor = (x, "start") if narrow or side in "be" else (x + NW, "end") if side == "a" else (W / 2, "middle")
        o.append(text(BOLD, HEAD[side], 21, at, yy, c[side], anchor))
    for n in seq:
        x, y = pos[n[5]]; i = idx[n[5]]
        o.append(f'<rect x="{x}" y="{y}" width="{width(n)}" height="{NH}" rx="8" fill="{c["card"]}" stroke="{c["line"]}"/>')
        last = " last" if i == len(seq) - 1 else ""
        o.append(f'<rect class="r k{i}{last}" x="{x}" y="{y}" width="{width(n)}" height="{NH}" rx="8" fill="none" stroke="{c[n[0]]}" stroke-width="2.5"/>')
        o.append(text(BOLD, n[1], 18, x + 14, y + 25, c["ink"]))
        o.append(text(MONO, n[2], 10.5, x + width(n) - 14, y + 24, c["mute"], "end"))
        o.append(text(BODY, n[4], 15.5, x + 14, y + 46, c["mute"]))

    o.append(f'<path d="M{M+14} {ty}H{W-M-14}" stroke="{c["line"]}" stroke-width="1.5"/>')
    for yr in range(2018, 2027):
        o.append(f'<path d="M{TX(yr):.1f} {ty-4}v8" stroke="{c["mute"]}"/>' + text(MONO, str(yr), 11, TX(yr), ty + 28, c["mute"], "middle" if narrow or yr > 2018 else "start"))
    for n in seq:
        o.append(f'<path d="M{TX(when(n)):.1f} {ty-8}v16" stroke="{c[n[0]]}" stroke-width="2.5"/>')
    o.append(f'<g class="p"><path d="M0 {ty-14}v26" stroke="{c["ink"]}" stroke-width="3" stroke-linecap="round"/>')
    for i, n in enumerate(seq):
        lab = f"{MONTHS[int(n[3][1]) - 1]} {n[3][0]}"
        edge_r = TX(when(n)) > W - M - 50
        last = " last" if i == len(seq) - 1 else ""
        o.append(text(MONO, lab, 12, 6 if edge_r else 0, ty - 23, c["ink"], "end" if edge_r else "middle", f'class="t k{i}{last}"'))
    o.append("</g></svg>")
    svg = "\n".join(o)
    # GitHub and browsers keep an old image for minutes, so each new drawing gets a new name
    stem = f"map-{theme}{'-narrow' if narrow else ''}"
    name = OUT / f"{stem}.{hashlib.sha256(svg.encode()).hexdigest()[:8]}.svg"
    for old in OUT.glob(f"{stem}.*svg"):
        old.unlink()
    name.write_text(svg); print(name.name, f"{W}x{H:g}")
    readme = OUT.parent / "README.md"
    readme.write_text(re.sub(rf"assets/{stem}\.(\w+\.)?svg", f"assets/{name.name}", readme.read_text()))


for t in THEMES:
    for nar in (False, True):
        build(t, nar)

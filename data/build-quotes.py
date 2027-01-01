"""Bake fresh/quotes.json into fresh/quotes.html (and the counts on the blog banner).

Run from anywhere:  python3 data/build-quotes.py
Add a quote: one line in fresh/quotes.json, then run this again.
  yours:      {"source": "me", "text": "...", "themes": ["Self"]}
  collected:  {"source": "Frieren", "who": "Himmel", "text": "...", "themes": ["Life and time"]}
Each quote has one or two themes, from THEMES below.
Optional on your own: "note" (shown after your name) and "re" (shown above the line).
"""
import json, re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE, BLOG = ROOT / "fresh/quotes.html", ROOT / "fresh/blog.html"
URL = "https://atharvk.pages.dev/fresh/quotes"
ME = "Atharv Khare"

quotes = json.loads((ROOT / "fresh/quotes.json").read_text(encoding="utf-8"))
mine = [q for q in quotes if q["source"] == "me"]
groups = {}
for q in quotes:
    if q["source"] != "me":
        groups.setdefault(q["source"], []).append(q)
kept = len(quotes) - len(mine)

# Permanent address per line of yours, made from its first words.
seen = set()
for q in mine:
    words = re.sub(r"[^a-z0-9 ]", "", q["text"].lower().replace("\n", " ")).split()
    n = 7
    while (slug := "-".join(words[:n])) in seen:
        n += 1
        if n > len(words) + 1:
            raise SystemExit(f"Duplicate quote: {q['text'][:60]}")
    seen.add(slug)
    q["id"] = slug


def size(t):
    return "short" if len(t) < 75 and "\n" not in t else "long" if len(t) > 230 else "mid"


def icon(name):
    return f'<span class="material-symbols-outlined" aria-hidden="true">{name}</span>'


TOOLS = (f'<span class="q-tools"><button type="button" class="q-copy" aria-label="Copy this quote" title="Copy">{icon("content_copy")}</button>'
         f'<button type="button" class="q-open" aria-label="Open this quote large" title="Open large">{icon("open_in_full")}</button></span>')

THEMES = ["The journey", "Life and time", "Self", "Courage and change", "Love and kindness",
          "Truth and wisdom", "Power and justice", "Pain and loss", "Solitude", "Happiness"]
for q in quotes:
    if not q.get("themes") or set(q["themes"]) - set(THEMES):
        raise SystemExit(f"Give this quote themes from {THEMES}: {q['text'][:60]}")


def themes(q):
    return f' data-themes="{escape("|".join(q["themes"]))}"'


SINGLES = "More anime"                       # sources with one line share a filter
order = sorted((g for g in groups.items() if len(g[1]) > 1), key=lambda g: -len(g[1]))
singles = [q for g in groups.values() if len(g) == 1 for q in g]
# Cloth colour of each source: hue, chroma. Anything not listed gets one from the same warm range.
DYE = {"Oregairu": (70, .05), "Other voices": (140, .022), "Attack on Titan": (108, .045), "Naruto": (52, .07),
       "Code Geass": (24, .05), "The Eminence in Shadow": (5, .022), "Clannad": (88, .065), SINGLES: (40, .035)}


def dye(s):
    h, c = DYE.get(s) or (20 + sum(map(ord, s)) * 37 % 110, .05)
    return f"--h:{h};--c:{c}"


def own(q, lacquer=False):
    re_ = f'<p class="q-re">{escape(q["re"])}</p>' if "re" in q else ""
    note = f'<span class="q-src">{escape(q["note"])}</span>' if "note" in q else ""
    return (f'<figure class="q q-own {size(q["text"])}{" lacquer" if lacquer else ""}" id="{q["id"]}" data-from="me"{themes(q)}>{re_}'
            f'<blockquote cite="{URL}#{q["id"]}">{escape(q["text"], quote=False)}</blockquote>'
            f'<figcaption><span class="q-sign"><a class="q-by" rel="author" href="#{q["id"]}" title="Link to this quote">{ME}</a>{note}</span>{TOOLS}</figcaption></figure>')


def other(q, s):
    src = ", ".join(x for x in ("" if q["source"] in ("Other voices", q["who"]) else q["source"], q.get("note")) if x)
    src = f'<span class="q-src">{escape(src)}</span>' if src else ""
    return (f'<figure class="q q-kept {size(q["text"])}" data-from="{escape(s)}"{themes(q)} style="{dye(s)}">'
            f'<blockquote>{escape(q["text"], quote=False)}</blockquote>'
            f'<figcaption><span class="q-sign"><span class="q-by">{escape(q["who"])}</span>{src}</span>{TOOLS}</figcaption></figure>')


def spread(*rows):
    """Mix several lists evenly so the wall shows every source early on."""
    at = [((i + .5) / len(r), n, x) for n, r in enumerate(rows) for i, x in enumerate(r)]
    return [x for _, _, x in sorted(at, key=lambda t: t[:2])]


shorts = [q["id"] for q in mine if size(q["text"]) == "short"]
lacquered = set(shorts[::2])
cards = spread([own(q, q["id"] in lacquered) for q in mine],
               *[[other(q, s) for q in g] for s, g in order],
               [other(q, SINGLES) for q in singles])

filters = [("", "All", len(quotes), ""), ("me", "By me", len(mine), "")] + [(s, s, len(g), dye(s)) for s, g in order]
if singles:
    filters.append((SINGLES, SINGLES, len(singles), dye(SINGLES)))

# Banner on the blog page: short lines of mine, a different one on each visit.
banner = [q["text"] for q in mine if 30 <= len(q["text"]) <= 125 and "\n" not in q["text"]]

parts = {
    "counts": f"{len(mine)} I wrote, {kept} I keep from others",
    "filters": "".join(
        f'<button type="button" data-from="{escape(k)}" aria-pressed="{str(not k).lower()}"'
        + (f' style="{st}"><i></i>' if st else ">") + f'{escape(label)} <b>{n}</b></button>' for k, label, n, st in filters),
    "themes": "".join(
        f'<button type="button" data-theme="{escape(t)}" aria-pressed="{str(not t).lower()}">{escape(t or "All")} <b>{sum(not t or t in q["themes"] for q in quotes)}</b></button>'
        for t in ["", *THEMES]),
    "wall": "\n".join(cards),
    "banner-quotes": '<script type="application/json" id="banner-quotes">' + json.dumps(banner, ensure_ascii=False).replace("</", "<\\/") + "</script>",
    "jsonld": '<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "CollectionPage", "name": f"Quotes by {ME}", "url": URL,
        "author": {"@type": "Person", "@id": "https://atharvk.pages.dev/#atharv", "name": ME, "url": "https://atharvk.pages.dev/",
                   "sameAs": ["https://github.com/1mystic", "https://linkedin.com/in/atharvkhare/"]},
        "hasPart": [{"@type": "Quotation", "text": q["text"], "url": f"{URL}#{q['id']}",
                     "creator": {"@id": "https://atharvk.pages.dev/#atharv"},
                     **({"creditText": f"{ME}. {q['note']}"} if "note" in q else {})} for q in mine],
    }, ensure_ascii=False).replace("</", "<\\/") + "</script>",
}


def bake(path, names):
    html = path.read_text(encoding="utf-8")
    for n in names:
        html, k = re.subn(rf"(<!-- {n} -->).*?(<!-- /{n} -->)", lambda m: m[1] + parts[n] + m[2], html, flags=re.S)
        assert k == 1, f"{path.name}: marker {n} found {k} times"
    path.write_text(html, encoding="utf-8")


bake(PAGE, ["counts", "themes", "filters", "wall", "jsonld"])
bake(BLOG, ["counts", "banner-quotes"])
print(f"{len(quotes)} quotes: {len(mine)} yours, {kept} collected from {len(groups)} sources")

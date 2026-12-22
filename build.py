"""Fill the paper lists in the HTML pages from papers.json.

Add a paper to papers.json, then run:  python build.py

Fields: year, theme, title, authors, venue, and pdf (a file in publications/) or link.
Optional: selected (order on the home page), key (order on the research page),
also (a second theme that shows the paper on the research page), image and
alt (a 3:2 picture and its description, needed for selected papers),
illustration (true when the picture is drawn and not a figure from the paper,
so that the page says so).
"""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
THEMES = {
    "documents": "Documents and language",
    "medical": "Medical imaging",
    "earth": "Earth and planets",
    "sensing": "Sensing and robotics",
    "methods": "Efficient learning",
    "education": "Education and business",
}
papers = json.loads((ROOT / "papers.json").read_text(encoding="utf-8"))
for p in papers:
    if p["theme"] not in THEMES:
        raise SystemExit(f"Unknown theme in papers.json: {p['theme']}")
    if "pdf" in p and not (ROOT / p["pdf"]).exists():
        raise SystemExit(f"Missing file: {p['pdf']}")


def item(p, authors=True, year=True, wrap=True):
    title = escape(p["title"])
    url = p.get("pdf") or p.get("link")
    if url:
        title = f'<a href="{escape(url)}">{title}</a>'
    names = re.sub(r"((?:ALATD|TD|T) Ambegoda)", r"<b>\1</b>", escape(p["authors"]))
    where = escape(p["venue"])
    if year and str(p["year"]) not in where:
        where += f', {p["year"]}'
    meta = f"{names}<br>{where}" if authors else where
    body = f'<span class="title">{title}</span><span class="meta">{meta}</span>'
    return f'<li data-theme="{p["theme"]}">{body}</li>' if wrap else body


def listing(items):
    return '<ul class="papers">\n' + "\n".join(items) + "\n</ul>"


def render(name):
    if name == "selected":
        chosen = sorted((p for p in papers if "selected" in p), key=lambda p: p["selected"])
        cards = [
            f'<li><div><img src="{escape(p["image"])}" alt="{escape(p["alt"])}" width="900" height="600">'
            f'{"<small>Illustration</small>" if p.get("illustration") else ""}</div>'
            f'<div>{item(p, authors=False, wrap=False)}</div></li>'
            for p in chosen]
        return '<ul class="papers pictured">\n' + "\n".join(cards) + "\n</ul>"
    if name == "filters":
        buttons = [f'<button type="button" aria-pressed="true" data-filter="">All {len(papers)}</button>']
        for slug, label in THEMES.items():
            count = sum(p["theme"] == slug for p in papers)
            buttons.append(f'<button type="button" aria-pressed="false" data-filter="{slug}">{label} {count}</button>')
        return "\n".join(buttons)
    if name == "all":
        rows = []
        for year in sorted({p["year"] for p in papers}, reverse=True):
            items = [item(p, year=False) for p in papers if p["year"] == year]
            rows.append(f'<section class="row year"><h2>{year}</h2>\n{listing(items)}\n</section>')
        return "\n".join(rows)
    slug = name.removeprefix("key-")
    chosen = sorted((p for p in papers if "key" in p and slug in (p["theme"], p.get("also"))), key=lambda p: p["key"])
    if not chosen:
        raise SystemExit(f"No papers for the section: {name}")
    return listing(item(p, authors=False) for p in chosen)


for page in ("index.html", "research.html", "publications.html"):
    path = ROOT / page
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"(<!-- papers:([\w-]+) -->).*?(<!-- end -->)",
                  lambda m: f"{m[1]}\n{render(m[2])}\n{m[3]}", text, flags=re.S)
    path.write_text(text, encoding="utf-8", newline="\n")
    print("Updated", page)

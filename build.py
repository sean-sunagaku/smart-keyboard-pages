# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py==4.0.0"]
# ///
"""Regenerate the static site with 'uv run build.py /path/to/source/docs'."""

from html import escape
from pathlib import Path
import re
import sys

from markdown_it import MarkdownIt


OUTPUT = Path(__file__).parent / "docs"
PAGES = {
    "support": ("サポート", "release/support.md"),
    "terms-of-use": ("利用規約", "terms-of-use.md"),
    "privacy-policy": ("プライバシーポリシー", "privacy-policy.md"),
}
BRAND = '<span class="keyboard" aria-hidden="true"></span>Smart Keyboard'


def render_article(source):
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = md.parse(source)
    for index, token in enumerate(tokens):
        if token.type == "table_open":
            columns = []
        elif token.type == "th_open":
            columns.append(tokens[index + 1].content)
        elif token.type == "tr_open":
            column = 0
        elif token.type == "td_open":
            # Use each table's own headings in the narrow-screen layout.
            token.attrSet("data-label", columns[column])
            column += 1
        for child in token.children or []:
            if child.type == "link_open":
                href = child.attrGet("href")
                if href == "mailto:sunagaku.app@gmail.com":
                    continue
                if not href.startswith("https://"):
                    slug = Path(href).stem
                    if href not in (f"{slug}.md", f"../{slug}.md") or slug not in PAGES:
                        raise ValueError(f"Unpublished link: {href}")
                    child.attrSet("href", f"../{slug}/")
    html = md.renderer.render(tokens, md.options, {})
    # CommonMark can leave emphasis marks literal before a Japanese particle.
    return re.sub(r"\*\*([^*<>\n]+」)\*\*(?=\w)", r"<strong>\1</strong>", html)


def write_page(slug="", article=""):
    prefix = "../" if slug else "./"
    links = []
    for name, (label, _) in PAGES.items():
        current = ' aria-current="page"' if name == slug else ""
        links.append(f'<a href="{prefix}{name}/"{current}>{label}</a>')
    nav = '<nav>' + "\n".join(links) + '</nav>'
    title = "Smart Keyboard"
    if slug:
        title += " " + PAGES[slug][0]
        body = f"""<header><a class="brand" href="../">{BRAND}</a>{nav}</header>
<main>
{article}</main>
<footer><a href="#top">ページの先頭へ</a></footer>"""
    else:
        body = f'<main class="home"><h1 class="brand">{BRAND}</h1>{nav}</main>'
    directory = OUTPUT / slug
    directory.mkdir(exist_ok=True)
    (directory / "index.html").write_text(f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <link rel="stylesheet" href="{prefix}style.css">
</head>
<body id="top">
{body}
</body>
</html>
""", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for slug, (_, filename) in PAGES.items():
        write_page(slug, render_article((Path(sys.argv[1]) / filename).read_text(encoding="utf-8")))
    write_page()

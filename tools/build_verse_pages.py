"""Generate one static, crawlable page per puzzle at /v/<slug>/index.html.

Why: the app itself is a single HTML file that shows a random verse, so a search engine sees one
page with no content. Every verse the game can serve is already in data/puzzles.json, so each one
becomes a real page with the verse text on it — 600 entry points that can rank for long-tail
queries like "Psalm 23 word search" without needing any backlinks.

Run: python3 tools/build_verse_pages.py
"""
import json, os, re, html, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "v")
SITE = "https://scripturehunt.com"

# Book name -> the same book with hyphens for the slug / URL.
# Sent on every generated page. A visitor who lands on the old *.pages.dev hostname is moved to
# the canonical domain so both hosts never compete in the index. Kept inline and tiny: no extra
# request, and the canonical link above still tells a crawler the right answer without running JS.
REDIRECT = (
    '<script>(function(){var h=location.hostname;'
    'if(h==="scripture-hunt.pages.dev"){'
    'var m=document.createElement("meta");m.name="robots";m.content="noindex,follow";'
    'document.head.appendChild(m);'
    'location.replace("https://scripturehunt.com"+location.pathname+location.search);}})();</script>'
)


def book_of(ref):
    """"1 Chronicles 15:28" -> "1 Chronicles", "Psalms 23:1" -> "Psalms"."""
    return re.sub(r"\s+\d+:\d+$", "", ref)


def slugify(ref):
    s = ref.lower().replace(":", "-").replace(" ", "-")
    return re.sub(r"[^a-z0-9-]", "", s)


def load():
    puzzles = json.load(open(os.path.join(DATA, "puzzles.json")))
    # Stable order for prev/next links, and a deterministic sitemap.
    puzzles.sort(key=lambda p: p["ref"])
    return puzzles


def page_html(p, prev_p, next_p, index, siblings=(), book_name=""):
    ref = p["ref"]
    # Search Console showed these pages ranking around position 70 for bare references like
    # "james 3:13" — queries whose intent is reading the verse, which bible.com owns. The title
    # names the thing this page actually is (a word-search puzzle) so it competes for the much
    # smaller "bible word search" style queries instead, where intent matches.
    title = f"{ref} Word Search — Bible Word Game | Scripture Hunt"
    desc = (f"Play a free {ref} word search. {len(p['words'])} words are hidden in the verse — "
            f"find them all in the browser, no download and no signup.")
    words_html = ", ".join(f"<code>{html.escape(w)}</code>" for w in p["words"])

    # Per-page facts. Without these, all 600 pages are one template with different text, which is
    # what makes a page set read as machine-generated to both a search engine and a person.
    toks = re.findall(r"[A-Za-z]+(?:['\u2019][A-Za-z]+)?", p["text"])
    hidden = set(p["words"])
    ratio = round(len(hidden) / len(toks) * 100)
    longest = max(p["words"], key=len)
    # Difficulty combines the hidden share with word length; both make the puzzle harder for a
    # human. Cut points are the tertiles of the shipped set (scores run 6..40), so the three labels
    # split the 600 puzzles roughly evenly instead of calling almost everything Easy.
    score = ratio + (len(longest) - 5) * 4
    difficulty = "Easy" if score < 22 else ("Medium" if score < 26 else "Tricky")
    initials = " ".join(w[0] for w in p["words"])

    # In-book links. Every verse already links to its neighbours, but those cross book boundaries;
    # a small set from the same book gives a reader somewhere to go and gives a crawler a cluster
    # that is topically coherent rather than a 600-page chain.
    more = ""
    if siblings:
        items = "".join(
            f'<li><a href="/v/{slugify(o["ref"])}/">{html.escape(o["ref"])}</a></li>'
            for o in siblings
        )
        more = (f'<nav class="more"><h2>More from {html.escape(book_name)}</h2>'
                f'<ul>{items}</ul></nav>')

    nav = []
    if prev_p:
        nav.append(f'<a href="/v/{slugify(prev_p["ref"])}/">&larr; {html.escape(prev_p["ref"])}</a>')
    nav.append('<a href="/">Play a random verse</a>')
    if next_p:
        nav.append(f'<a href="/v/{slugify(next_p["ref"])}/">{html.escape(next_p["ref"])} &rarr;</a>')

    # Structured data so the page is understood as a game, not an article.
    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "Game",
        "name": title,
        "url": f"{SITE}/v/{slugify(ref)}/",
        "gameLocation": f"{SITE}/v/{slugify(ref)}/",
        "description": desc,
        "isAccessibleForFree": True,
    }, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{SITE}/v/{slugify(ref)}/">\n{REDIRECT}
<meta name="theme-color" content="#12100e">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}/v/{slugify(ref)}/">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{html.escape(title)}">
<link rel="icon" href="/icons/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<style>
  :root{{--bg:#12100e;--panel:#1c1917;--ink:#f5f1e8;--muted:#a8a29e;--gold:#d4a94e;--gold-dim:#8a6d33;--line:#3f3a35;}}
  *{{box-sizing:border-box}}
  body{{margin:0;background:var(--bg);color:var(--ink);
    font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;line-height:1.7;
    padding:24px 16px calc(24px + env(safe-area-inset-bottom));}}
  .wrap{{max-width:680px;margin:0 auto}}
  a{{color:var(--gold);text-decoration:none}} a:hover{{text-decoration:underline}}
  h1{{font-size:22px;margin:0 0 4px;letter-spacing:.01em}}
  .note{{font-size:14px;color:var(--muted);margin:8px 0}}
  h2{{font-size:13px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin:0 0 10px;font-weight:600}}
  .verse{{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px;font-size:16px}}
  .words{{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px;margin:16px 0}}
  code{{background:rgba(212,169,78,.14);color:var(--gold);padding:2px 6px;border-radius:4px;font-size:14px}}
  .hint{{font-size:13px;color:var(--muted);margin:12px 0 0}}
  .hint b{{color:var(--gold);letter-spacing:.12em}}
  .facts{{margin:16px 0}}
  .facts dl{{display:grid;grid-template-columns:auto 1fr;gap:6px 16px;margin:0;font-size:14px}}
  .facts dt{{color:var(--muted)}}
  .facts dd{{margin:0}}
  .cta{{display:inline-block;background:var(--gold);color:#12100e;font-weight:600;
    padding:10px 18px;border-radius:8px;margin:8px 0 4px}}
  nav{{font-size:14px;margin-top:18px;display:flex;flex-wrap:wrap;gap:16px}}
  .more{{display:block;margin-top:22px;border-top:1px solid var(--line);padding-top:16px}}
  .more ul{{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:8px 18px;font-size:14px}}
</style>
</head>
<body>
<div class="wrap">
  <h1>{html.escape(ref)} Word Search</h1>
  <p class="note">A free Bible word hunt — find the words hidden in this King James verse.</p>

  <h2 style="margin-top:20px">The verse</h2>
  <div class="verse">{html.escape(p["text"])}</div>

  <div class="words">
    <h2>Words hidden in this verse</h2>
    <p style="margin:0">{words_html}</p>
    <p class="hint">First letters, in order: <b>{initials}</b></p>
  </div>

  <div class="facts">
    <h2>About this puzzle</h2>
    <dl>
      <dt>Difficulty</dt><dd>{difficulty}</dd>
      <dt>Words to find</dt><dd>{len(p["words"])}</dd>
      <dt>Verse length</dt><dd>{len(toks)} words</dd>
      <dt>Hidden share</dt><dd>{ratio}% of the verse</dd>
      <dt>Longest word</dt><dd>{html.escape(longest.title())} ({len(longest)} letters)</dd>
    </dl>
  </div>

  <a class="cta" href="/?verse={slugify(ref)}">Play this verse &rarr;</a>
  <p class="note">Drag across a word to find it. Ten verses free every day, or unlock the
    whole thing for $1.99.</p>

  {more}

  <nav>
    {"".join(f"<span>{n}</span>" for n in nav)}
  </nav>
  <p class="note" style="margin-top:18px">King James Version, public domain.</p>
</div>
<script type="application/ld+json">{ld}</script>
</body>
</html>
"""


def build_sitemap(puzzles):
    urls = [f"  <url><loc>{SITE}/</loc><changefreq>weekly</changefreq><priority>1.0</priority></url>"]
    for p in puzzles:
        urls.append(
            f"  <url><loc>{SITE}/v/{slugify(p['ref'])}/</loc>"
            f"<changefreq>monthly</changefreq><priority>0.6</priority></url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls) + "\n</urlset>\n"
    )


def build_index(puzzles):
    """A single crawlable page listing every verse, grouped by book.

    The sitemap was submitted to Google on 2026-11-16 and never read: eight days later the
    property still reported "could not fetch" and the verse pages reported "no referring sitemap
    detected". A live fetch test proved the file itself is fine, so the crawl has to come from
    links instead: the homepage links here, this page links to all 600 verses, and each verse links
    to its neighbours. That path does not depend on the sitemap being processed at all.
    """
    groups = {}
    for p in puzzles:
        # "1 Chronicles 15:28" -> book "1 Chronicles"; "Psalms 23:1" -> "Psalms"
        book = re.sub(r"\s+\d+:\d+$", "", p["ref"])
        groups.setdefault(book, []).append(p)

    def book_key(name):
        m = re.match(r"^(\d?)\s*(.*)$", name)
        return (int(m.group(1)) if m.group(1) else 99, m.group(2))

    sections = []
    for book in sorted(groups, key=book_key):
        items = "".join(
            f'<li><a href="/v/{slugify(p["ref"])}/">{html.escape(p["ref"])}</a></li>'
            for p in groups[book]
        )
        sections.append(
            f'<section><h2>{html.escape(book)} <span class="n">{len(groups[book])}</span></h2>'
            f"<ul>{items}</ul></section>"
        )

    title = f"All {len(puzzles)} Bible Word Search Puzzles — Scripture Hunt"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="Every Bible verse in Scripture Hunt, grouped by book. Pick a passage and find the words hidden inside it.">
<link rel="canonical" href="{SITE}/verses/">\n{REDIRECT}\n<meta name="twitter:card" content="summary">\n<meta name="twitter:title" content="{html.escape(title)}">
<meta name="theme-color" content="#12100e">
<link rel="icon" href="/icons/favicon-32.png" sizes="32x32" type="image/png">
<style>
  :root{{--bg:#12100e;--panel:#1c1917;--ink:#f5f1e8;--muted:#a8a29e;--gold:#d4a94e;--gold-dim:#8a6d33;--line:#3f3a35;}}
  *{{box-sizing:border-box}}
  body{{margin:0;background:var(--bg);color:var(--ink);
    font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;line-height:1.6;
    padding:24px 16px calc(24px + env(safe-area-inset-bottom));}}
  .wrap{{max-width:820px;margin:0 auto}}
  h1{{font-size:19px;letter-spacing:.12em;text-transform:uppercase;color:var(--gold);margin:0 0 4px}}
  .note{{color:var(--muted);font-size:14px;margin:0 0 24px}}
  a{{color:var(--ink);text-decoration:none}} a:hover{{color:var(--gold);text-decoration:underline}}
  .home{{color:var(--gold);display:inline-block;margin-bottom:20px;font-size:14px}}
  section{{border-top:1px solid var(--line);padding:14px 0}}
  h2{{font-size:14px;letter-spacing:.08em;text-transform:uppercase;color:var(--gold-dim);
     margin:0 0 10px;font-weight:600}}
  h2 .n{{color:var(--muted);font-weight:400;letter-spacing:0}}
  ul{{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px 16px}}
  li{{font-size:15px}}
</style>
</head>
<body>
<div class="wrap">
  <a class="home" href="/">&larr; Play Scripture Hunt</a>
  <h1>All verses</h1>
  <p class="note">{len(puzzles)} passages, grouped by book. Pick one and find the words hidden inside it.</p>
  {"".join(sections)}
</div>
</body>
</html>
"""


def main():
    puzzles = load()
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    # Group by book first, so each page can link a few of its own book's passages.
    by_book = {}
    for pz in puzzles:
        by_book.setdefault(book_of(pz["ref"]), []).append(pz)

    for i, p in enumerate(puzzles):
        prev_p = puzzles[i - 1] if i > 0 else None
        next_p = puzzles[i + 1] if i < len(puzzles) - 1 else None
        book = book_of(p["ref"])
        sibs = [o for o in by_book[book] if o["ref"] != p["ref"]][:6]
        d = os.path.join(OUT, slugify(p["ref"]))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(page_html(p, prev_p, next_p, i, sibs, book))

    # The crawl path that does not depend on the sitemap.
    idx = os.path.join(ROOT, "verses")
    os.makedirs(idx, exist_ok=True)
    with open(os.path.join(idx, "index.html"), "w", encoding="utf-8") as f:
        f.write(build_index(puzzles))

    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(build_sitemap(puzzles))

    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")

    print(f"generated {len(puzzles)} verse pages in v/")
    print("generated verses/index.html (crawl entry point)")
    print(f"sitemap.xml with {len(puzzles) + 1} urls")


if __name__ == "__main__":
    main()

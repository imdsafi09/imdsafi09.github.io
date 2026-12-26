"""Builds the website. Needs only Python 3.

    python build.py            write all pages from content/
    python build.py --update   first look up the newest releases on GitHub
"""
import html
import json
import re
import struct
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SET = json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))
REL_FILE = ROOT / "releases.json"
REL = json.loads(REL_FILE.read_text(encoding="utf-8"))
OWNER = SET["github"].rsplit("/", 1)[1]

MENU = [
    ("", [("index.html", "Home"), ("download.html", "Download")]),
    ("Desktop apps", [
        ("latex-journal-editor.html", "LaTeX Journal Editor"),
        ("folio-pdf-studio.html", "Folio PDF Studio"),
        ("clipharbor.html", "ClipHarbor")]),
    ("Robotics", [
        ("robotics.html", "Robotics tools"),
        ("https://imdsafi09.github.io/frames-to-fetch/", "Robotics course")]),
    ("More", [("guides/index.html", "Guides"), ("about.html", "About")]),
]


def update():
    for repo, rel in REL.items():
        req = urllib.request.Request(f"https://api.github.com/repos/{OWNER}/{repo}/releases/latest",
                                     headers={"User-Agent": "website-build"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        rel["version"] = data["tag_name"].lstrip("v")
        rel["date"] = data["published_at"][:10]
        rel["assets"] = {}
        for key, pattern in rel["files"].items():
            hit = [a for a in data["assets"] if re.search(pattern, a["name"])]
            if len(hit) != 1:
                sys.exit(f"{repo}: {len(hit)} files match {pattern}")
            rel["assets"][key] = {"name": hit[0]["name"], "size": hit[0]["size"],
                                  "url": hit[0]["browser_download_url"]}
        print(repo, rel["version"])
    REL_FILE.write_text(json.dumps(REL, indent=2) + "\n", encoding="utf-8", newline="\n")


def mb(size):
    return f"{size / 1048576:.0f} MB"


def data_attrs(repo, key):
    return f'data-repo="{repo}" data-asset="{html.escape(REL[repo]["files"][key])}"'


def button(m):
    repo, key, label, cls = (m.group(1).split("|") + [""])[:4]
    a = REL[repo]["assets"][key]
    return (f'<a class="btn btn-col {cls}" href="{a["url"]}" {data_attrs(repo, key)}>{label}'
            f'<small>Version {REL[repo]["version"]} · {mb(a["size"])}</small></a>')


def row(m):
    repo, key, what, how = m.group(1).split("|")
    a = REL[repo]["assets"][key]
    return (f'<tr><td>{what}</td><td data-version="{repo}">{REL[repo]["version"]}</td>'
            f'<td><a href="{a["url"]}" {data_attrs(repo, key)}>Download</a></td>'
            f'<td data-size>{mb(a["size"])}</td><td>{how}</td></tr>')


def picture_size(path):
    b = path.read_bytes()[:64]
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:3] == b"GIF":
        return struct.unpack("<HH", b[6:10])
    if b[8:12] == b"WEBP":
        if b[12:16] == b"VP8 ":
            w, h = struct.unpack("<HH", b[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if b[12:16] == b"VP8X":
            return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
    sys.exit(f"cannot read the size of {path}")


def add_sizes(text, page):
    def one(m):
        tag = m.group(0)
        src = re.search(r'src="([^"]+)"', tag)
        if " width=" in tag or not src:
            return tag
        w, h = picture_size((ROOT / page).parent / src.group(1))
        return tag[:-1] + f' width="{w}" height="{h}">'
    return re.sub(r"<img [^>]*>", one, text)


def menu(page_nav, up):
    out = []
    for head, items in MENU:
        if head:
            out.append(f"<h2>{head}</h2>")
        out.append("<ul>")
        for href, name in items:
            here = ' aria-current="page"' if href == page_nav else ""
            out.append(f'<li><a href="{href if "://" in href else up + href}"{here}>{name}</a></li>')
        out.append("</ul>")
    return "\n      ".join(out)


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{image}">
  <link rel="icon" type="image/svg+xml" href="{up}assets/img/site-icon.svg">
  <link rel="stylesheet" href="{up}assets/css/style.css">
  <script src="{up}assets/js/site.js"></script>
</head>
<body{body}>
<a class="skip" href="#main">Skip to the text</a>
<header class="side">
  <div class="side-top">
    <a class="logo" href="{up}index.html"><img src="{up}assets/img/site-icon.svg" alt="" width="40" height="40"><span>{site}</span></a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu">Menu</button>
  </div>
  <nav id="menu" aria-label="Main menu">
      {menu}
    <button class="theme-btn" type="button">Light or dark</button>
  </nav>
</header>
<div class="page">
<main id="main"{main}>
{content}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p><a href="{github}">GitHub</a> <a href="{up}about.html">About and contact</a> <a href="{up}privacy.html">Privacy</a> <a href="{up}terms.html">Terms of use</a></p>
    <p>{site} is not connected with Microsoft, the LaTeX Project, Open Robotics or any publisher. Their names belong to them.</p>
  </div>
</footer>
</div>
</body>
</html>
"""


def build():
    urls = []
    for src in sorted((ROOT / "content").rglob("*.html")):
        page = src.relative_to(ROOT / "content").as_posix()
        head, text = src.read_text(encoding="utf-8").split("-->\n", 1)
        meta = json.loads(head.removeprefix("<!--"))
        up = "/" if page == "404.html" else "../" * page.count("/")

        def fill(t):
            for key in ("msStoreUrl", "donateUrl"):       # parts that only show when the setting is filled in
                t = re.sub(r"\{\{#" + key + r"\}\}(.*?)\{\{/" + key + r"\}\}",
                           (lambda m: m.group(1)) if SET[key] else "", t, flags=re.S)
            t = re.sub(r"\{\{dl:(.*?)\}\}", button, t)
            t = re.sub(r"\{\{row:(.*?)\}\}", row, t)
            t = re.sub(r"\{\{v:(.*?)\}\}", lambda m: f'<span data-version="{m.group(1)}">{REL[m.group(1)]["version"]}</span>', t)
            t = re.sub(r"\{\{(\w+)\}\}", lambda m: SET[m.group(1)], t)
            return t

        path = "" if page == "index.html" else page.removesuffix("index.html")
        out = PAGE.format(
            title=fill(meta["title"]), desc=fill(meta["desc"]), canonical=f'{SET["url"]}/{path}',
            image=f'{SET["url"]}/assets/img/{meta.get("image", "latex-journal-editor.webp")}', up=up, site=SET["site"],
            github=SET["github"], menu=menu(meta.get("nav", page), up),
            body=f' class="{meta["theme"]}"' if meta.get("theme") else "",
            main=f' class="{meta["main"]}"' if meta.get("main") else "", content=add_sizes(fill(text).strip("\n"), page))
        if "{{" in out:
            sys.exit(f"{page}: unfilled {{{{ in the text")
        (ROOT / page).parent.mkdir(exist_ok=True)
        (ROOT / page).write_text(out, encoding="utf-8", newline="\n")
        if page != "404.html":
            urls.append(f'  <url><loc>{SET["url"]}/{path}</loc></url>')
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8", newline="\n")
    (ROOT / "robots.txt").write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SET["url"]}/sitemap.xml\n', encoding="utf-8", newline="\n")
    print(len(urls) + 1, "pages written")


if __name__ == "__main__":
    if "--update" in sys.argv:
        update()
    build()

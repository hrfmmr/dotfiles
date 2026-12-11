#!/usr/bin/env python3
"""Create vault HTML pages and fill the blocks the build owns.

  build.py new --vault DIR --name NAME --title TITLE [--entry NOTE] [--bd ID]
  build.py apply [--no-diagrams] PAGE...

`apply` rewrites only the <!-- vh:... --> blocks (style, tabs, side menu, script), the vh-version
meta, diagram minimum widths, bar widths and note-link hrefs. The body written by the author stays as it is.
"""
import argparse
import base64
import datetime
import hashlib
import html
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

VERSION = "10"
# a wide diagram scrolls sideways rather than shrink its text below this share of full size
MIN_DIAGRAM_SCALE = 0.64  # 480 wide then fits inside a step figure on a 390px phone
SKILL = Path(__file__).resolve().parent.parent
ASSETS = SKILL / "assets"
LOCK = SKILL / "tools" / "mermaid" / "package-lock.json"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# a dead proxy for every address, so that the browser that draws diagrams reaches no network
OFFLINE = ["--proxy-server=127.0.0.1:9", "--proxy-bypass-list=<-loopback>"]

DIAGRAM = re.compile(r'<figure class="vh-diagram">.*?</figure>', re.S)
DEFINITION = re.compile(r'<script type="text/x-mermaid">(.*?)</script>', re.S)
SVG_BLOCK = re.compile(r"\s*<!-- vh:svg(?: hash=([0-9a-f]+))? -->.*?<!-- /vh:svg -->", re.S)
OPAQUE = re.compile(r"<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>|<pre\b.*?</pre>|<svg\b.*?</svg>", re.S)


def die(message):
    sys.exit("build.py: " + message)


def vault_of(page):
    for parent in Path(page).resolve().parents:
        if (parent / ".obsidian").is_dir():
            return parent
    die("no vault (a folder with .obsidian/) above %s" % page)


def block(text, name, content):
    pattern = re.compile(r"<!-- vh:%s -->.*?<!-- /vh:%s -->" % (name, name), re.S)
    if not pattern.search(text):
        die("missing marker <!-- vh:%s -->" % name)
    replacement = "<!-- vh:%s -->%s<!-- /vh:%s -->" % (name, content, name)
    return pattern.sub(lambda _: replacement, text, count=1)


def definition_hash(definition):
    return hashlib.sha256(definition.strip().encode("utf-8")).hexdigest()[:12]


def mermaid_renderer(tmp):
    """The command that draws a diagram. Nothing is fetched here: the renderer is the pinned
    one that setup_mermaid.sh installed, or the one VH_MMDC names."""
    if os.environ.get("VH_MMDC"):
        return shlex.split(os.environ["VH_MMDC"])
    cache = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    home = Path(os.environ.get("VH_MERMAID_DIR") or Path(cache, "vault-html", "mermaid"))
    program = home / "node_modules" / ".bin" / "mmdc"
    installed = home / "package-lock.json"
    if not program.exists() or not installed.exists() or installed.read_bytes() != LOCK.read_bytes():
        die("the pinned mermaid renderer is not installed in %s. Ask the person before running "
            "scripts/setup_mermaid.sh, or draw the figure as hand-written SVG; --no-diagrams "
            "leaves diagrams as they are" % home)
    browser = Path(tmp, "p.json")
    chrome = os.environ.get("CHROME") or CHROME
    browser.write_text(json.dumps({"executablePath": chrome, "args": OFFLINE}), encoding="utf-8")
    return [str(program), "-p", str(browser)]


def render_mermaid(definition, svg_id):
    config = {
        "theme": "neutral",
        "themeVariables": {"fontFamily": '-apple-system, "Hiragino Sans", "Noto Sans JP", sans-serif'},
    }
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp, "d.mmd")
        output = Path(tmp, "d.svg")
        settings = Path(tmp, "c.json")
        source.write_text(definition.strip() + "\n", encoding="utf-8")
        settings.write_text(json.dumps(config), encoding="utf-8")
        command = mermaid_renderer(tmp)
        args = ["-i", str(source), "-o", str(output), "-c", str(settings), "-I", svg_id, "-b", "transparent"]
        result = subprocess.run(command + args, capture_output=True, text=True)
        if result.returncode != 0 or not output.exists():
            die("mermaid render failed:\n%s\n%s" % (definition.strip(), result.stderr[-2000:]))
        svg = output.read_text(encoding="utf-8")
    return svg[svg.index("<svg"):].strip()


def render_diagrams(text, force):
    seen = {}

    def one(match):
        figure = match.group(0)
        found = DEFINITION.search(figure)
        if not found:
            return figure
        digest = definition_hash(found.group(1))
        seen[digest] = seen.get(digest, 0) + 1
        svg_id = "vh-dg-%s-%d" % (digest, seen[digest])
        current = SVG_BLOCK.search(figure)
        if current and current.group(1) == digest and 'id="%s"' % svg_id in current.group(0) and not force:
            return figure
        rendered = "\n  <!-- vh:svg hash=%s -->%s<!-- /vh:svg -->" % (digest, render_mermaid(found.group(1), svg_id))
        figure = SVG_BLOCK.sub("", figure)
        end = DEFINITION.search(figure).end()
        return figure[:end] + rendered + figure[end:]

    return DIAGRAM.sub(one, text)


def embed_images(text, vault):
    """<img data-file="name.png"> gets the vault file inlined as a data URI."""
    types = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}

    def one(match):
        attributes = match.group(1)
        found = re.search(r'data-file="([^"]+)"', attributes)
        if not found or re.search(r'\ssrc="data:', attributes):
            return match.group(0)
        name = html.unescape(found.group(1))
        matches = [p for p in vault.rglob("*") if p.name == name and not p.relative_to(vault).parts[0].startswith(".")]
        if len(matches) != 1 or matches[0].suffix.lower() not in types:
            die("image not found, ambiguous or of an unknown type: %s" % name)
        data = base64.b64encode(matches[0].read_bytes()).decode("ascii")
        return '<img%s src="data:%s;base64,%s">' % (attributes, types[matches[0].suffix.lower()], data)

    return re.sub(r"<img(\s[^>]*)>", one, text)


def size_diagrams(text):
    def one(match):
        tag = match.group(0)
        box = re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) [\d.]+"', tag)
        if not box:
            return tag
        style = "min-width: %dpx; " % round(float(box.group(1)) * MIN_DIAGRAM_SCALE)
        tag = re.sub(r"min-width: \d+px; ", "", tag)
        return tag.replace('style="', 'style="' + style, 1)

    return re.sub(r'<svg id="vh-dg-[^>]*>', one, text)


def size_bars(text):
    def one(match):
        figure = match.group(0)
        values = [float(v) for v in re.findall(r'data-value="([0-9.]+)"', figure)]
        top = max(values, default=0)

        def bar(found):
            attributes = re.sub(r'\s*style="[^"]*"', "", found.group(1))
            value = float(re.search(r'data-value="([0-9.]+)"', attributes).group(1))
            return '<div class="vh-bar"%s style="--w:%.1f%%">' % (attributes, value / top * 100 if top else 0)

        return re.sub(r'<div class="vh-bar"([^>]*)>', bar, figure)

    return re.sub(r'<figure class="vh-bars">.*?</figure>', one, text, flags=re.S)


def mask(text):
    """Blank out comments, scripts, code blocks and SVG, keeping offsets."""
    return OPAQUE.sub(lambda m: " " * len(m.group(0)), text)


# a div with a class list; whether it is a pane or a topic is decided from the whole list
PART = re.compile(r'<div\b([^>]*(?<![\w-])class="(?=[^"]*\bvh-(?:pane|topic)\b)[^"]*"[^>]*)>')


def attribute(attributes, name):
    found = re.search(r'(?<![\w-])%s="([^"]*)"' % name, attributes)
    return found.group(1) if found else None


def part_kind(attributes):
    classes = (attribute(attributes, "class") or "").split()
    return next((k for k in ("pane", "topic") if "vh-" + k in classes), None)


def outline(text):
    """The body as a tree: [pane], pane = {id, label, topics: [topic]}, topic = {id, label,
    sections: [(id, heading html, [(id, heading html)])]}. A page without panes has one pane
    whose id is None, and a page without topics one topic whose id is None."""
    masked = mask(text)
    start = masked.find('<main class="vh-main">')
    end = masked.rfind("</main>")
    if start < 0 or end < 0:
        die('missing <main class="vh-main">')
    panes = [{"id": None, "label": None, "topics": [{"id": None, "label": None, "sections": []}]}]
    pattern = re.compile(PART.pattern + r'|<section\b[^>]*(?<![\w-])id="([^"]+)"|<h([23])\b([^>]*)>(.*?)</h\3>', re.S)
    for match in pattern.finditer(masked[start:end]):
        part_attributes, section_id, level, attributes, heading = match.groups()
        kind = part_kind(part_attributes) if part_attributes else None
        if part_attributes and not kind:
            continue  # a class such as vh-topic-head: not a pane or a topic
        if kind:
            node = {"id": attribute(part_attributes, "id"), "label": attribute(part_attributes, "data-label")}
            if kind == "pane":
                node["topics"] = [{"id": None, "label": None, "sections": []}]
                panes.append(node)
            else:
                node["sections"] = []
                panes[-1]["topics"].append(node)
            continue
        sections = panes[-1]["topics"][-1]["sections"]
        if section_id:
            sections.append([section_id, None, []])
            continue
        if not sections:
            continue
        inner = text[start + match.start(5):start + match.end(5)]
        label = re.sub(r"<[^>]+>", "", inner).strip()
        if level == "2" and sections[-1][1] is None:
            sections[-1][1] = label
        elif level == "3":
            found = re.search(r'(?<![\w-])id="([^"]+)"', attributes)
            if found:
                sections[-1][2].append((found.group(1), label))
    for pane in panes:
        pane["topics"] = [t for t in pane["topics"] if t["id"] or t["sections"]]
        for topic in pane["topics"]:
            topic["sections"] = [tuple(s) for s in topic["sections"]]
    return [p for p in panes if p["id"] or p["topics"]]


def link(anchor, label):
    return '<a href="#%s">%s</a>' % (anchor, label)


def section_rows(sections):
    rows = []
    for anchor, label, children in sections:
        if label is None:
            continue
        nested = "".join("<li>%s</li>" % link(a, text) for a, text in children)
        rows.append("<li>%s%s</li>" % (link(anchor, label), "<ol>%s</ol>" % nested if nested else ""))
    return rows


def toc_html(panes):
    """One body: its sections, as before. Topics or panes: the sections grouped by topic, and
    by pane; the script shows the group of the open pane only."""
    if all(p["id"] is None and all(t["id"] is None for t in p["topics"]) for p in panes):
        rows = [r for p in panes for t in p["topics"] for r in section_rows(t["sections"])]
    else:
        rows = []
        for pane in panes:
            groups = []
            for topic in pane["topics"]:
                inner = "\n".join(section_rows(topic["sections"]))
                if topic["id"]:
                    groups.append('<li class="vh-toc-topic"><a class="vh-toc-g" href="#%s">%s</a><ol>%s</ol></li>'
                                  % (topic["id"], topic["label"], inner))
                elif inner:
                    groups.append(inner)
            body = "\n".join(groups)
            if pane["id"]:
                rows.append('<li class="vh-toc-pane" data-pane="%s"><ol>\n%s\n</ol></li>' % (pane["id"], body))
            else:
                rows.append(body)
    return '\n<details class="vh-toc" open><summary>目次</summary>\n<ol>\n%s\n</ol>\n</details>\n' % "\n".join(rows)


def tabs_html(panes):
    """The rows of tabs over the page: one for the panes, one per pane for its topics."""
    rows = []
    named = [p for p in panes if p["id"]]
    if named:
        rows.append('<div class="vh-tabrow vh-panetabs">%s</div>'
                    % "".join(link(p["id"], p["label"]) for p in named))
    for pane in panes:
        topics = [t for t in pane["topics"] if t["id"]]
        if not topics:
            continue
        where = ' data-pane="%s"' % pane["id"] if pane["id"] else ""
        rows.append('<div class="vh-tabrow vh-topictabs"%s>%s</div>'
                    % (where, "".join(link(t["id"], t["label"]) for t in topics)))
    if not rows:
        return ""
    return '\n<nav class="vh-tabs">\n%s\n</nav>\n' % "\n".join(rows)


def fill_note_links(text, vault_name):
    spans = [m.span() for m in OPAQUE.finditer(text)]

    def one(match):
        if any(a <= match.start() < b for a, b in spans):
            return match.group(0)
        attributes = re.sub(r'\s*href="[^"]*"', "", match.group(1))
        found = re.search(r'data-note="([^"]*)"', attributes)
        if not found:
            return match.group(0)
        note = html.unescape(found.group(1))
        url = "obsidian://open?vault=%s&file=%s" % (
            urllib.parse.quote(vault_name, safe=""), urllib.parse.quote(note, safe=""))
        return '<a%s href="%s">' % (attributes, html.escape(url, quote=True))

    return re.sub(r'<a(\s[^>]*class="wl"[^>]*)>', one, text)


def apply(page, force=False, diagrams=True):
    page = Path(page)
    text = page.read_text(encoding="utf-8")
    original = text
    if diagrams:
        text = render_diagrams(text, force)
    text = embed_images(text, vault_of(page))
    text = size_diagrams(text)
    text = size_bars(text)
    if "<!-- vh:tabs -->" not in text:  # pages built before template 10
        text = text.replace('<div class="vh-layout">', '<!-- vh:tabs --><!-- /vh:tabs -->\n<div class="vh-layout">', 1)
    tree = outline(text)
    text = block(text, "tabs", tabs_html(tree))
    text = block(text, "toc", toc_html(tree))
    text = fill_note_links(text, vault_of(page).name)
    text = block(text, "style", "<style>\n%s</style>" % (ASSETS / "page.css").read_text(encoding="utf-8"))
    text = block(text, "script", "<script>\n%s</script>" % (ASSETS / "page.js").read_text(encoding="utf-8"))
    text = re.sub(r'(<meta name="vh-version" content=")[^"]*(")', r"\g<1>%s\2" % VERSION, text, count=1)
    if text != original:
        page.write_text(text, encoding="utf-8")
    print("%s %s" % ("built" if text != original else "unchanged", page))


def new(args):
    vault = Path(args.vault).resolve()
    if not (vault / ".obsidian").is_dir():
        die("not a vault: %s" % vault)
    if re.search(r'[\\/:#^\[\]|]', args.name):
        die('the name must not contain \\ / : # ^ [ ] |')
    page = vault / "html" / (args.name + ".html")
    if page.exists():
        die("already exists: %s" % page)
    entrylink = ""
    if args.entry:
        entrylink = '  <p>入口のノート: <a class="wl" data-note="%s">%s</a></p>' % (
            html.escape(args.entry, quote=True), html.escape(args.entry))
    values = {
        "title": html.escape(args.title),
        "entry": html.escape(args.entry or "", quote=True),
        "bd": html.escape(args.bd or "", quote=True),
        "created": datetime.date.today().isoformat(),
        "entrylink": entrylink,
    }
    text = (ASSETS / "skeleton.html").read_text(encoding="utf-8")
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], text)
    page.parent.mkdir(exist_ok=True)
    page.write_text(text, encoding="utf-8")
    apply(page)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("new")
    create.add_argument("--vault", required=True)
    create.add_argument("--name", required=True, help="file name without .html")
    create.add_argument("--title", required=True)
    create.add_argument("--entry", help="entry note name without .md")
    create.add_argument("--bd", help="bd issue id")
    update = commands.add_parser("apply")
    update.add_argument("pages", nargs="+")
    update.add_argument("--force", action="store_true", help="render diagrams again")
    update.add_argument("--no-diagrams", action="store_true", help="do not run mermaid-cli; leave diagrams as they are")
    args = parser.parse_args()
    if args.command == "new":
        new(args)
        return
    for page in args.pages:
        apply(page, args.force, not args.no_diagrams)


if __name__ == "__main__":
    main()

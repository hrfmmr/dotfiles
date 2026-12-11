#!/usr/bin/env python3
"""Check vault HTML pages. Exit 1 when any page has an error.

  check.py PAGE...
"""
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import links  # noqa: E402

RESOURCE_TAGS = {"img", "script", "link", "iframe", "source", "video", "audio", "object", "embed"}
SECRETS = [
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
]
SUSPICIOUS = [
    ("12-digit number (account ID?)", re.compile(r"(?<![\d.])\d{12}(?![\d.])")),
    ("localhost URL", re.compile(r"https?://(?:localhost|127\.0\.0\.1)\b")),
]


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.anchors, self.note_links, self.external, self.meta = [], [], [], [], {}
        self.sections, self.text, self.prose = [], [], []
        self.stack, self.svg = [], 0
        self.parts, self.open_parts, self.part_errors = [], [], []

    def handle_starttag(self, tag, attributes):
        a = dict(attributes)
        if tag == "svg":
            self.svg += 1
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "meta" and a.get("name"):
            self.meta[a["name"]] = a.get("content", "")
        kind = None
        if tag == "div":
            kind = next((k for k in ("pane", "topic") if "vh-" + k in a.get("class", "").split()), None)
        if kind:
            where = [p["kind"] for p in self.open_parts]
            name = a.get("id") or "(no id)"
            if not a.get("id") or not a.get("data-label"):
                self.part_errors.append("a %s lacks an id or a data-label: %s" % (kind, name))
            if "main" not in self.stack:
                self.part_errors.append("a %s outside <main>: %s" % (kind, name))
            if kind == "pane" and where:
                self.part_errors.append("a pane inside a %s: %s" % (where[-1], name))
            if kind == "topic" and "topic" in where:
                self.part_errors.append("a topic inside a topic: %s" % name)
            part = {"kind": kind, "id": a.get("id"), "depth": len(self.stack), "sections": 0, "topics": 0,
                    "pane": next((p for p in reversed(self.open_parts) if p["kind"] == "pane"), None),
                    # a topic outside every pane: an error only on a page of panes, judged at the end
                    "loose": kind == "topic" and "pane" not in where}
            if kind == "topic" and part["pane"]:
                part["pane"]["topics"] += 1
            self.parts.append(part)
            self.open_parts.append(part)
        if tag == "section" and not self.svg:
            topic = next((p for p in reversed(self.open_parts) if p["kind"] == "topic"), None)
            pane = next((p for p in reversed(self.open_parts) if p["kind"] == "pane"), None)
            if topic:
                topic["sections"] += 1
            if pane:
                pane["sections"] += 1
            self.sections.append({"id": a.get("id"), "h2": False, "topic": topic, "pane": pane})
        if tag == "h2" and self.sections and "section" in self.stack:
            self.sections[-1]["h2"] = True
        if tag == "a" and a.get("href", "").startswith("#"):
            self.anchors.append(a["href"][1:])
        if tag == "a" and "wl" in a.get("class", "").split():
            self.note_links.append((a.get("data-note", ""), a.get("href", "")))
        if tag in RESOURCE_TAGS:
            for key in ("src", "href", "data"):
                value = a.get(key, "")
                if value and not value.startswith(("data:", "#")):
                    self.external.append("<%s %s=%s>" % (tag, key, value))
        if tag not in ("meta", "br", "hr", "img", "input", "link", "source"):
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "svg":
            self.svg -= 1
        if tag in self.stack:
            while self.stack.pop() != tag:
                pass
        while self.open_parts and self.open_parts[-1]["depth"] >= len(self.stack):
            self.open_parts.pop()

    def handle_data(self, data):
        if self.svg or "style" in self.stack or "script" in self.stack:
            return
        self.text.append(data)
        if "pre" not in self.stack and "code" not in self.stack:
            self.prose.append(data)


def note_index(vault):
    names = set()
    for path in vault.rglob("*"):
        relative = path.relative_to(vault)
        if any(part.startswith(".") or part == "node_modules" for part in relative.parts):
            continue
        if path.suffix == ".md":
            names.add(unicodedata.normalize("NFC", path.stem))
        names.add(unicodedata.normalize("NFC", path.name))
    return names


# how Obsidian compares a heading with the part after "#" in a link
HEADING_NOISE = re.compile(r'[!"#$%&()*+,.:;<=>?@^`{|}~/\[\]\\\r\n]')


def heading_key(text):
    text = unicodedata.normalize("NFC", text)
    return " ".join(HEADING_NOISE.sub(" ", text).split()).lower()


def places(note):
    """The headings (level, key) and block IDs of a Markdown note, code blocks left out."""
    headings, blocks, fence = [], set(), ""
    text = re.sub(r"\A---\n.*?\n---\n", "", note.read_text(encoding="utf-8", errors="replace"), flags=re.S)
    for line in text.split("\n"):
        mark = re.match(r"[ \t>]*(`{3,}|~{3,})", line)
        if mark:
            if not fence:
                fence = mark.group(1)
            elif mark.group(1).startswith(fence):
                fence = ""
            continue
        if fence:
            continue
        found = re.match(r" {0,3}(#{1,6})[ \t]+(.*)", line)
        if found:
            headings.append((len(found.group(1)), heading_key(found.group(2))))
        found = re.search(r"(?:^|\s)\^([A-Za-z0-9-]+)\s*$", line)
        if found:
            blocks.add(found.group(1).lower())
    return headings, blocks


def has_place(note, fragment):
    """Whether "#heading", "#h1#h2" or "#^id" leads somewhere in the note."""
    headings, blocks = places(note)
    parts = [part for part in fragment.split("#") if part]
    if not parts:
        return False
    if len(parts) == 1 and parts[0].startswith("^"):
        return parts[0][1:].lower() in blocks
    matched, depth = 0, 0
    for level, key in headings:
        if level > depth and key == heading_key(parts[matched]):
            matched, depth = matched + 1, level
            if matched == len(parts):
                return True
    return False


def check(path, notes_by_vault):
    path = Path(path).resolve()
    errors, warnings = [], []
    text = path.read_text(encoding="utf-8")
    vault = build.vault_of(path)
    if vault not in notes_by_vault:
        notes_by_vault[vault] = note_index(vault)
    notes = notes_by_vault[vault]

    def exists(name):
        name = unicodedata.normalize("NFC", name.split("#")[0])
        return name in notes or name.split("/")[-1] in notes

    page = Page()
    page.feed(text)

    if path.parent != vault / "html":
        errors.append("the page is not directly under %s" % (vault / "html"))
    for marker in ("style", "toc", "script"):
        if "<!-- vh:%s -->" % marker not in text:
            errors.append("missing marker <!-- vh:%s -->" % marker)
    if '<header class="vh-head">' in text and text.find('<header class="vh-head">') < text.find('<main class="vh-main">'):
        errors.append('the header must be inside <main class="vh-main">, or the side menu loses its place')
    version = page.meta.get("vh-version")
    if not version:
        errors.append("not built: run build.py apply")
    elif version != build.VERSION:
        warnings.append("built with template %s, current is %s" % (version, build.VERSION))

    errors += ["external or local resource: %s" % item for item in page.external]
    for style in re.findall(r"<style\b[^>]*>(.*?)</style>", text, re.S):
        if re.search(r"@import|url\(\s*['\"]?(?:https?:)?//", style):
            errors.append("a style loads an external resource")

    duplicates = sorted({i for i in page.ids if page.ids.count(i) > 1})
    errors += ["duplicate id: %s" % i for i in duplicates]
    errors += ["in-page link without a target: #%s" % a for a in sorted(set(page.anchors)) if a and a not in page.ids]
    for section in page.sections:
        if not section["id"] or not section["h2"]:
            errors.append("a section lacks an id or an h2: %s" % (section["id"] or "(no id)"))
    if "<!-- vh:toc -->" in text and '<main class="vh-main">' in text:
        tree = build.outline(text)
        if "<!-- vh:toc -->%s<!-- /vh:toc -->" % build.toc_html(tree) not in text:
            errors.append("the side menu is stale: run build.py apply")
        tabs = build.tabs_html(tree)
        # a one-body page built before template 10 has no tabs marker, and needs none
        if ("<!-- vh:tabs -->" in text or tabs) and "<!-- vh:tabs -->%s<!-- /vh:tabs -->" % tabs not in text:
            errors.append("the tabs are stale or missing: run build.py apply")

    # panes and topics: every section sits in one when the page or the pane uses them
    errors += page.part_errors
    panes = [p for p in page.parts if p["kind"] == "pane"]
    page_topics = [p for p in page.parts if p["kind"] == "topic" and not p["pane"]]
    for part in page.parts:
        if panes and part.get("loose"):
            errors.append("a topic outside every pane, on a page of panes: %s" % part["id"])
        if part["kind"] == "topic" and not part["sections"]:
            errors.append("a topic without a section: %s" % part["id"])
        if part["kind"] == "pane" and not part["sections"]:
            errors.append("a pane without a section: %s" % part["id"])
    for section in page.sections:
        name = section["id"] or "(no id)"
        if panes and not section["pane"]:
            errors.append("a section outside every pane, on a page of panes: %s" % name)
        elif section["pane"] and section["pane"]["topics"] and not section["topic"]:
            errors.append("a section outside every topic, in a pane of topics: %s" % name)
        elif not panes and page_topics and not section["topic"]:
            errors.append("a section outside every topic, on a page of topics: %s" % name)

    for note, href in page.note_links:
        if not exists(note):
            errors.append("note link to a missing note: %s" % note)
        else:
            name, mark, fragment = note.partition("#")
            target = vault / (name + ".md")
            if not target.is_file():
                target = next(iter(vault.glob("**/%s.md" % re.sub(r"([\[\]*?])", r"[\1]", name))), target)
            if target.is_file() and links.content_note(target) != unicodedata.normalize("NFC", target.stem):
                warnings.append("note link to an empty or alias-only note: %s" % note)
            if mark and target.is_file() and not has_place(target, fragment):
                errors.append("note link to a missing heading or block ID: %s" % note)
        if not href.startswith("obsidian://"):
            errors.append("note link without a built href: %s" % note)

    for figure in build.DIAGRAM.findall(text):
        found = build.DEFINITION.search(figure)
        svg = build.SVG_BLOCK.search(figure)
        if found and (not svg or svg.group(1) != build.definition_hash(found.group(1))):
            errors.append("a diagram is not rendered or is stale: %s" % found.group(1).strip().split("\n")[0])

    body = "".join(page.text)
    errors += ["looks like a secret (%s)" % label for label, pattern in SECRETS if pattern.search(text)]
    warnings += ["%s: %s" % (label, m) for label, pattern in SUSPICIOUS for m in sorted(set(pattern.findall(body)))]
    warnings += ["literal wikilink in the text: %s" % m for m in re.findall(r"\[\[[^\]\n]+\]\]", "".join(page.prose))]
    if 'class="vh-summary"' not in text:
        warnings.append("no opening summary (.vh-summary)")
    if re.search(r'<div class="vh-summary"><p></p></div>', text):
        errors.append("the opening summary is empty")

    entry = page.meta.get("vh-entry")
    if not entry:
        warnings.append("no entry note (meta vh-entry)")
    else:
        found = list(vault.glob("**/%s.md" % re.sub(r"([\[\]*?])", r"[\1]", entry)))
        if not found:
            warnings.append("the entry note does not exist yet: %s" % entry)
        else:
            note = unicodedata.normalize("NFC", found[0].read_text(encoding="utf-8"))
            if not re.search(r"\[\[%s(?:\|[^\]]*)?\]\]" % re.escape(unicodedata.normalize("NFC", path.name)), note):
                warnings.append("the entry note does not link [[%s]]: %s" % (path.name, entry))
    return errors, warnings


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    notes_by_vault, failed = {}, False
    for target in sys.argv[1:]:
        errors, warnings = check(target, notes_by_vault)
        failed = failed or bool(errors)
        print("%s: %d error(s), %d warning(s)" % (target, len(errors), len(warnings)))
        for item in errors:
            print("  ERROR " + item)
        for item in warnings:
            print("  WARN  " + item)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

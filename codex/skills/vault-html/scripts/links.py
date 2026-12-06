#!/usr/bin/env python3
"""List, section by section, words that have a note but no link in that section.

  links.py PAGE...

A word is a note title (also without a trailing "とは" or "(...)"), or a text the page already
uses for a link. An empty note is left out, and a note that only says "= [[X]]" stands for X.
Headings, <summary> lines, source labels, code, and SVG are not looked at. These are candidates:
drop the ones used in another sense, and look for the same concept under other words.
"""
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

SKIP = {"h1", "h2", "h3", "h4", "h5", "h6", "summary", "pre", "code", "svg", "script", "style"}
VOID = {"meta", "br", "hr", "img", "input", "link", "source", "wbr"}
nfc = lambda s: unicodedata.normalize("NFC", s)


class Body(HTMLParser):
    """Collect, per <section> of <main>, the linkable text and the notes linked there."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.sections, self.current, self.link, self.words = [], [], None, None, {}
        self.label = 0  # depth inside a source label (.vh-src)

    def handle_starttag(self, tag, attributes):
        a = dict(attributes)
        if tag == "section" and self.current is None:
            self.current = {"id": a.get("id", ""), "title": "", "text": [], "linked": set()}
            self.sections.append(self.current)
        if tag == "a" and "wl" in (a.get("class") or "").split():
            self.link = nfc(a.get("data-note") or "")
            # a link to a heading or block counts apart from the term link of the section
            if self.current is not None and "#" not in self.link:
                self.current["linked"].add(self.link)
        if tag not in VOID:
            self.stack.append(tag)
            if tag == "span" and (self.label or "vh-src" in (a.get("class") or "").split()):
                self.label += 1

    def handle_endtag(self, tag):
        if tag == "span" and self.label:
            self.label -= 1
        if tag in self.stack:
            while self.stack.pop() != tag:
                pass
        if tag == "a":
            self.link = None
        if tag == "section" and "section" not in self.stack:
            self.current = None

    def handle_data(self, data):
        data = nfc(data)
        if self.link and "#" not in self.link and data.strip():
            self.words.setdefault(data.strip(), self.link)
        if self.current is None:
            return
        if "h2" in self.stack:
            self.current["title"] += data
        elif not self.link and not self.label and not SKIP.intersection(self.stack):
            self.current["text"].append(data)


def content_note(path):
    """The note a reader should land on: None for an empty note, the target for a pure alias."""
    text = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    text = re.sub(r"(?m)^(#[^\s#]+\s*)+$", "", text).strip()
    alias = re.fullmatch(r"=\s*\[\[([^\]|#]+)(?:\|[^\]]*)?\]\]", text)
    if alias:
        target = path.parent / (alias.group(1) + ".md")
        if target.is_file() and not re.match(r"\s*=\s*\[\[", target.read_text(encoding="utf-8", errors="replace")):
            return content_note(target)
        return None
    return nfc(path.stem) if text else None


def titles(vault):
    found, targets = {}, {}
    for path in sorted(vault.glob("*.md")):
        name = nfc(path.stem)
        targets[name] = content_note(path)
        if re.match(r"\d{4}-\d{2}-\d{2}", name):
            continue
        if targets[name] is None:
            continue
        short = re.sub(r"\s*(とは|\([^)]*\)|（[^）]*）)$", "", name).strip()
        for word in (name, short):
            if len(word) >= 3 or re.fullmatch(r"[A-Z+]{3,}", word):
                if word == name or word not in found:
                    found[word] = targets[name]
    return found


def pattern(word):
    """Match a word only where it is not the inside of a longer Latin or katakana word."""
    head = tail = ""
    for run in (r"A-Za-z0-9_", r"ァ-ヺー"):
        if re.match("[%s]" % run, word):
            head = "(?<![%s])" % run
        if re.search("[%s]$" % run, word):
            tail = "(?![%s])" % run
    return head + re.escape(word) + tail


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for target in sys.argv[1:]:
        page = Path(target).resolve()
        text = page.read_text(encoding="utf-8")
        body = Body()
        body.feed(text[text.index("<main"):text.rindex("</main>")])
        words = titles(build.vault_of(page))
        vault = build.vault_of(page)
        for word, note in body.words.items():
            path = vault / (note + ".md")
            note = content_note(path) if path.is_file() else note
            if note and 2 <= len(word) <= 40:
                words[word] = note
        own = nfc(page.stem)
        # longest first, so that a longer term hides the shorter word inside it
        ordered = sorted(words, key=len, reverse=True)
        matcher = re.compile("|".join(pattern(w) for w in ordered)) if ordered else None
        rows, total = [], 0
        for section in body.sections:
            missing = {}
            for piece in section["text"]:
                for hit in matcher.finditer(piece) if matcher else ():
                    note = words[hit.group(0)]
                    if note not in section["linked"] and note not in (own, page.name):
                        missing.setdefault(note, hit.group(0))
            if missing:
                total += len(missing)
                rows.append((section["id"], section["title"].strip(), missing))
        print("%s: %d candidate(s) in %d section(s)" % (page.name, total, len(rows)))
        for identifier, title, missing in rows:
            print("  #%s %s" % (identifier, title))
            for note, word in missing.items():
                print("      %s  ->  %s" % (word, note))


if __name__ == "__main__":
    main()

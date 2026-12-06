#!/usr/bin/env python3
"""Print the Japanese prose of a vault HTML page as plain Markdown blocks, for prose checks.

  prose.py PAGE

SVG labels, code blocks, the side menu, style and script are left out.
"""
import sys
from html.parser import HTMLParser
class X(HTMLParser):
    BLOCK = {"p","li","h1","h2","h3","h4","summary","figcaption","th","td","tr","div","section","figure","table","ul","ol","details","header","main"}
    def __init__(self):
        super().__init__(convert_charrefs=True); self.out=[]; self.buf=""; self.skip=0; self.pre=""
    def flush(self):
        t=" ".join(self.buf.split()); 
        if t and self.pre=="|": self.row.append(t)
        elif t: self.out.append(self.pre+t)
        self.buf=""
    def handle_starttag(self,tag,a):
        if tag in ("svg","style","script","pre","nav") or (tag=="details" and "vh-toc" in dict(a).get("class","")): self.skip+=1
        if self.skip: return
        if tag in self.BLOCK:
            self.flush(); self.pre={"h1":"# ","h2":"## ","h3":"### ","li":"- ","summary":"Q: ","figcaption":""}.get(tag,"")
            if tag=="tr": self.row=[]
            if tag in ("td","th"): self.pre="|"
        d=dict(a)
        if "data-label" in d: self.out.append("[切替] "+d["data-label"])
    def handle_endtag(self,tag):
        if tag in ("svg","style","script","pre","nav"): self.skip-=1; return
        if tag=="details" and self.skip: self.skip-=1; return
        if self.skip: return
        if tag in self.BLOCK:
            self.flush()
            if tag=="tr" and getattr(self,"row",None): self.out.append("| "+" | ".join(self.row)+" |"); self.row=[]
            self.pre=""
    def handle_data(self,d):
        if not self.skip: self.buf+=d
s=open(sys.argv[1],encoding="utf-8").read(); s=s[s.index('<main'):s.rindex('</main>')]
s=s.replace("</span><b>","</span>: <b>")  # bar labels and values
x=X(); x.row=[]; x.feed(s); x.flush()
body=[l for l in x.out if any(ord(c)>0x3000 for c in l) and not l.startswith("<")]
print("\n\n".join(body))

#!/usr/bin/env python3
"""Assemble one status-dashboard HTML from per-project data written by owners.

Usage: render.py ROOT [--out FILE] [--no-snapshot]

ROOT layout (see references/schema.md):
  ROOT/dashboard.json                     optional config
  ROOT/data/<project>/project.json        project section (owner writes)
  ROOT/data/<project>/issues/<id>.json    issue sections (owner writes)
  ROOT/data/<project>/diagrams/<name>.svg pre-rendered diagrams (owner draws)
  ROOT/build/dashboard.html               output
  ROOT/build/snapshots/<YYYY-MM-DD>.json  state per day, for the diff view

No network, standard library only. The script never edits data files.
"""
import argparse, datetime as dt, html, json, os, pathlib, re, sys

SKILL = pathlib.Path(__file__).resolve().parent.parent
e = lambda s: html.escape(str(s)) if s is not None else ""

ST = {"done": ("済", "done"), "in_progress": ("進行中", "prog"),
      "waiting": ("待ち", "wait"), "not_started": ("未着手", "todo")}


# ---------- loading ----------

def load_json(p):
    try:
        return json.loads(p.read_text())
    except Exception as ex:  # report and keep going: one broken file must not hide the rest
        return {"_error": f"{p.name}: {ex}"}


def natural_key(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", str(s))]


def load(root, cfg):
    projects = []
    order = cfg.get("projects") or []
    dirs = [d for d in sorted((root / "data").glob("*")) if (d / "project.json").exists()]
    dirs.sort(key=lambda d: (order.index(d.name) if d.name in order else len(order), natural_key(d.name)))
    for d in dirs:
        p = load_json(d / "project.json")
        p.setdefault("id", d.name)
        p["_dir"] = d
        issues = [load_json(f) for f in sorted((d / "issues").glob("*.json"))]
        for f, it in zip(sorted((d / "issues").glob("*.json")), issues):
            it.setdefault("id", f.stem)
        io = p.get("issue_order") or []
        issues.sort(key=lambda it: (io.index(it["id"]) if it["id"] in io else len(io), natural_key(it["id"])))
        p["_issues"] = issues
        projects.append(p)
    return projects


# ---------- safety ----------

def leak_check(root, cfg):
    pats = [re.compile(x) for x in cfg.get("forbid_patterns", [])]
    pats.append(re.compile(r"https?://(localhost|127\.0\.0\.1)[:/]"))
    bad = []
    for f in sorted((root / "data").glob("*/**/*.json")) + sorted((root / "data").glob("*/project.json")):
        t = f.read_text()
        for p in pats:
            m = p.search(t)
            if m:
                bad.append(f"{f.relative_to(root)}: {p.pattern} -> {m.group(0)[:40]}")
    return sorted(set(bad))


# ---------- links ----------

def inbox_port(cfg):
    if os.environ.get("PLANNOTATOR_PORT"):
        return os.environ["PLANNOTATOR_PORT"]
    f = pathlib.Path(os.path.expanduser(cfg.get("inbox_state", "~/.plannotator/inbox/inbox.json")))
    try:
        return str(json.loads(f.read_text())["port"])
    except Exception:
        return None


class Links:
    def __init__(self, cfg):
        self.port = inbox_port(cfg)
        self.owner = cfg.get("github_owner")
        self.repo = cfg.get("default_repo")

    def thread(self, tid, name=None, label=None):
        if not tid:
            return ""
        txt = label or name or "スレッド"
        if not self.port:
            return f'<span class="thread" title="{e(tid)}">🧵 {e(txt)}</span>'
        return (f'<a class="thread" href="http://localhost:{self.port}/#thread={e(tid)}" '
                f'title="{e(name or tid)}">🧵 {e(txt)}</a>')

    SKIP = re.compile(r"(<svg\b.*?</svg>|<style\b.*?</style>|<script\b.*?</script>|<a\b.*?</a>|<[^>]+>)", re.S | re.I)
    REF = re.compile(r"(?<![\w&/#])(?:(?P<owner>[A-Za-z][\w-]*)/)?(?P<repo>[a-z][a-z0-9_.-]*[a-z0-9])?#(?P<n>\d{3,5})\b", re.ASCII)

    def _sub(self, m):
        owner = m["owner"] or self.owner
        repo = m["repo"] or self.repo
        if not owner or not repo or (not m["repo"] and len(m["n"]) < 4):
            return m.group(0)  # bare '#333' is more likely a colour than a PR
        return (f'<a class="pr" href="https://github.com/{owner}/{repo}/pull/{m["n"]}" '
                f'target="_blank" rel="noopener">{repo}#{m["n"]}</a>')

    def linkify(self, text):
        parts = self.SKIP.split(text)
        return "".join(p if i % 2 else self.REF.sub(self._sub, p) for i, p in enumerate(parts))


# ---------- diagrams ----------

class Diagrams:
    def __init__(self):
        self.seen = {}

    def svg(self, proj, name):
        f = proj["_dir"] / "diagrams" / f"{name}.svg"
        if not name or not f.exists():
            return f'<p class="sub">図 {e(name)} はまだありません</p>'
        t = re.sub(r"<\?xml[^>]*>", "", f.read_text())
        m = re.search(r'<svg\b[^>]*\bid="([^"]+)"', t)
        key = f'{proj["id"]}/{name}'
        n = self.seen.get(key, 0) + 1
        self.seen[key] = n
        if m:  # give every copy its own id so markers (url(#...)) never point at another copy
            old = m.group(1)
            new = re.sub(r"[^\w-]", "-", f'{proj["id"]}-{old}-c{n}')
            t = t.replace(old, new)
        return f'<div class="dg">{t}</div>'


# ---------- small parts ----------

def chip(status):
    label, cls = ST.get(status, (status or "?", "todo"))
    return f'<span class="chip {cls}">{e(label)}</span>'


def progress(phases):
    if not phases:
        return '<span class="sub">段階なし</span>'
    segs = "".join(f'<i class="{ST.get(p.get("status"), ("", "todo"))[1]}" title="{e(p.get("name"))}"></i>' for p in phases)
    done = sum(p.get("status") == "done" for p in phases)
    return f'<div class="bar">{segs}</div><div class="sub">{done} / {len(phases)} 済</div>'


def parse_ts(s):
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(str(s)[:16], fmt)
        except Exception:
            pass
    return None


def seen(obj):
    """Latest of updated_at (content written) and checked_at (checked, unchanged)."""
    ts = [t for t in (parse_ts(obj.get(k) or "") for k in ("updated_at", "checked_at")) if t]
    return max(ts) if ts else None


def fresh(obj, now, stale_h):
    ts = obj.get("updated_at")
    by = obj.get("updated_by") or "?"
    t = seen(obj)
    if not t:
        return '<span class="chip risk">書いた日時なし</span>'
    age = (now - t).total_seconds() / 3600
    cls = "risk" if age > stale_h * 2 else "wait" if age > stale_h else "done"
    word = "古い" if age > stale_h else "新しい"
    ut, ct = parse_ts(ts or ""), parse_ts(obj.get("checked_at") or "")
    chk = f' · 変わりなし ({ct.strftime("%m-%d")} 確認)' if ct and (not ut or ct > ut) else ""
    return f'<span class="chip {cls}" title="{word}">{e(ts or "?")} · {e(by)}{chk}</span>'


def lst(xs):
    return "".join(f"<li>{e(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))}</li>" for x in xs or []) or "<li class='sub'>なし</li>"


LONG = 160  # characters: a longer prose string is listed in build/prose-lint.json for its owner to break up


def prose(v):
    """Owner prose. A string is one paragraph; a list is bullets. A bullet is a string or
    {"text": "a claim that stands alone", "sub": [bullets], "detail": prose opened on demand}."""
    if v in (None, "", []):
        return ""
    if isinstance(v, str):
        return f"<p>{e(v)}</p>"
    if isinstance(v, dict):
        v = [v]
    items = []
    for x in v:
        if isinstance(x, dict):
            det = f'<details class="pd"><summary>詳しく</summary>{prose(x["detail"])}</details>' if x.get("detail") else ""
            items.append(f"<li>{e(x.get('text'))}{prose(x.get('sub'))}{det}</li>")
        else:
            items.append(f"<li>{e(x)}</li>")
    return f'<ul class="pl">{"".join(items)}</ul>'


def inline(v):
    """A short field that sits after a label: a string stays inline, a list becomes bullets."""
    return e(v) if isinstance(v, str) or v is None else prose(v)


def position(cp, compact=False, fig=""):
    """current_position: the summary first, then the overview figure (issue view), then the points.
    compact (tables) folds the points."""
    s, pts = cp.get("summary"), cp.get("points")
    if not (s or pts):
        t = cp.get("text") or ""
        if len(t) <= LONG:
            return prose(t)  # the older one-string form
        # A long older string: show its first sentence, then the rest one sentence per bullet,
        # until the owner splits it into summary and points.
        sent = [x for x in re.split(r"(?<=。)", t) if x.strip()]
        s, pts = sent[0], sent[1:]
    head = (f'<p class="lead">{e(s)}</p>' if s else "") + fig
    if not pts:
        return head
    n = len(pts) if isinstance(pts, list) else 1
    return head + (f'<details class="pd"><summary>詳しく ({n})</summary>{prose(pts)}</details>' if compact else prose(pts))


SKIP_LINT = {"url", "path", "thread_id", "thread_name", "diagram", "key", "id", "home_thread", "source", "docs", "links", "sources", "q", "options", "label", "name"}


def prose_lint(projects):
    """Where owners wrote long unbroken prose, per project, so the keeper can ask them to restructure."""
    def walk(v, where, out):
        if isinstance(v, str):
            if len(v) > LONG:
                out.append({"where": where, "chars": len(v)})
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{where}[{i}]", out)
        elif isinstance(v, dict):
            for k, x in v.items():
                if k not in SKIP_LINT and not k.startswith("_"):
                    walk(x, f"{where}.{k}" if where else k, out)
    res = {}
    for p in projects:
        out = []
        for o, pre in [(p, "")] + [(it, it["id"]) for it in p.get("_issues", [])]:
            cp = o.get("current_position") or {}
            if len(cp.get("text") or "") > LONG and not (cp.get("summary") or cp.get("points")):
                out.append({"where": f"{pre + '.' if pre else ''}current_position", "chars": len(cp["text"]), "why": "summary と points に分けていない"})
            walk({k: x for k, x in o.items() if k not in ("_issues", "current_position")}, pre, out)
            walk({k: x for k, x in cp.items() if k != "text"}, f"{pre + '.' if pre else ''}current_position", out)
        if out:
            res[p["id"]] = out
    return res


def src_bar(o):
    s = o.get("source") or o.get("notion_source")
    if not s:
        return ""
    return f'<div class="srcbar">📓 元の issue: <a href="{e(s.get("url"))}" target="_blank" rel="noopener">{e(s.get("ref") or s.get("url"))}</a></div>'


def links_bar(o):
    ls = o.get("links") or []
    if not ls:
        return ""
    return '<div class="srcbar">🔗 ' + " · ".join(
        f'<a href="{e(x.get("url"))}" target="_blank" rel="noopener">{e(x.get("text") or x.get("url"))}</a>' for x in ls) + "</div>"


def docs_bar(o):
    ds = o.get("docs") or []
    if not ds:
        return ""
    return '<div class="srcbar">📄 読み物: ' + " · ".join(
        f'<a href="{e(pathlib.Path(os.path.expanduser(d.get("path", ""))).as_uri() if str(d.get("path", "")).startswith(("/", "~")) else d.get("path"))}" target="_blank" rel="noopener">{e(d.get("label") or d.get("path"))}</a>'
        for d in ds) + "</div>"


def cc_items(xs):
    out = []
    for x in xs or []:
        if isinstance(x, dict):
            out.append(f"<li>{('<b>' + e(x['label']) + '</b>: ') if x.get('label') else ''}{inline(x.get('text'))}</li>")
        else:
            out.append(f"<li>{e(x)}</li>")
    return "".join(out) or "<li class='sub'>なし</li>"


def period(o):
    pr = o.get("period") or {}
    if not (pr.get("start") or pr.get("end")):
        return ""
    return f' · 期間: {e(pr.get("start") or "?")} 〜 {e(pr.get("end") or "?")}'


MISSING = '<span class="chip risk">担当がまだ書いていません</span>'


def or_missing(s):
    return e(s) if s else MISSING


def iview(p, it):
    return f'i:{p["id"]}/{it["id"]}'


def nav(view, label):
    return f'<a href="#{e(view)}" data-target="{e(view)}">{label}</a>'


def turns_html(L, items, default_tid=None):
    out = []
    for h in items:
        tid = h.get("thread_id") or default_tid
        tl = L.thread(tid, label="答える場所") if tid else ""
        meta = " · ".join(x for x in [h.get("key") or "", (h.get("since") or "") and f'{h["since"]} から'] if x)
        out.append(f"<li>{e(h.get('what'))} <span class='sub'>{e(meta)}</span> {tl}</li>")
    return "".join(out) or "<li class='sub'>なし</li>"


def first_thread(o):
    th = o.get("threads") or []
    if th:
        return th[0].get("thread_id"), th[0].get("thread_name")
    ht = o.get("home_thread") or {}
    if ht.get("thread_id"):
        return ht["thread_id"], ht.get("thread_name")
    if o.get("thread_id"):
        return o["thread_id"], o.get("thread_name")
    return None, None


# ---------- issue view ----------

def arch_rows(a, key):
    rows = []
    for r in a.get(key, []) or []:
        if isinstance(r, dict):
            rows.append((r.get("label"), r.get("diagram"), r.get("cls", "todo"), r.get("cap")))
        elif key == "head":
            rows.append((r[0], r[1], r[2] if len(r) > 3 else "todo", r[-1]))
        else:
            rows.append((r[0], r[1], "new", r[-1]))
    return rows


ARROW_NOTE = ('<p class="sub">矢印の丸数字の順に読むと、仕組みが追えます。'
              '<span class="chip done">緑</span> 作って確かめた '
              '<span class="chip wait">橙の破線</span> 作業中 '
              '<span class="chip new">紫の破線</span> この段階で足す '
              '<span class="chip prog">青</span> 目指す形 '
              '<span class="chip todo">灰</span> 従来のまま '
              '<span class="chip risk">赤</span> 穴</p>')


POS_NOTE = ('<p class="sub">全体の構成図です。矢印の丸数字の順に読みます。'
            '<span class="chip todo">灰</span> 前からあるもの '
            '<span class="chip done">緑</span> 作って確かめた '
            '<span class="chip wait">橙の破線</span> 作業中 '
            '<span class="chip new">紫の破線</span> これから作る</p>')


def position_fig(D, p, cp):
    """current_position.diagram: one overview figure of where the issue stands, coloured by state."""
    if not cp.get("diagram"):
        return ""
    cap = f'<div class="archcap">{inline(cp.get("diagram_cap"))}</div>' if cp.get("diagram_cap") else ""
    return f'<div class="posfig">{POS_NOTE}{cap}{D.svg(p, cp["diagram"])}</div>'


def arch_section(D, p, it):
    a = it.get("arch")
    if not a:
        return ""
    vid = re.sub(r"[^\w-]", "-", iview(p, it))
    head = "".join(
        f'<div class="archrow"><div class="sh"><span class="chip {e(cls)}">{e(lab)}</span></div>'
        f'<div class="archcap">{inline(cap)}</div>{D.svg(p, name)}</div>'
        for lab, name, cls, cap in arch_rows(a, "head"))
    steps = arch_rows(a, "steps")
    out = f'<h3>構成図: 従来 / 現状 / 目指す形</h3>{ARROW_NOTE}{head}' if head else ""
    if steps:
        tabs = "".join(f'<button class="mstab{" on" if i == 0 else ""}" data-m="{vid}-{i}">{e(lab)}</button>'
                       for i, (lab, _, _, _) in enumerate(steps))
        panes = "".join(f'<div class="mspane{" on" if i == 0 else ""}" data-m="{vid}-{i}">'
                        f'<div class="archcap"><b>{e(lab)}</b>: {inline(cap)}</div>{D.svg(p, name)}</div>'
                        for i, (lab, name, _, cap) in enumerate(steps))
        out += ('<h3>マイルストーンごとの構成図の差分</h3>'
                '<p class="sub">ボタンで段階を切り替えます。紫の破線が、その段階で新しく足すものです。</p>'
                f'<div class="msmap"><nav class="mstabs">{tabs}</nav><div class="mspanes">{panes}</div></div>')
    return out


def decisions_section(L, D, p, it):
    ds = it.get("decisions") or []
    if not ds:
        return ""
    vid = re.sub(r"[^\w-]", "-", iview(p, it))
    tabs, panes = [], []
    for i, d in enumerate(ds):
        did = f'{vid}-{re.sub(r"[^\w-]", "-", str(d.get("id", i)))}'
        undecided = str(d.get("decision", "")).startswith("未決")
        tabs.append(f'<button class="dtab{" on" if i == 0 else ""}{" undec" if undecided else ""}" data-d="{did}">{e(d.get("label") or d.get("id"))}</button>')
        opts = "".join(f"<li>{e(o)}</li>" for o in d.get("options", []))
        dia = ""
        if d.get("diagram"):
            dia = f'<div class="ddia"><div class="dcap">図: {e(d.get("diagram_cap", ""))} (丸数字の順に読む)</div>{D.svg(p, d["diagram"])}</div>'
        bycls = "by-h" if str(d.get("by", "")).startswith("human") else "by-s"
        tl = L.thread(d.get("thread_id"), label="決めたスレッド")
        panes.append(
            f'<div class="dpane{" on" if i == 0 else ""}" data-d="{did}">'
            f'<div class="dq"><b>論点</b>: {e(d.get("q"))}</div>'
            f'<div class="dopts"><b>案</b><ul>{opts}</ul></div>'
            f'<div class="ddec{" undec" if undecided else ""}"><span class="who {bycls}">{e(d.get("by"))} · {e(d.get("date"))}</span>'
            f'<b>決定</b>: {inline(d.get("decision"))}</div>'
            f'<div class="dwhy"><b>経緯</b>: {inline(d.get("why"))}</div>'
            f'{f"<div class=dnote>{tl}</div>" if tl else ""}{dia}</div>')
    return ('<h3>論点と決定</h3>'
            '<p class="sub">左のボタンで論点を切り替えます。<span class="who by-h">緑</span> は human の決定、'
            '<span class="who by-s">灰</span> は担当の判断、<span class="chip wait">橙の枠</span> は未決です。</p>'
            f'<div class="dmap"><nav class="dtabs">{"".join(tabs)}</nav><div class="dpanes">{"".join(panes)}</div></div>')


def issue_section(L, D, p, it, now, stale_h):
    if it.get("_error"):
        return f'<section data-view="{e(iview(p, it))}"><h2>{e(it["id"])}</h2><p class="chip risk">読めない: {e(it["_error"])}</p></section>'
    cp = it.get("current_position") or {}
    tid, tname = first_thread(it)
    threads = it.get("threads") or ([{"thread_id": tid, "thread_name": tname}] if tid else [])
    tbar = "".join(f'<li>{L.thread(t.get("thread_id"), t.get("thread_name"))} <span class="sub">{e(t.get("project") or "")} {e(t.get("note") or "")}</span></li>' for t in threads)
    tbar = f'<details class="threads" open><summary>担当のスレッド</summary><ul>{tbar}</ul></details>' if tbar else '<p class="chip risk">担当のスレッドがありません</p>'
    prs = " ".join(e(x) for x in it.get("related_prs", [])) or "なし"
    phases = []
    for ph in it.get("phases", []):
        cls = ST.get(ph.get("status"), ("", "todo"))[1]
        ptl = ""
        if ph.get("status") in ("waiting", "in_progress"):
            ptl = L.thread(ph.get("thread_id") or tid, label="ここで答える")
        det = f'<details class="phd"><summary>詳しい中身と経緯</summary>{prose(ph["detail"])}</details>' if ph.get("detail") else ""
        phases.append(
            f'<li class="ph p-{cls}"><div class="phh">{chip(ph.get("status"))}<b>{e(ph.get("name"))}</b> '
            f'<span class="sub">{e(ph.get("date") or "")}{" · 推測" if ph.get("confidence") == "inferred" else ""}</span> {ptl}</div>'
            f'<div class="phw">{inline(ph.get("what"))}</div>{det}</li>')
    nxt = "".join(f"<li><b>{e(n.get('who'))}</b>: {e(n.get('what'))}</li>" for n in it.get("next_action", [])) or "<li class='sub'>なし</li>"
    conf = " · 推測" if cp.get("confidence") == "inferred" else ""
    return f"""<section data-view="{e(iview(p, it))}">
<div class="crumb">{nav('all', '全体')} › {nav('p:' + p['id'], e(p.get('short') or p['id']))} › {e(it['id'])}</div>
<h2>{e(it['id'])} {e(it.get('title'))}</h2>
{src_bar(it)}
<p class="sub">担当: {e(it.get('owner'))}{(' (' + e(it.get('owner_state')) + ')') if it.get('owner_state') else ''} · 状態: {e(it.get('bd_status') or '')} · PR: {prs}</p>
<p class="sub">この欄を最後に書いた日時: {fresh(it, now, stale_h)}{period(it)}</p>
{links_bar(it)}
{docs_bar(it)}
{tbar}
<div class="goal"><b>ゴール</b>: {inline(it.get('goal'))}</div>
{arch_section(D, p, it)}
<div class="now"><b>いまの位置</b> <span class="sub">({e(cp.get('as_of'))}{conf})</span> {L.thread(tid, tname, '担当のスレッド')}{position(cp, fig=position_fig(D, p, cp))}</div>
<div class="two"><div class="card"><h3>あなたの番</h3><ul>{turns_html(L, it.get('human_turn', []), tid)}</ul></div>
<div class="card"><h3>次の一手</h3><ul>{nxt}</ul></div></div>
<h3>マイルストーン</h3><ol class="phs">{''.join(phases) or "<li class='sub'>なし</li>"}</ol>
{decisions_section(L, D, p, it)}
<details><summary>依存・前提</summary><ul>{lst(it.get('blockers'))}</ul></details>
<details><summary>未確認のこと</summary><ul>{lst(it.get('unverified'))}</ul></details>
<details><summary>出どころ</summary><ul>{lst(it.get('sources'))}</ul></details>
</section>"""


# ---------- project view ----------

DONE_WORDS = {"closed", "done", "完了", "済"}
TODO_WORDS = {"not_started", "todo", "未着手"}


def issue_state(it):
    """'done' when closed or every phase is done, 'todo' when not started, else 'open'."""
    st = str(it.get("bd_status") or "").lower()
    if st in DONE_WORDS:
        return "done"
    if st in TODO_WORDS:
        return "todo"
    ph = it.get("phases") or []
    return "done" if ph and all(x.get("status") == "done" for x in ph) else "open"


def all_turns(p):
    out = [(None, h) for h in p.get("human_turn", [])]
    for it in p["_issues"]:
        out += [(it, h) for h in it.get("human_turn", [])]
    return out


def project_section(L, p, now, stale_h):
    if p.get("_error"):
        return f'<section data-view="p:{e(p["id"])}"><h2>{e(p["id"])}</h2><p class="chip risk">読めない: {e(p["_error"])}</p></section>'
    cp = p.get("current_position") or {}
    ht = p.get("home_thread") or {}
    rows = []
    for it in p["_issues"]:
        icp = it.get("current_position") or {}
        tid, tname = first_thread(it)
        n = len(it.get("human_turn", []))
        rows.append(f"""<tr data-st="{issue_state(it)}"><td class="c-id">{nav(iview(p, it), '<b>' + e(it['id']) + '</b>')}<div class="sub">{e(it.get('owner'))}</div></td>
<td class="c-txt">{e(it.get('title'))}</td><td class="pcol">{progress(it.get('phases', []))}</td>
<td class="c-long">{position(icp, True)}<div class="sub">{e(icp.get('as_of'))} 時点 {L.thread(tid, tname, '担当のスレッド')}</div></td>
<td class="num">{f'<span class="chip wait">{n}</span>' if n else '<span class="sub">なし</span>'}</td><td class="c-date">{fresh(it, now, stale_h)}</td></tr>""")
    nst = {k: sum(1 for it in p["_issues"] if issue_state(it) == k) for k in ("todo", "open", "done")}
    filt = ('<div class="stf" role="group" aria-label="状態で絞る">'
            f'<button type="button" class="on" data-f="all">すべて ({len(rows)})</button>'
            + (f'<button type="button" data-f="todo">未着手 ({nst["todo"]})</button>' if nst["todo"] else "")
            + f'<button type="button" data-f="open">進行中 ({nst["open"]})</button>'
            f'<button type="button" data-f="done">完了 ({nst["done"]})</button></div>') if rows else ""
    table = filt + ('<div class="tw"><table class="sum iss"><thead><tr><th>issue</th><th>中身</th><th>マイルストーン</th><th>いまの位置</th><th>あなたの番</th><th>欄を書いた日時</th></tr></thead>'
             f'<tbody>{"".join(rows)}</tbody></table></div>') if rows else ""
    turns = []
    for it, h in all_turns(p):
        where = nav(iview(p, it), e(it["id"])) + " " if it else ""
        tid = h.get("thread_id") or (first_thread(it)[0] if it else ht.get("thread_id"))
        turns.append(f"<li>{where}{e(h.get('what'))} <span class='sub'>{e(h.get('since') or '')}</span> {L.thread(tid, label='答える場所')}</li>")
    nxt = "".join(f"<li><b>{e(n.get('who'))}</b>: {e(n.get('what'))}</li>" for n in p.get("next_action", []))
    kd = "".join(f"<li><b>{e(k.get('date'))}</b> {e(k.get('label'))}</li>" for k in p.get("key_dates", []))
    groups = {}
    for r in p.get("rows", []):
        groups.setdefault(r.get("group") or "", []).append(r)
    rows_html = ""
    for g, rs in groups.items():
        def idcell(r):
            if r.get("url"):
                return f'<a href="{e(r["url"])}" target="_blank" rel="noopener">{e(r.get("id"))}</a>'
            return e(r.get("id"))
        body = "".join(
            f"<tr><td class='c-id'>{idcell(r)}</td><td class='c-txt'>{e(r.get('title'))}</td>"
            f"<td class='c-st'>{chip(r.get('status')) if r.get('status') in ST else e(r.get('status'))}</td>"
            f"<td class='sub c-long'>{inline(r.get('note'))}</td></tr>"
            for r in rs)
        rows_html += (f"<h3>{e(g)}</h3>" if g else "") + f'<div class="tw"><table class="rows"><thead><tr><th>id</th><th>題名</th><th>状態</th><th>メモ</th></tr></thead><tbody>{body}</tbody></table></div>'
    return f"""<section data-view="p:{e(p['id'])}">
<div class="crumb">{nav('all', '全体')} › {e(p.get('short') or p['id'])}</div>
<h2>{e(p['id'])} {e(p.get('title'))}</h2>
{src_bar(p)}
<p class="sub">担当: {e(p.get('owner'))}{(' (' + e(p.get('owner_state')) + ')') if p.get('owner_state') else ''} · この欄を最後に書いた日時: {fresh(p, now, stale_h)}</p>
<div class="threadbar">担当のスレッド: {L.thread(ht.get('thread_id'), ht.get('thread_name')) or '<span class="chip risk">なし</span>'}</div>
{docs_bar(p)}
<div class="goal"><b>ゴール</b>: {inline(p.get('goal')) or MISSING}</div>
<div class="now"><b>いまの位置</b> <span class="sub">{('(' + e(cp.get('as_of')) + ')') if cp.get('as_of') else ''}</span>{position(cp) or MISSING}</div>
{('<h3>issue の一覧</h3>' + table) if table else ''}
<div class="two"><div class="card"><h3>あなたの番 ({len(turns)})</h3><ul>{''.join(turns) or "<li class='sub'>なし</li>"}</ul></div>
<div class="card"><h3>次の一手</h3><ul>{nxt or "<li class='sub'>なし</li>"}</ul>{f'<h3>日程</h3><ul>{kd}</ul>' if kd else ''}</div></div>
{rows_html}
{f'<details open><summary>issue をまたぐ決まり</summary><ul>{cc_items(p.get("cross_cutting"))}</ul></details>' if p.get('cross_cutting') else ''}
{f'<details><summary>注記</summary><ul>{lst(p.get("notes"))}</ul></details>' if p.get('notes') else ''}
{f'<details><summary>この版で読めなかったこと</summary><ul>{lst(p.get("gaps"))}</ul></details>' if p.get('gaps') else ''}
</section>"""


# ---------- overview ----------

def overview_section(L, projects, now, stale_h, cfg):
    rows, turns = [], []
    for p in projects:
        cp = p.get("current_position") or {}
        ht = p.get("home_thread") or {}
        at = all_turns(p)
        stale = [it["id"] for it in p["_issues"] if (lambda t: not t or (now - t).total_seconds() / 3600 > stale_h)(seen(it))]
        rows.append(f"""<tr><td class="c-id">{nav('p:' + p['id'], '<b>' + e(p['id']) + '</b>')}<div class="sub">{e(p.get('owner'))}</div></td>
<td class="c-txt"><b>{e(p.get('title'))}</b><div class="sub">{inline(p.get('goal'))}</div></td>
<td class="c-long">{position(cp, True) or MISSING}<div class="sub">{(e(cp.get('as_of')) + ' 時点') if cp.get('as_of') else ''} {L.thread(ht.get('thread_id'), ht.get('thread_name'), '担当のスレッド')}</div></td>
<td class="num">{f'<span class="chip wait">{len(at)}</span>' if at else '<span class="sub">なし</span>'}</td>
<td class="c-date">{fresh(p, now, stale_h)}{f'<div class="sub">古い issue の欄: {e(", ".join(stale))}</div>' if stale else ''}</td></tr>""")
        pt = []
        for it, h in at:
            tid = h.get("thread_id") or (first_thread(it)[0] if it else ht.get("thread_id"))
            where = nav(iview(p, it), e(it["id"])) if it else nav("p:" + p["id"], e(p["id"]))
            pt.append(f"<li>{where} {e(h.get('what'))} <span class='sub'>{e(h.get('since') or '')}</span> {L.thread(tid, label='答える場所')}</li>")
        if pt:
            turns.append(f'<details class="tgrp"><summary>{e(p["id"])} {e(p.get("title"))} ({len(pt)} 件)</summary><ul class="turns">{"".join(pt)}</ul></details>')
    nturns = sum(len(all_turns(p)) for p in projects)
    return f"""<section data-view="all">
<h2>全体</h2>
<div class="tw"><table class="sum"><thead><tr><th>プロジェクト</th><th>目的</th><th>いまの位置</th><th>あなたの番</th><th>欄を書いた日時</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class="legend">欄を書いた日時: <span class="chip done">{stale_h} 時間以内</span><span class="chip wait">{stale_h} 時間を過ぎた</span><span class="chip risk">{stale_h * 2} 時間を過ぎた・日時なし</span> 中身は各プロジェクトの担当が書いています。</p>
<h3>あなたの番 (全プロジェクト、{nturns} 件)</h3><p class="sub">プロジェクトを押すと開きます。</p>{''.join(turns) or "<p class='sub'>なし</p>"}
</section>"""


# ---------- diff ----------

def snapshot(projects):
    snap = {}
    for p in projects:
        base = {k: v for k, v in p.items() if not k.startswith("_")}
        snap[p["id"]] = {"project": base, "issues": {it["id"]: it for it in p["_issues"]}}
    return snap


def text_of(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True)


def diff_items(old, new):
    """Return a list of (label, before, after) for the fields a reader cares about."""
    out = []
    pos = lambda o: {k: v for k, v in (o.get("current_position") or {}).items() if k not in ("as_of", "confidence")}
    if text_of(pos(old)) != text_of(pos(new)):
        out.append(("いまの位置", pos(old), pos(new)))
    op = {ph.get("name"): ph for ph in old.get("phases", [])}
    for ph in new.get("phases", []):
        o = op.get(ph.get("name"))
        if not o:
            out.append(("段階を足した", None, f'{ph.get("name")} ({ST.get(ph.get("status"), (ph.get("status"),))[0]})'))
        elif o.get("status") != ph.get("status"):
            out.append((f'段階「{ph.get("name")}」', ST.get(o.get("status"), (o.get("status"),))[0], ST.get(ph.get("status"), (ph.get("status"),))[0]))
    od = {d.get("id"): d for d in old.get("decisions", [])}
    for d in new.get("decisions", []):
        o = od.get(d.get("id"))
        if not o:
            out.append(("論点を足した", None, f'{d.get("label")}: {d.get("decision")}'))
        elif o.get("decision") != d.get("decision"):
            out.append((f'論点「{d.get("label")}」の決定', o.get("decision"), d.get("decision")))
    ow = {text_of(h.get("what")): h.get("what") for h in old.get("human_turn", [])}
    nw = {text_of(h.get("what")): h.get("what") for h in new.get("human_turn", [])}
    for w in sorted(set(nw) - set(ow)):
        out.append(("あなたの番が増えた", None, nw[w]))
    for w in sorted(set(ow) - set(nw)):
        out.append(("あなたの番が済んだ・消えた", ow[w], None))
    on = {text_of(n) for n in old.get("next_action", [])}
    for n in new.get("next_action", []):
        if text_of(n) not in on:
            out.append(("次の一手", None, f'{n.get("who")}: {n.get("what")}'))
    return out


def phase_track(old, new):
    """Phase boxes in order; the boxes whose status moved show before → after.
    Runs of unmoved done or not-started phases fold into one box, so the row stays short."""
    op = {ph.get("name"): ph.get("status") for ph in (old or {}).get("phases", [])}
    boxes, run = [], []

    def flush():
        if run:
            st = run[0].get("status")
            cls = ST.get(st, ("", "todo"))[1]
            names = " / ".join(ph.get("name") or "" for ph in run)
            boxes.append(f'<div class="pb {cls} fold" title="{e(names)}"><b>{e(ST.get(st, (st,))[0])} {len(run)} 段階</b>'
                         f'<span class="mv q">{e(run[0].get("name"))}{" ほか" if len(run) > 1 else ""}</span></div>')
            run.clear()
    for ph in new.get("phases", []):
        st, was = ph.get("status"), op.get(ph.get("name"), "-")
        moved = old is not None and was != st
        if not moved and st in ("done", "not_started"):
            if run and run[0].get("status") != st:
                flush()
            run.append(ph)
            continue
        flush()
        cls = ST.get(st, ("", "todo"))[1]
        tag = (f'<span class="mv">{e(ST.get(was, (was,))[0]) if was != "-" else "新"} → {e(ST.get(st, (st,))[0])}</span>'
               if moved else f'<span class="mv q">{e(ST.get(st, (st,))[0])}</span>')
        boxes.append(f'<div class="pb {cls}{" moved" if moved else ""}" title="{e(ph.get("what") or "")}">'
                     f'<b>{e(ph.get("name"))}</b>{tag}</div>')
    flush()
    return f'<div class="track">{"<i>→</i>".join(boxes)}</div>' if boxes else ""


def diff_block(L, old, new, view, title, tid):
    """A compact picture of one section's change, with the text behind folds."""
    d = diff_items(old, new) if old is not None else []
    added = [h for h in new.get("human_turn", []) if old is None or text_of(h.get("what")) not in {text_of(x.get("what")) for x in old.get("human_turn", [])}]
    gone = [w for lab, w, _ in d if lab.startswith("あなたの番が済んだ")]
    moved = [x for x in d if x[0].startswith("段階「")]
    pos = next((x for x in d if x[0] == "いまの位置"), None)
    rest = [x for x in d if not x[0].startswith(("あなたの番", "段階「")) and x[0] != "いまの位置"]
    if old is not None and not d:
        return ""
    chips = []
    if old is None:
        chips.append('<span class="chip new">新しく加わった</span>')
    if moved:
        chips.append(f'<span class="chip done">段階が動いた {len(moved)}</span>')
    if added:
        chips.append(f'<span class="chip wait">あなたの番 +{len(added)}</span>')
    if gone:
        chips.append(f'<span class="chip todo">済んだ・消えた {len(gone)}</span>')
    if pos:
        chips.append('<span class="chip prog">いまの位置が変わった</span>')
    body = phase_track(old, new)
    if added:
        body += '<div class="dl"><b>あなたの番 (増えた)</b><ul>' + "".join(
            f'<li>{e(h.get("what"))} {L.thread(h.get("thread_id") or tid, label="答える場所")}</li>' for h in added) + '</ul></div>'
    if pos:
        body += (f'<details class="dl"><summary>いまの位置 (今の中身)</summary>{position(pos[2])}'
                 f'<details><summary>前の中身</summary><div class="was">{position(pos[1])}</div></details></details>')
    if gone:
        body += '<details class="dl"><summary>済んだ・消えたあなたの番</summary><ul>' + "".join(f'<li class="was">{e(w)}</li>' for w in gone) + '</ul></details>'
    if rest:
        body += '<details class="dl"><summary>そのほかの変化 (次の一手・論点)</summary><ul>' + "".join(
            f'<li><b>{e(lab)}</b>: ' + (f'<span class="was">{e(b)}</span> → ' if b else "") + (e(a) if a else '<span class="sub">なし</span>') + '</li>'
            for lab, b, a in rest) + '</ul></details>'
    return (f'<div class="dblk"><div class="dh">{nav(view, title)} {"".join(chips)} '
            f'{L.thread(tid, label="担当のスレッド") if tid else ""}</div>{body}</div>')


def progress_bar(old, it):
    """A segmented bar of an issue's phases: one cell per phase, coloured by status; moved cells are marked."""
    op = {ph.get("name"): ph.get("status") for ph in (old or {}).get("phases", [])}
    cells = []
    for ph in it.get("phases", []):
        st = ph.get("status")
        moved = old is not None and op.get(ph.get("name")) != st
        cells.append(f'<i class="{ST.get(st, ("", "todo"))[1]}{" mv" if moved else ""}" title="{e(ph.get("name"))}: {e(ST.get(st, (st,))[0])}"></i>')
    if not cells:
        return ""
    done = sum(1 for ph in it.get("phases", []) if ph.get("status") == "done")
    return f'<span class="pbar">{"".join(cells)}</span><span class="sub">済 {done} / {len(cells)} 段階</span>'


def digest_section(L, projects, prev, digest):
    """The keeper's explanation of what moved and what it means, written per day in ROOT/digest/<date>.json."""
    if not digest:
        return ""
    byid = {p["id"]: p for p in projects}
    out = [f'<div class="dg-over">' + "".join(prose(s) for s in digest.get("overview", [])) + '</div>']
    for dp in digest.get("projects", []):
        p = byid.get(dp.get("id"))
        if not p:
            continue
        po = (prev or {}).get(p["id"]) or {}
        ptid = (p.get("home_thread") or {}).get("thread_id")
        rows = []
        for di in dp.get("issues", []):
            it = next((x for x in p["_issues"] if x["id"] == di.get("id")), None)
            if it is None:
                rows.append(f'<li>{prose(di.get("text"))}</li>')
                continue
            oi = po.get("issues", {}).get(it["id"]) if po else None
            tid = first_thread(it)[0] or ptid
            rows.append(f'<li><div class="dg-ih">{nav(iview(p, it), "<b>" + e(it["id"]) + "</b> " + e(it.get("short") or it.get("title") or ""))} '
                        f'{progress_bar(oi, it)} {L.thread(tid, label="担当のスレッド") if tid else ""}</div>{prose(di.get("text"))}</li>')
        nxt = f'<div class="dg-next"><b>次</b>: {inline(dp["next"])}</div>' if dp.get("next") else ""
        fig = ""
        f = digest.get("_dir") / f'{p["id"]}.svg' if digest.get("_dir") else None
        if f and f.exists():
            svg = re.sub(r"<\?xml[^>]*>", "", f.read_text())
            m = re.search(r'<svg\b[^>]*\bid="([^"]+)"', svg)
            if m:  # every figure gets its own id, so styles and markers never point at another figure
                svg = svg.replace(m.group(1), re.sub(r"[^\w-]", "-", f'dg-{p["id"]}'))
            fig = f'<div class="dg-fig">{svg}</div>'
        story = prose(dp.get("story"))
        out.append(f'<div class="card dg"><h3>{nav("p:" + p["id"], e(p["id"]))} <span class="dg-hl">{e(dp.get("headline"))}</span> '
                   f'{L.thread(ptid, label="プロジェクトのスレッド") if ptid else ""}</h3>{story}'
                   f'{fig}{"<ul class=dg-is>" + "".join(rows) + "</ul>" if rows else ""}{nxt}</div>')
    return ('<p class="sub">解説: ' + e(digest.get("written_by") or "") + ' が ' + e(digest.get("written_at") or "")
            + ' に、各担当の欄から書きました。中身の正本は各担当の欄です。帯の 1 マスが 1 段階で、太い枠のマスがこの間に動いた段階です。</p>'
            + '<p class="dg-legend">図の色: <span class="chip done">この間に済んだ・決まった</span><span class="chip wait">チームや人を待つ</span>'
            '<span class="chip prog">次</span><span class="chip todo">前からのこと</span> 矢印の丸数字の順に読むと、何が起きたかを追えます。</p>'
            + "".join(out))


def diff_section(L, projects, prev, prev_name, prev_day="", digest=None):
    if prev is None:
        return ('<section data-view="diff"><h2>前日からの差分</h2>'
                '<p class="sub">比べる前日の記録がまだありません。明日から、前日と今日に変わった欄が出ます。</p></section>')
    blocks, rows = [], []
    for p in projects:
        po = prev.get(p["id"])
        base = {k: v for k, v in p.items() if not k.startswith("_")}
        ptid = (p.get("home_thread") or {}).get("thread_id")
        parts = [diff_block(L, po["project"] if po else None, base, "p:" + p["id"], "プロジェクトの欄", ptid)]
        n_mv = n_add = n_gone = 0
        changed = []
        for it in p["_issues"]:
            oi = (po or {}).get("issues", {}).get(it["id"]) if po else None
            if po is not None and oi is None:
                oi = {}
            b = diff_block(L, oi if po else None, it, iview(p, it), e(it["id"]) + " " + e(it.get("short") or it.get("title") or ""), first_thread(it)[0] or ptid)
            if b:
                parts.append(b)
                changed.append(nav(iview(p, it), e(it["id"])))
                d = diff_items(oi or {}, it)
                n_mv += sum(1 for x in d if x[0].startswith("段階「"))
                n_add += sum(1 for x in d if x[0] == "あなたの番が増えた")
                n_gone += sum(1 for x in d if x[0].startswith("あなたの番が済んだ"))
        parts = [x for x in parts if x]
        if not parts:
            continue
        rows.append(f'<tr><td><a href="#diff" data-jump="diff-{e(p["id"])}"><b>{e(p["id"])}</b></a> <span class="sub">{e(p.get("short") or "")}</span></td>'
                    f'<td>{" ".join(changed) or "<span class=sub>プロジェクトの欄だけ</span>"}</td>'
                    f'<td class="num">{f"<span class=\"chip done\">{n_mv}</span>" if n_mv else "-"}</td>'
                    f'<td class="num">{f"<span class=\"chip wait\">+{n_add}</span>" if n_add else "-"}</td>'
                    f'<td class="num">{f"<span class=\"chip todo\">{n_gone}</span>" if n_gone else "-"}</td></tr>')
        blocks.append(f'<div class="card diff" id="diff-{e(p["id"])}"><h3>{nav("p:" + p["id"], e(p["id"]) + " " + e(p.get("title")))}</h3>{"".join(parts)}</div>')
    head = (f'<p class="sub">{e(prev_name)} の最後の組み立てと比べて、'
            f'{e(prev_day) + " と今日" if prev_day and prev_day != prev_name else "今日"}に変わった欄だけを並べます。'
            '段階の箱は左から順に並び、色は今の状態です (緑: 済、青: 進行中、橙: 待ち、灰: 未着手)。太い枠の箱が、この間に動いた段階です。動いていない済・未着手の段階は 1 つの箱にまとめています (箱に指を置くと名前が出ます)。</p>')
    table = ('<table class="dsum"><tr><th>プロジェクト</th><th>変わった issue (押すと開く)</th><th>段階が動いた</th><th>あなたの番が増えた</th><th>済んだ・消えた</th></tr>'
             + "".join(rows) + '</table>') if rows else ""
    mech = f'{head}{table}{"".join(blocks) or "<p>変わった欄はありません。</p>"}'
    dg = digest_section(L, projects, prev, digest)
    if dg:
        mech = f'<details class="dg-mech"><summary>欄ごとの変化 (自動で比べた一覧。あなたの番の出入りもここ)</summary>{mech}</details>'
    return f'<section data-view="diff"><h2>前日からの差分</h2>{dg}{mech}</section>'


# ---------- page ----------

JS = r"""
(function(){
  var views=[].slice.call(document.querySelectorAll('section[data-view]'));
  var links=[].slice.call(document.querySelectorAll('.side a[data-target]'));
  function show(id){
    if(!views.some(function(v){return v.dataset.view===id;})) id='all';
    views.forEach(function(v){v.hidden=v.dataset.view!==id;});
    var proj=id.indexOf('i:')===0? 'p:'+id.slice(2).split('/')[0] : id;
    links.forEach(function(t){var on=t.dataset.target===id;t.classList.toggle('on',on);t.setAttribute('aria-current',on?'page':'false');});
    [].forEach.call(document.querySelectorAll('.side .grp'),function(g){g.classList.toggle('open',g.dataset.p===proj);});
    document.body.classList.remove('side-open');
    window.scrollTo(0,0);
  }
  document.addEventListener('click',function(ev){
    if(ev.target.closest('.menu-toggle')){document.body.classList.toggle('side-open');return;}
    var j=ev.target.closest('a[data-jump]');
    if(j){ev.preventDefault();var el=document.getElementById(j.dataset.jump);if(el)el.scrollIntoView({behavior:'smooth'});return;}
    var f=ev.target.closest('.stf button');
    if(f){var box=f.parentNode,t=box.nextElementSibling;
      [].forEach.call(box.querySelectorAll('button'),function(x){x.classList.toggle('on',x===f);});
      [].forEach.call(t.querySelectorAll('tbody tr'),function(r){r.hidden=f.dataset.f!=='all'&&r.dataset.st!==f.dataset.f;});
      return;}
    var b=ev.target.closest('.dtab,.mstab');
    if(b){
      var k=b.classList.contains('dtab')?'d':'m', box=b.parentNode.parentNode, id=b.dataset[k];
      [].forEach.call(box.querySelectorAll('[data-'+k+']'),function(x){x.classList.toggle('on',x.dataset[k]===id);});
      return;
    }
    var a=ev.target.closest('a[data-target]'); if(!a) return;
    ev.preventDefault(); show(a.dataset.target);
    try{history.replaceState(null,'','#'+a.dataset.target);}catch(e){}
  });
  show(decodeURIComponent((location.hash||'#all').slice(1)));
})();
"""

EXTRA_CSS = """
.side .grp{display:flex;flex-direction:column;gap:2px;margin-top:4px}
.side .grp .iss{display:none;flex-direction:column;gap:2px;margin-left:12px;border-left:2px solid var(--line);padding-left:4px}
.side .grp.open .iss{display:flex}
.side .sep{height:1px;background:var(--line);margin:8px 4px}
.crumb{font-size:12.5px;color:var(--muted);margin-top:8px}
.crumb a{text-decoration:none}
.ddec.undec{background:var(--wait-bg)}
.dtab.undec{border-color:var(--wait)}
.phd{margin:4px 0 0;padding:4px 10px;font-size:13px}
.was{text-decoration:line-through;color:var(--muted)}
.card.diff{margin:10px 0}
.card.diff h4{margin:8px 0 2px;font-size:14px}
table.rows{margin-top:6px}
ul.turns li{margin:3px 0}
details.threads ul{margin:4px 0;padding-left:18px}
a.thread,span.thread{white-space:nowrap}
details.tgrp ul{margin:4px 0;padding-left:20px}
.dsum td,.dsum th{font-size:13px}
.dg-over{background:var(--card);border-left:4px solid var(--prog);border-radius:6px;padding:6px 14px;margin:8px 0 12px}
.dg-over p{margin:6px 0}
.card.dg{margin:10px 0}
.card.dg h3{margin:4px 0 6px}
.dg-hl{font-weight:600;color:var(--fg)}
ul.dg-is{list-style:none;padding-left:0;margin:6px 0}
ul.dg-is>li{border-top:1px solid var(--line);padding:6px 0}
ul.dg-is ul.pl{padding-left:18px}
ul.dg-is p{margin:4px 0}
.dg-ih{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.pbar{display:inline-flex;gap:2px;vertical-align:middle}
.pbar i{display:inline-block;width:16px;height:12px;border-radius:3px;background:var(--line)}
.pbar i.done{background:var(--done)}.pbar i.prog{background:var(--prog)}.pbar i.wait{background:var(--wait)}.pbar i.todo{background:var(--todo-bg);border:1px solid var(--line)}
.pbar i.mv{outline:2.5px solid var(--fg);outline-offset:1px}
.dg-next{margin:6px 0 2px}
.now p,td p{margin:4px 0}
.posfig{margin:8px 0;padding:8px;background:#fff;border:1px solid #e3e6ee;border-radius:8px}
p.lead{margin:4px 0;font-weight:600}
ul.pl{margin:4px 0;padding-left:20px}
ul.pl ul.pl{margin:2px 0}
ul.pl li{margin:2px 0}
details.pd{margin:2px 0;font-size:.95em}
details.pd>summary{cursor:pointer;color:var(--muted)}
.goal{margin:8px 0}
details.dg-mech{margin-top:16px}
.dg-fig{margin:8px 0;padding:8px;background:#fff;border:1px solid var(--line);border-radius:8px;overflow-x:auto;text-align:center}
.dg-fig svg{max-width:100%;height:auto}
.dg-fig svg foreignObject{overflow:visible}
.dg-legend{font-size:13px}
.dblk{border-top:1px solid var(--line);padding:8px 0 6px}
.dblk:first-of-type{border-top:none}
.dh{font-weight:600;margin-bottom:6px}
.dh .chip{font-weight:600}
.track{display:flex;flex-wrap:wrap;align-items:stretch;gap:4px;margin:4px 0 6px}
.track>i{align-self:center;color:var(--muted);font-style:normal}
.pb{border-radius:8px;padding:4px 8px;font-size:12px;max-width:180px;border:1px solid transparent;opacity:.75}
.pb b{display:block;font-weight:600}
.pb .mv{display:block;font-size:11px}
.pb .mv.q{opacity:.8}
.pb.fold{border-style:dashed;border-color:currentColor}
.pb.moved{opacity:1;border:2.5px solid currentColor;box-shadow:0 1px 4px rgba(0,0,0,.12)}
.dl{margin:4px 0 4px;font-size:13.5px}
.dl ul{margin:2px 0;padding-left:20px}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--out")
    ap.add_argument("--no-snapshot", action="store_true", help="do not record today's snapshot")
    a = ap.parse_args()
    root = pathlib.Path(a.root).expanduser().resolve()
    cfg = load_json(root / "dashboard.json") if (root / "dashboard.json").exists() else {}
    bad = leak_check(root, cfg)
    if bad:
        sys.exit("refusing: forbidden pattern in data (fix the data, not the check):\n  " + "\n  ".join(bad))
    locked = sorted(str(f.parent.name) for f in (root / "data").glob("*/.writing"))
    if locked:
        print("waiting: owners are still writing: " + ", ".join(locked), file=sys.stderr)
        sys.exit(3)
    projects = load(root, cfg)
    now = dt.datetime.now()
    stale_h = int(cfg.get("stale_hours", 48))
    L, D = Links(cfg), Diagrams()

    snapdir = root / "build" / "snapshots"
    today = now.strftime("%Y-%m-%d")
    prevs = sorted(f for f in snapdir.glob("*.json") if f.stem < today) if snapdir.exists() else []
    # Compare with the last state of the day before the previous recorded day, so the
    # view shows the previous day's progress as well as today's (not only overnight).
    base = prevs[-2] if len(prevs) >= 2 else (prevs[-1] if prevs else None)
    prev = load_json(base) if base else None
    prev_day = prevs[-1].stem if prevs else ""
    digs = sorted((root / "digest").glob("*.json")) if (root / "digest").exists() else []
    digest = load_json(digs[-1]) if digs else None
    if digest:
        digest["_dir"] = digs[-1].with_suffix("")  # ROOT/digest/<date>/<project>.svg: one figure per project
    if digest and digest.get("base") != (base.stem if base else None):
        digest = None  # written against another baseline; show only the automatic list

    side = [nav("all", '<span class="tid">全体</span>'), nav("diff", '<span class="tid">前日からの差分</span>'), '<div class="sep"></div>']
    for p in projects:
        n = len(all_turns(p))
        badge = f'<span class="badge">{n}</span>' if n else ""
        iss = "".join(nav(iview(p, it), f'<span class="tid">{e(it["id"])}</span><span class="tnm">{e(it.get("short") or "")}</span>'
                          + (f'<span class="badge">{len(it.get("human_turn", []))}</span>' if it.get("human_turn") else ""))
                      for it in p["_issues"])
        side.append(f'<div class="grp" data-p="p:{e(p["id"])}">'
                    + nav("p:" + p["id"], f'<span class="tid">{e(p["id"])}</span><span class="tnm">{e(p.get("short") or "")}</span>{badge}')
                    + f'<div class="iss">{iss}</div></div>')

    sections = [overview_section(L, projects, now, stale_h, cfg), diff_section(L, projects, prev, base.stem if base else "", prev_day, digest)]
    for p in projects:
        sections.append(project_section(L, p, now, stale_h))
        sections += [issue_section(L, D, p, it, now, stale_h) for it in p["_issues"]]

    css = (SKILL / "assets" / "style.css").read_text() + EXTRA_CSS
    title = cfg.get("title", "現況")
    out = f"""<!doctype html><html lang="ja" data-theme="light"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)}</title><style>{css}</style></head>
<body>
<button class="menu-toggle" aria-label="メニュー">☰ メニュー</button>
<nav class="side"><div class="side-h">{e(title)}</div>{''.join(side)}</nav>
<main>
<h1>{e(title)}</h1>
<p class="sub">組み立て: {now.strftime('%Y-%m-%d %H:%M')}。各欄の中身は、そのプロジェクトの担当が書いています。{e(cfg.get('subtitle', ''))}</p>
{''.join(sections)}
</main>
<script>{JS}</script>
</body></html>"""
    out = L.linkify(out)
    target = pathlib.Path(a.out) if a.out else root / "build" / "dashboard.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(out)
    tmp.replace(target)
    if not a.no_snapshot:
        snapdir.mkdir(parents=True, exist_ok=True)
        (snapdir / f"{today}.json").write_text(json.dumps(snapshot(projects), ensure_ascii=False, default=str))
    lint = prose_lint(projects)
    (root / "build" / "prose-lint.json").write_text(json.dumps(lint, ensure_ascii=False, indent=1))
    n_issues = sum(len(p["_issues"]) for p in projects)
    n_turns = sum(len(all_turns(p)) for p in projects)
    print(f"{target} ({len(out) // 1024} KB, {len(projects)} projects, {n_issues} issues, {n_turns} turns, diff base: {base.stem if base else 'none'}, long prose: {sum(len(v) for v in lint.values())})")


if __name__ == "__main__":
    main()

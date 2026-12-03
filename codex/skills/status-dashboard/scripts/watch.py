#!/usr/bin/env python3
"""Rebuild the dashboard whenever an owner's data changes.

Usage: watch.py ROOT [--interval 60] [--settle 30] [--once]

Polls ROOT/data every --interval seconds (no file-watch tool needed). When files
change and stay unchanged for --settle seconds, and no project holds a `.writing`
lock, it runs render.py and prints one line per rebuild:

  rebuilt 2026-11-30 16:40 alpha,beta turns 6 (+1 -0)   <- "your turn" changed: attach
    + alpha/alpha.2: <the added item>                    <- one line per added or removed item
  rebuilt 2026-11-30 16:52 gamma turns 6              <- no attach needed
  refused 2026-11-30 17:01 <render's message>         <- ask the owner to fix the data

Run it in the background and have the keeper react to each printed line.
The last seen "your turn" items are kept in ROOT/build/watch-state.json, so a
restart compares against the state before it, not against an empty list.
"""
import argparse, json, pathlib, subprocess, sys, time, datetime as dt

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render  # noqa: E402


def signature(data):
    sig = {}
    for f in data.rglob("*"):
        if f.is_file() and f.suffix != ".tmp" and f.name != ".writing":
            st = f.stat()
            sig[str(f.relative_to(data))] = (st.st_mtime_ns, st.st_size)
    return sig


def changed_projects(old, new):
    keys = {k for k in set(old) | set(new) if old.get(k) != new.get(k)}
    return sorted({k.split("/", 1)[0] for k in keys})


def turns(root):
    cfg = render.load_json(root / "dashboard.json") if (root / "dashboard.json").exists() else {}
    out = []
    for p in render.load(root, cfg):
        for it, h in render.all_turns(p):
            out.append(f'{p["id"]}/{it["id"] if it else "-"}: {h.get("what")}')
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--interval", type=int, default=60)
    ap.add_argument("--settle", type=int, default=30)
    ap.add_argument("--once", action="store_true", help="rebuild once now and exit")
    a = ap.parse_args()
    root = pathlib.Path(a.root).expanduser().resolve()
    data, state_f = root / "data", root / "build" / "watch-state.json"
    state = json.loads(state_f.read_text()) if state_f.exists() else {}
    last = {} if a.once else signature(data)
    pending, refused_sig = None, None
    while True:
        now_sig = signature(data)
        if now_sig != last and pending is None:
            pending = (now_sig, time.time(), changed_projects(last, now_sig))
        if pending:
            sig0, t0, projs = pending
            if now_sig != sig0:
                pending = (now_sig, time.time(), sorted(set(projs) | set(changed_projects(sig0, now_sig))))
            elif a.once or time.time() - t0 >= a.settle:
                r = subprocess.run([sys.executable, "-I", str(HERE / "render.py"), str(root)], capture_output=True, text=True)
                stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
                if r.returncode == 3:
                    pass  # an owner holds .writing; try again next tick
                elif r.returncode != 0:
                    if refused_sig != now_sig:
                        print(f"refused {stamp} {(r.stderr or r.stdout).strip()}", flush=True)
                        refused_sig = now_sig
                    last, pending = now_sig, None
                else:
                    new = turns(root)
                    old = state.get("turns", [])
                    plus, minus = len(set(new) - set(old)), len(set(old) - set(new))
                    delta = f" (+{plus} -{minus})" if plus or minus else ""
                    print(f"rebuilt {stamp} {','.join(projs) or '-'} turns {len(new)}{delta}", flush=True)
                    for t in sorted(set(new) - set(old)):
                        print(f"  + {t}", flush=True)
                    for t in sorted(set(old) - set(new)):
                        print(f"  - {t}", flush=True)
                    state["turns"] = new
                    state_f.parent.mkdir(parents=True, exist_ok=True)
                    state_f.write_text(json.dumps(state, ensure_ascii=False, indent=1))
                    last, pending, refused_sig = now_sig, None, None
        if a.once and pending is None:
            return
        time.sleep(min(a.interval, a.settle) if pending else a.interval)


if __name__ == "__main__":
    main()

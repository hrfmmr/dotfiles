---
name: status-dashboard
description: Keep one cross-project status dashboard HTML for a human who supervises many agent-run projects. Each project's owner agent writes its own section as JSON (project.json plus one file per issue, with pre-rendered diagrams); a single keeper agent assembles them into one light-theme HTML with a project → issue drill-down, a "your turn" list across projects, freshness stamps per section, and a diff-since-yesterday view, then re-attaches it for the human. Use when asked to build or run a status dashboard across projects, merge several per-project status HTMLs into one page, define the shared status data schema, ask owners to update their sections, chase stale sections, or when an owner agent must write its section for the dashboard. Trigger on status dashboard, 現況 dashboard, 横断の現況, issues 現況 HTML, project status page, dashboard keeper, write my dashboard section.
---

# status-dashboard

One page for the human, many writers. The keeper assembles and checks; owners write content. The keeper never writes a section's content itself, because a keeper without the project's context produces hearsay.

## Layout

```
ROOT/dashboard.json                      config (assets/dashboard.example.json)
ROOT/data/<project>/project.json         project section   (owner writes)
ROOT/data/<project>/issues/<issue>.json  one file per issue (owner writes)
ROOT/data/<project>/diagrams/<name>.svg  pre-rendered diagrams (owner draws)
ROOT/build/dashboard.html                assembled page (keeper)
ROOT/build/snapshots/<date>.json         last state of each day, for the diff view
ROOT/digest/<date>.json                  the day's explanation of the diff view (keeper writes)
```

Keep ROOT outside git, or git-ignored: sections hold internal state.
Field reference: `references/schema.md`. Page rules the human asked for: `references/viewer-rules.md`. Owner procedure: `references/owner-guide.md`. Standing up the keeper and the rules for agent-to-agent messages: `references/messaging.md`.

## Keeper (the dashboard agent)

1. Set up once: create ROOT, copy `assets/dashboard.example.json` to `ROOT/dashboard.json` and fill it (project order, GitHub owner and default repo for PR links, forbidden patterns, stale hours).
2. Seed: when projects already have their own status JSON, convert it into the layout with a one-off script kept in ROOT (rename fields only, never reword). Set `updated_by` to `<owner> (copied by <keeper>)`.
3. Assemble: `python3 -I <skill>/scripts/render.py ROOT`. It refuses when a data file matches a forbidden pattern or contains a localhost URL; ask the owner to fix the data, never loosen the check to pass. Use `--no-snapshot` for trial renders that must not become the diff baseline.
4. Look before sending: screenshot the overview, one project and one issue view (headless Chrome `--screenshot`) and read them.
5. Watch: run `python3 -I <skill>/scripts/watch.py ROOT` in the background and react to each line it prints. It rebuilds after owners' files settle, waits while a `.writing` lock exists, and reports whether the "your turn" items changed. A `refused` line means a data file failed the check: tell that owner which file.
6. Deliver: attach `build/dashboard.html` to the human's thread again (re-opening an old attachment may show a stale copy) when items were added to or removed from "your turn" (`+`/`-` lines), and once a day in the sweep with a short summary of the diff view. An item only reworded (`~` line, same issue and similar text) does not warrant an attachment; list it in the next sweep instead. Other rebuilds wait for the next attachment. Put screenshots in the message body.
6a. Explain the diff view once a day, in the sweep: write `ROOT/digest/<date>.json` with `date`, `base` (the snapshot the diff view compares with; render.py prints it as `diff base`), `written_at`, `written_by`, `overview` (the whole picture: a one-sentence gist, then bullets; each item is a string or a list of bullets as in the schema's Prose), and `projects` (each with `id`, `headline`, `story`, `issues` as `{id, text}`, and `next`). Explain what moved and what it means, from the owners' sections only; do not add facts they did not write. Draw one figure per project that moved, as `ROOT/digest/<date>/<project>.svg` (a top-to-bottom flow whose arrows carry ①②③ in the order things happened, coloured: done or decided / waiting on the team or the human / next / earlier), and point to its numbers from the text. The diff view shows the figure under each project's headline, a phase bar per issue, links to the issue views and Inbox threads, and folds the automatic list below. A digest whose `base` differs from today's diff base is not shown.
7. Chase staleness in the daily sweep: sections past `stale_hours` show orange, past twice that red. Ask the owner directly to rewrite them, or to write `checked_at` if nothing changed; route anything that gives an owner a new duty through the coordinator (`references/messaging.md`). In the same sweep, send each owner the entries of `build/prose-lint.json` under their project and ask them to restructure those fields (owner guide, item 9). For a project whose owner is paused, a short-lived sub-agent may fill the section from the tracker, marked `confidence: inferred` and `updated_by: <keeper> via sub-agent`.
8. Keep the dashboard's own decisions and the human's verdicts in the human's thread for this work.

## Owner (an agent that runs one project)

Follow `references/owner-guide.md`. In short: write only under `ROOT/data/<your project>/`, write to a temp file and `mv`, stamp `updated_at` and `updated_by` (or only `checked_at` when nothing changed), keep thread ids (not URLs), draw every diagram arrow with a circled number. The keeper notices the change by itself.

## Changing the page

- Keep `render.py` generic: no organisation, project or repository names in the skill. Put such values in `dashboard.json`, and private procedures in a separate git-ignored skill.
- When the human asks for a change to the page, apply it, then add it to `references/viewer-rules.md` so the next keeper keeps it.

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
```

Keep ROOT outside git, or git-ignored: sections hold internal state.
Field reference: `references/schema.md`. Page rules the human asked for: `references/viewer-rules.md`. Owner procedure: `references/owner-guide.md`.

## Keeper (the dashboard agent)

1. Set up once: create ROOT, copy `assets/dashboard.example.json` to `ROOT/dashboard.json` and fill it (project order, GitHub owner and default repo for PR links, forbidden patterns, stale hours).
2. Seed: when projects already have their own status JSON, convert it into the layout with a one-off script kept in ROOT (rename fields only, never reword). Set `updated_by` to `<owner> (copied by <keeper>)`.
3. Assemble: `python3 -I <skill>/scripts/render.py ROOT`. It refuses when a data file matches a forbidden pattern or contains a localhost URL; ask the owner to fix the data, never loosen the check to pass. Use `--no-snapshot` for trial renders that must not become the diff baseline.
4. Look before sending: screenshot the overview, one project and one issue view (headless Chrome `--screenshot`) and read them.
5. Deliver: attach `build/dashboard.html` to the human's thread again on every rebuild (re-opening an old attachment may show a stale copy). Put screenshots in the message body.
6. Rebuild when an owner reports an update, and once a day as a sweep.
7. Chase staleness: sections past `stale_hours` show orange, past twice that red. Ask the owner (through the human's coordinator channel when one exists) to rewrite them. For a project whose owner is paused, a short-lived sub-agent may fill the section from the tracker, marked `confidence: inferred` and `updated_by: <keeper> via sub-agent`.
8. Keep the dashboard's own decisions and the human's verdicts in the human's thread for this work.

## Owner (an agent that runs one project)

Follow `references/owner-guide.md`. In short: write only under `ROOT/data/<your project>/`, write to a temp file and `mv`, stamp `updated_at` and `updated_by`, keep thread ids (not URLs), draw every diagram arrow with a circled number, then tell the keeper what changed.

## Changing the page

- Keep `render.py` generic: no organisation, project or repository names in the skill. Put such values in `dashboard.json`, and private procedures in a separate git-ignored skill.
- When the human asks for a change to the page, apply it, then add it to `references/viewer-rules.md` so the next keeper keeps it.

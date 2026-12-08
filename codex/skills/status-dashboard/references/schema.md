# Data schema

All files are UTF-8 JSON. Unknown fields are ignored, so owners may keep extra fields. Every file carries:

| field | meaning |
|---|---|
| `updated_at` | when the content was last written, `YYYY-MM-DD HH:MM` local time; drives the freshness colour |
| `updated_by` | the writer's name |
| `checked_at` | optional: when the owner last checked the section and found nothing to change. The freshness colour uses the later of the two times, and the page shows "unchanged (checked MM-DD)". Never bump `updated_at` for a check |

Status words used by `phases[].status` and `rows[].status`: `done`, `in_progress`, `waiting`, `not_started` (other strings are shown as is).

## data/<project>/project.json

```json
{
  "id": "proj", "short": "menu label", "title": "plain title",
  "goal": "what becomes possible when the project ends, 2-3 sentences",
  "owner": "owner agent", "owner_state": "active | paused | ...",
  "home_thread": {"thread_id": "msg_...", "thread_name": "...", "project": "..."},
  "source": {"ref": "ticket id and title", "url": "https://..."},
  "current_position": {"as_of": "YYYY-MM-DD HH:MM", "summary": "1-2 sentences: where it stands and what comes next",
                       "points": ["bullets, see Prose below"], "confidence": "confirmed|inferred"},
  "human_turn": [{"what": "...", "key": "question or ledger key", "since": "YYYY-MM-DD", "thread_id": "where to answer"}],
  "next_action": [{"who": "...", "what": "..."}],
  "key_dates": [{"label": "...", "date": "..."}],
  "cross_cutting": [{"label": "short heading", "text": "a rule that spans issues"}],
  "docs": [{"label": "overview page", "path": "/abs/path.html or https://..."}],
  "rows": [{"id": "...", "title": "...", "status": "...", "group": "table heading", "url": "...", "note": "..."}],
  "issue_order": ["issue ids in display order"],
  "notes": ["..."], "gaps": ["what this version could not read"]
}
```

- `cross_cutting` items may also be plain strings. Keep sources out of it; they belong in `gaps` or the issue `sources`.
- `docs` links local reading material (overviews, daily progress pages) by absolute path or URL.
- `rows` lists items that have no detailed issue file (tracker rollups, small tasks), grouped by `group`.
- `human_turn` here is project-wide; per-issue turns live in the issue files. The overview counts both.

## data/<project>/issues/<issue>.json

```json
{
  "id": "proj.1", "short": "menu label", "title": "...", "goal": "2-3 sentences",
  "owner": "...", "owner_state": "...", "bd_status": "tracker status",
  "source": {"ref": "...", "url": "..."},
  "links": [{"text": "...", "url": "https://..."}],
  "docs": [{"label": "reading material for this issue", "path": "/abs/path.html"}],
  "period": {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"},
  "threads": [{"thread_id": "msg_...", "thread_name": "...", "project": "...", "note": "what it covers, what waits"}],
  "current_position": {"as_of": "...", "text": "...", "confidence": "confirmed|inferred"},
  "human_turn": [{"what": "...", "key": "...", "since": "...", "thread_id": "..."}],
  "next_action": [{"who": "...", "what": "..."}],
  "phases": [{"name": "...", "status": "done", "date": "YYYY-MM-DD or null", "what": "1-2 sentences",
              "detail": "longer content and history, opened on demand", "confidence": "...", "thread_id": "..."}],
  "arch": {
    "head":  [{"label": "before", "diagram": "<svg name>", "cls": "todo", "cap": "one line pointing at ①②"}],
    "steps": [{"label": "step 1", "diagram": "<svg name>", "cap": "..."}]
  },
  "decisions": [{"id": "d-x", "label": "button label", "by": "human | owner", "date": "...", "q": "the question",
                 "options": ["..."], "decision": "... (start with 未決 or 'undecided' if open)", "why": "how it was reached",
                 "diagram": "<svg name>", "diagram_cap": "...", "thread_id": "..."}],
  "related_prs": ["owner/repo#123"],
  "blockers": ["..."], "unverified": ["..."], "sources": ["..."]
}
```

- `current_position.diagram` (optional, issue view only): one overview figure of where the issue stands, in `diagrams/`, coloured with the legend classes below (old = existing, done = built and checked, wip = in progress, new = still to build). `current_position.diagram_cap` is its caption. Name stages the same way as `phases[].name` and `arch.steps[].label`, so the reader can match them.
- `arch.head` and `arch.steps` also accept arrays `[label, diagram, cls, cap]` / `[label, diagram, cap]`.
- `cls` of a head row: `todo` (before), `wait` (now), `prog` (target).
- `notion_source` is read as an alias of `source`; single `thread_id`/`thread_name` as one entry of `threads`.
- `human_turn[].thread_id` defaults to the issue's first thread.
- A decision whose `by` starts with `human` is shown as the human's decision.

## data/<project>/diagrams/<name>.svg

Names must be unique within the project (other projects may reuse them). Pre-rendered SVG (for example mermaid `mmdc -I <unique id>`). The renderer inlines it and rewrites its root id per copy, so the same diagram may appear twice. Diagram classes used by the legend: done (green), wip (orange dashed), new (purple dashed), target (blue), old (grey), risk (red), person.

## Writing several files at once

Create `data/<project>/.writing` before rewriting several files and delete it when all are in place. `render.py` exits with code 3 while any project has that file, so the page never mixes old and new halves; the keeper retries later.

## dashboard.json

See `assets/dashboard.example.json`. Keys: `title`, `subtitle`, `projects` (order), `github_owner`, `default_repo` (for bare `#1234`), `stale_hours`, `forbid_patterns` (regexes checked against every data file), `inbox_state` (file holding the review tool's current `port`; `PLANNOTATOR_PORT` overrides).

## Prose

The page shows the overview first and the detail on demand, so write every free-text field from the gist down.

- `current_position` takes `summary` (one or two sentences a reader can stop after: where it stands now and what comes next) and `points` (bullets). The overview and issue tables show the summary and fold the points. The older single `text` still renders, but a long one is cut into one sentence per bullet and listed in `build/prose-lint.json`.
- Any prose field (`goal`, `phases[].what` and `detail`, `decisions[].decision` and `why`, `cross_cutting[].text`, `rows[].note`, `arch` captions, `notes`) may be a string or a list of bullets.
- A bullet is a string or `{"text": "...", "sub": [bullets], "detail": "prose opened on demand"}`.
- After each render, `build/prose-lint.json` lists, per project, every prose string longer than 160 characters and every long `text` not yet split into summary and points.

# Writing your section (for project owners)

You own the content of your project's section because you hold its context. The keeper only assembles.

1. Write only under `ROOT/data/<your project>/`: `project.json`, `issues/<issue>.json`, `diagrams/<name>.svg`. Never edit another project or `build/`.
2. Write each file to a temp name in the same folder, then `mv` it into place, so a rebuild never reads half a file. When you rewrite several files in one pass, create `data/<your project>/.writing` first and delete it after the last `mv`.
   If you keep your own source of truth elsewhere, export it into this layout with a script after each update; never maintain two copies by hand.
3. Stamp `updated_at` (now) and `updated_by` (your name) on every file you change.
4. Update at each major step: a milestone done, a decision made, a new question for the human, a blocker. When the keeper says your section is stale and nothing has changed, write `checked_at` (now) instead and leave `updated_at` alone. Keep an existing `checked_at` when you rewrite a file for another reason.
5. Move the whole section together: when the current position changes, fix the diagrams, phases and next actions in the same write. Freshness is judged by the stamps, so a new position with old diagrams still looks current.
6. Keep `human_turn` exact: add what the human must do or decide with the thread where they answer; remove it once done.
7. Link threads by id (`thread_id`), never by localhost URL.
8. Draw diagrams with numbered arrows (①②③…) and point at the numbers from captions. In milestone steps, draw what the step adds as `new`; leave later parts out.
9. Write prose from the gist down, never as one long paragraph:
   - `current_position`: a `summary` of one or two sentences (where it stands now, what comes next), then `points`.
   - Group points by topic, not by date. Make each bullet a claim that stands alone; put its reasons or numbers in `sub` and its history in `detail`. Stop at three levels.
   - Keep any one string under 160 characters; split longer ones into bullets. Put dated history in `detail` or the phases, not in the position.
   - Fix what `build/prose-lint.json` lists under your project.
10. Tell an issue's position by its stages, not by its pull requests:
   - `summary`: which stages are done, which stage it is in now, and what it waits on. No PR numbers.
   - `points`: one point per stage or group of stages, saying what is done, in progress and waiting (who, on what). Fold finished stages into one short point. For stages not started, give only what starts them.
   - Put PRs in one last point: in its text only the PRs waiting for review; the apply order and dependencies go in its `detail`.
   - Use the same stage names in `phases[].name`, `arch.steps[].label` and the position, so the reader can find each stage the position mentions in the milestone diagrams. Caption each step with what it builds, what it checks, and where it is now.
   - When the issue has diagrams, add one overview figure as `current_position.diagram` (with `diagram_cap`), coloured `old` (existing), `done` (built and checked), `wip` (in progress) and `new` (still to build), with the stage names in its boxes. Keep it readable at page width: draw it top to bottom, keep labels short, and keep the SVG under about 1200px wide (a wider one shrinks until its text cannot be read).
11. Mark guesses `confidence: inferred` and say what is unverified in `unverified`.
12. Leave out account IDs, ARNs, IP ranges, secrets and webhook URLs. The renderer refuses such data and names your file.
13. You need not tell the keeper: it watches `ROOT/data/` and rebuilds after your files settle. Message the keeper only when you want it to look at something (a schema question, a refused file).

Schema: `schema.md`. Check your files with `python3 -I <skill>/scripts/render.py ROOT --no-snapshot --out /tmp/check.html`.

---
name: pr-status
description: >-
  Keep one Plannotator Inbox thread that lists where every PR of the Herdr Mayor's
  commanders stands (CI failing, changes requested, draft, waiting for an agent review,
  agent reviewing locally, agent review converged and not yet sent to human review,
  waiting for human review, approved and waiting for merge, merged and waiting for
  apply), marks stalled reviews and PRs that need a talk, and asks the human before any
  Slack review request or reminder is posted (a first request only after the agent
  review converged; stalled reviews go out as one combined reminder). Run by the herdr-mayor skill in a sub-agent on each Mayor wake; also use when
  asked for "PR の状況", "PR status across commanders", "which reviews are stalled",
  "/pr-status", or to record a PR's local state, Slack review-request URL or reminder in
  the Mayor's PR table. Requires the Mayor's state dir; never posts to Slack by itself.
---

# pr-status

Show the human, in one dedicated Inbox thread, where every PR of the Mayor's commanders
stands and which reviews have stopped moving, without putting PR detail into the Mayor's
summary thread or the Mayor's context. The deterministic part (collect, classify, diff,
draft) is `scripts/pr_status.py`; the agent sends what it produced and handles answers.

`P=~/.claude/skills/pr-status/scripts/pr_status.py`. State: `$MAYOR_HOME/pr-status/`
(`$MAYOR_HOME` default `~/.local/state/herdr-mayor`). Formats of the table, the config
and the holidays file: `references/formats.md`. Config template: `assets/config.example`.

## Inputs

- Commanders: `$MAYOR_HOME/roster.tsv`; their Inbox folders: `$MAYOR_HOME/inbox-projects.tsv`
  (a roster commander's rows by name or issue, older folders included).
- PRs: the pulls attached to each commander's threads (open threads, and resolved ones
  active within `resolved_lookback_days`), plus every row of the PR table
  `$MAYOR_HOME/pr-status/prs.tsv` whose commander is on the roster.
- Live state: `gh api graphql` per PR (draft, review decision, review requests, reviews,
  comments, last commit and its check rollup, ready-for-review / review-requested /
  force-push events). Bots (`Bot` type, `[bot]`, `ignore_logins`) are not reviewers and
  do not count as activity.
- What GitHub cannot show (agent reviewing locally, apply pending / applied, the Slack
  review-request URL, reminders sent) lives only in the PR table.

Read-only route to the Inbox from a shell (what the script does): `plannotator inbox
call read_thread '{"asked_by":"anyone","project_path":"<folder>","include_resolved":true,"limit":100}'`
lists a project's threads (limit at most 100; `total` says how many exist), and
`plannotator inbox pulls ls <thread_id>` prints `{"thread_id":…,"pulls":[{ref,url,state,…}]}`.
Neither marks anything read. Never run bare `plannotator inbox`: it opens the window and
connects other agents.

## States and marks

One state per PR, first match wins: merged (→ `merge 済み・apply 待ち` when the table says
`apply-pending` or the repo is in `apply_repos` and not `applied`; otherwise done), closed,
draft, CI failing (rollup `FAILURE`/`ERROR`), changes requested, approved, then the agent
review gate from the table's `local_state`:

- `agent-review` → `agent がローカルでレビュー中`.
- `agent-review-done` and no human review request yet → `agent review 収束済み・human
  レビューの打診待ち`. Only this state gets the first review-request question (once:
  not when `asked_at` is set).
- `agent-review-done` and a request is out (GitHub request, a non-author human review, or
  a recorded Slack request) → `human のレビュー待ち`.
- anything else (`none`, empty: the commander reported nothing) → `agent review 待ち`. The
  human decides per PR whether to run an agent review; nothing is asked.

Each listed PR links its Inbox thread (`<Inbox address>#thread=<id>`, the address from
`plannotator inbox --background`): the thread its pull is attached to, else the oldest thread
in the owner's projects whose messages mention `repo#n` or `repo/pull/n` (`search`).

The list has two parts, this `gh` account's own PRs (`## 自分の PR`) first and everyone else's
(`## ほかの人の PR`) second, each in the display order below.

Display order: CI 失敗, 変更の依頼あり, draft, agent review 待ち, agent がローカルでレビュー中,
agent review 収束済み・human レビューの打診待ち, human のレビュー待ち, 承認済み・merge 待ち,
merge 済み・apply 待ち. A draft with `local_state` `agent-review` / `agent-review-done`
stays draft and carries the mark `agent review 中` / `agent review 収束済み`.

- 停滞: waiting for human review, and no review, comment, push, ready/request event or
  reminder for `stall_business_days` (2) business days. Slack replies do not count.
  Business time skips weekends and the holidays file.
- 要相談: stalled after `max_reminders` (2) reminders. Left out of the reminder.

A stalled PR is due for the reminder when it is under `max_reminders` and was not asked
within the last stall period. Every due PR goes into ONE combined reminder per run (one
question, one Slack post), oldest request first. `since` is the day the review was
requested: the earlier of the Slack request's ts (`p<digits>` of `slack_url`) and the
PR's first non-bot GitHub `review_requested` event, else its creation. `#N` becomes `owner/repo#N` when the
PRs span repos. The mention at the top is `review_mention` from config (omitted if empty).

## Steps (one run)

1. `python3 $P run` (`--dry-run` prints the list and the question drafts without writing;
   `--json` for the full result). It writes `out/result.json`, `out/list.md`,
   `out/send-list.json` when anything changed since the last snapshot (or `post=always`,
   or the first run), `out/ask-<pr>.json` per first review request due, and
   `out/ask-remind.json` (the combined reminder) when any PR is due. `result.json`
   `ask_files` maps each ask file to the PRs it covers. Then it saves the snapshot.
2. If `out/send-list.json` exists, send it to the dedicated thread:
   `plannotator inbox call --session "$MAYOR_SESSION" send_message - < out/send-list.json`.
   `$MAYOR_SESSION` is the Mayor's session id (the one its Inbox watcher uses), so replies
   reach the Mayor and not this sub-agent. The payload already carries `project_path` (the
   Mayor's Inbox project, from config or the `mayor` row of `inbox-projects.tsv`), the
   thread name (`thread_name`) and an idempotency key. No file means nothing changed:
   send nothing.
3. Send each `out/ask-*.json` the same way, one question per message, then record it for
   every PR the file covers (`ask_files`):
   `python3 $P table upsert <pr> --asked <message_id from the send result>`.
4. For each `stale_asks` entry (a question still open for a PR that moved on), send a
   short note to the same thread, with `supersedes: ["<ask_ref>"]` only when `shared` is
   false (a combined reminder still covering other PRs is not withdrawn; the note says to
   drop that PR from it), then `table upsert <pr> --clear-asked`.
5. `result.json` `notices` lists, per PR, what changed since the last run that its owning
   commander should see (new reviews and comments, CI turned failing, merged or closed, a
   push by someone other than this account); see "Change notices". Leave them to the Mayor.
6. Return to the Mayor only: changed yes/no, counts per state, the PRs marked 停滞 /
   要相談, the PRs at agent review 収束済み, questions sent, notices, warnings. Keep titles and diffs out of the
   return.

Run `date` before writing any time by hand. If `--session` is refused, return the paths of
the payload files and let the Mayor send them with its own Inbox tool.

## Change notices (the Mayor)

A safety net under the commander's own watch of its PR, not a fast path: it runs at the pass's
cadence. The snapshot keeps, per PR, the ids of its reviews and comments, the CI rollup, the
PR state and the head commit; the first run (or a PR seen for the first time) only records them.
Counted: reviews with a body (approve, changes requested, comment), conversation and line
comments, CI turning `FAILURE`/`ERROR`, merged or closed, and a new head commit whose author
is not the `gh` user. Left out: bodies that start with the agent prefix `[model:effort]`
(after any HTML comments), and bots except `notify_bots` (default `chatgpt-codex-connector`).
The same lines also go under 前回からの変化 in the list.

For each entry of `notices`: the commander gets `text` through `mayor.sh relay
<commander> "<text>"` (one message per PR per run; busy or blocked: retry after it settles;
a resting commander is woken first).

## Answers to the questions (the Mayor does this, not the sub-agent)

The answer returns to the Mayor's session. Read the question message for the PR, the
draft and the target, then:

- 送る / 直して送る: post the draft, or the human's corrected text verbatim, and nothing
  else.
  - Reminder (combined): post the text as a NEW message in `review_channel` (not a
    thread reply), get its permalink. Then every PR listed in the posted text counts as
    reminded: `table upsert <pr> --reminded`, plus `--slack <permalink>` when it had no
    `slack_url`. A PR the human removed from the text gets `--answered` only.
  - First review request: post a new message in `review_channel`, get its permalink, then
    `table upsert <pr> --slack <permalink> --answered`. If `review_channel` is empty, ask
    the owning commander where its reviews are requested before posting.
  - Say in the dedicated thread that it was sent, with the Slack link.
- 送らない: `table upsert <pr> --answered` (for a combined reminder, each listed PR). It is
  asked again only after another stall period (a first request is not asked again).

## Rules

- Never post to Slack without the human's 送る / 直して送る answer to that exact question
  (MUST). A relay, a commander or an old answer is not that answer.
- Reminders go out only as the one combined new post in `review_channel`, never as
  per-PR replies in the original threads.
- At most `max_reminders` reminders per PR; then only the 要相談 mark.
- PR status goes only to the dedicated thread, never into the Mayor's summary thread.
- Read-only on GitHub. Do not add or remove thread pulls; commanders own them.
- Do not contact commanders from the sub-agent; the Mayor relays.

## Recording (the Mayor)

Commanders report PR events with `report.sh --kind pr` (herdr-mayor `commander-brief.md`).
For each `kind=pr` line from `mayor.sh new`, run `python3 $P ingest "<line>"`; it maps
`--state` to the table (`opened`→none, `agent-review`, `agent-review-done`,
`apply-pending`, `applied`, `closed`) and records `--slack`. Commanders report
`agent-review` when the agent review starts and `agent-review-done` when it converges;
the first human review request is drafted only after `agent-review-done`. When `ingest` prints
`notify-owner <owner> from=<sender> state=<s>` on stderr (a reviewer reported on another
commander's PR), relay that to the owner with the reviewer's Inbox thread: change notices skip
agent-prefixed comments, so the owner would not hear of the review otherwise. Direct edits:
`python3 $P table upsert <pr> [--commander N --issue I --local S --slack URL]`,
`python3 $P table show`.

## Backfill

PRs opened before this skill are invisible until attached or reported. The Mayor sends each
commander one `[mayor から]` notice: attach each PR it opened or owns to its own
Inbox thread (`thread_pulls` add), and report each with `report.sh --kind pr --pr <ref>
--state <local state>` plus `--slack <url>` when a review was requested on Slack. The
next run picks them up.

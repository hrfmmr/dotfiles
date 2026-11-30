# Setting up the keeper, and how agents talk

## Standing up the keeper

- One keeper per human, whatever the number of projects. Adding a project adds a data folder, not an agent.
- Start it the way the session starts any long-lived agent. Under a herdr Mayor that is the Mayor's intake, with a brief naming: the keeper's agent name, ROOT, the human's thread for this work, the projects and their owners, and this skill. The coordinator's brief for each owner names the keeper and ROOT, and says that writing under `data/<project>/` is all the keeper needs.
- The keeper is a resident beside the project chain, like a resident reviewer: many owners feed it, it sits above or below none of them.
- Whether the keeper stays resident is the human's call. When it runs on trial, log each day what it did outside the scripts (diff summaries, reminders, schema or page changes) and put the counts and a recommendation in the human's thread at the end of the trial.
- The keeper's own state lives in files (ROOT, the human's thread), so a summary or restart loses little. After a restart, re-read the human's thread, restart `watch.py` and re-arm the daily sweep: a session-scoped schedule (for example a session cron) dies with the session.
- When the keeper stops for good, tell the coordinator, so owners learn that nobody rebuilds the page.

## Who talks to whom

| from → to | what | channel |
|---|---|---|
| owner → keeper | nothing for a normal update: the keeper sees the files change | the data folder |
| owner → keeper | a schema question, a refused file it cannot fix | direct agent message |
| keeper → owner | schema questions and changes, a stale-section reminder, a refused-data report | direct agent message |
| keeper → owner | a new duty (start writing a section, retire an old page, a change to how they work) | through the coordinator, who relays it and records it |
| keeper → human | the page when "your turn" changes, the daily sweep, decisions only the human can make | the human's thread for this work |
| human → owner | the human's decisions | the human's own channel to the owner, or the coordinator's relay; never the keeper |

- The keeper never answers for the human and never passes a human decision on as its own instruction. When a human answer changes what owners must do, ask the coordinator to relay the human's words.
- When the human asks the keeper to hand a topic to the coordinator, send the human's words verbatim and mark the keeper's own notes as separate and unverified.
- Owners keep asking the human their own questions in their own threads. The page only links to those threads.
- A stale-section reminder goes out at most once a day per section, in the sweep. Do not remind an owner whose state is paused; fill its section from the tracker instead (SKILL.md step 7).
- Report through the coordinator any change of who the owner is, a new project, or a project that ends, so the project list in the config stays true.

## Sending a message (herdr)

- Send through the coordinator's relay helper (`herdr-mayor/scripts/mayor.sh relay <name> "<text>"`), not a raw `herdr agent prompt`. The helper refuses to type into an open question, a busy agent or a human's half-written draft (exit 3 blocked, 4 busy, 5 draft); then retry with `--until-sent` in the background instead of forcing it.
- Start each message with `[<your name> から]` (or your language's equivalent) so the receiver can tell agent mail from the human's words and from relays.
- Make each message self-contained: what changed, which files, where the detail is. Say "no reply needed" when none is.
- One message per event; do not batch. Do not repeat a message that landed.
- Never put secrets, account IDs or other concrete sensitive values in a message: panes are logged.

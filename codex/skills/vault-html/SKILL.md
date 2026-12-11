---
name: vault-html
description: >
  Write a substantial explanation or research result into the Obsidian vault as a standalone
  reading-style HTML page under html/, linked from a Markdown entry note, with a fixed layout
  (side menu, tables, diagrams as inline SVG, figures to step through, check questions). Use when
  an explanation or investigation would run to 150 Markdown lines or more, or needs 3 or more
  diagrams, when the user asks to write a deep dive, 解説, 調査結果, or しくみの深掘り as HTML in
  the vault or to turn a note into HTML, when a subject's material (research, the sources it relies
  on, open questions and decisions, milestones) should be held on one page with tabs of topics, or
  when editing or restyling a page this skill made.
  Not for diary or daily notes, clippings, short notes, plan notes, or pages with scoring, saved
  progress, free input, or live experiments.
---

# vault-html

A deep explanation reads badly as Markdown, but the vault's wikilink network lives in Markdown.
Keep both: a short **entry note** (Markdown) stays a node of the network, and the **deep dive**
goes into one HTML page under `html/`. The HTML file is the source of that deep dive; keep no
Markdown copy of it.

## When to write HTML

Write HTML when the user asks for it, or when the content is an explanation or a research result
**and** its estimated size, had it been written as Markdown, is 150 lines or more, or it needs 3 or
more diagrams. Estimate before writing.

Stay in Markdown for:

- diary and daily notes, clippings, short memos
- plan notes (`bd update --design-file` takes Markdown)
- term and concept notes: keep them short, and move only the deep part into HTML
- appends and follow-ups to a Markdown note that already exists

Turn an existing note into a page only when the user asks for that note, and ask each time what to
do with the original (see `references/entry-note.md`).

A page is for reading. Figures may switch between prepared states; scoring, saved progress, free
input, and live experiments are outside this skill, and so is tracking work (counting what is
decided and what remains).

## How big the page gets

A page grows in three levels, and `references/layouts.md` describes each:

1. **One body**: the sections, read top down, with the side menu. Up to about 600 lines had it been
   Markdown.
2. **Tabs of topics**: three or more topics that each read on their own, or more than about 600
   lines. One row of tabs, cut at the grain the subject has; one topic open at a time.
3. **Tabs of kinds**: two or more kinds of material on one subject (for example research, the
   sources it relies on, open questions and decisions, implementation milestones). A row of kinds,
   and under it the topics of the open kind.

At levels 2 and 3 every topic follows the same outline (a head section with a lead and three
cards, body sections that answer one question each with a numbered figure, and a last section of
what comes next), and a tab with several topics starts with a "0. 全体像" topic that tables every
topic's question, state, and next step. Choose the level in step 1, and raise it when a page
outgrows it.

## Names and places

- Page: directly under `<vault>/html/`, no subfolders.
- File name: `<bd issue id>--<title>.html`. When the note series already uses a short prefix,
  follow it. Without an issue, the title alone. Drop `\ / : # ^ [ ] |`.
- `<title>` names the topic. Drop words of a source note's name that describe its format (such as
  a dialogue or overview suffix). The entry note may keep its own name.
- Entry note: the existing note that owns the topic; create one only when none does.
- Link from Markdown as `[[<file name>.html]]`. The extension is what separates it from a note
  with the same title.

## One page per subject

Two documents on the same subject confuse the reader. Before creating a page, look in `html/` for
one on the subject and update it instead. When it outgrows its level, raise the level (tabs of
topics, then tabs of kinds) instead of starting a second page. Do not leave variants or trial
copies beside it. When a new page replaces an older one, carry over anything only the older one
has, confirm the older one is committed, then delete it and say how to restore it. When two pages
share material, give each a distinct role and link them instead of repeating.

## Workflow

Run the scripts from this skill's directory. `$V` is the vault root (the folder that holds
`.obsidian/`).

1. **Design.** Gather sources, then design the page from zero. Do not carry an existing note's
   outline or wording into the page: transcribing it only makes a longer note.
   - Estimate the size and choose the level (see "How big the page gets"). At levels 2 and 3, the
     reader's questions group into topics, and each topic follows the outline in
     `references/layouts.md`; the points below apply inside each topic.
   - List the questions a reader has about the topic, in the order they arise. Each becomes a
     section, titled with the question.
   - For each question, choose what shows the answer: the structure itself, a before and after, a
     figure to step through, a bar comparison. When the point is how something grows or scales,
     show enough sizes or levels for the effect to be visible.
   - Explain thoroughly; a page of conclusions and figures reads as thin. Organize it the way
     `$grasp` does: what the thing is and who takes part; one example followed to the end, with the
     success and the failure; each trouble with its options, what was chosen, and why; and a last
     check of whether the reader can derive it, with folded answers. Take only this shape from
     grasp: not its option IDs, ledgers, provenance labels, comment watch, or note form.
   - Where a reader may stop and ask, add a question and answer at the end of the section, collapsed
     until opened.
     Do not stage a teacher-and-student dialogue.
   - Give every section, and every point inside a long section, a figure that shows it; a section
     made only of a table or only of text reads poorly. When the reader asks for "a diagram"
     (図解で), a bar, a table, or a row of colored cells is not enough: draw a numbered flow per
     unit (per option, per project, per case) and point to its numbers from the text.
   - Find the hidden premises: what a figure relies on that the reader may not know (a record's
     states, how a check works). Explain each one with a small figure before the figure that relies
     on it. To find them, have an agent that has not seen your reasoning read the draft as someone
     who never read the sources. When one section has a hidden premise, check every section of the
     same kind.
   - When an option builds on an existing system, explain that system's structure with a figure
     before weighing the option; a reader cannot judge a change to a structure they have not seen.
   - Explain a specialist operation where it appears, in one sentence of where, what is put there,
     and what changes ("putting the child zone's NS records in the parent zone makes the child zone
     answer for the child domain"), and put the parts it touches in one figure. Mark a name that is
     not decided yet as an example (例).
   - No appendix that re-hosts a source note. What the explanation needs goes into its section;
     the rest stays out of the page. Keep source URLs in a short last section.
2. **Create.**
   `python3 scripts/build.py new --vault "$V" --name "<file name without .html>" --title "<title>" --entry "<entry note>" --bd "<issue id>"`
3. **Write the body** inside `<main class="vh-main">`, after its header, with the components in
   `references/components.md`; at levels 2 and 3, inside the panes and topics
   (`references/layouts.md`). Write the prose with `$reader-first`. Put no half-width space between
   Japanese and letters or digits, or around parentheses (`6つ`, `SBOM(部品表)`); keep the spaces
   between letters and digits (`2 ms`) and around link text. Never edit between
   `<!-- vh:… -->` markers; the build owns those blocks.
4. **Connect it to the note network.** Required. Link the important terms in the body to vault
   notes, as a wiki does.
   - A term is important when opening its note would help the reader understand that sentence. Do
     not link a word used in another sense, a general word, or the page's own topic.
   - For each term, search the vault for a note, including under other words and abbreviations.
     Link the note that holds the content: follow a note that only says `= [[X]]` to X, and treat
     an empty note as no note.
     Link the first mention **in each section**: readers jump into a section from the side menu.
     Where the note holds something the reader needs here, add a sentence that says what.
   - Where a sentence relies on a specific statement in a note (the basis, a conclusion, a
     number), link that place, not the top of the note: `<note>#<heading>` when a heading is
     enough, otherwise `<note>#^<block id>`. Such a link comes on top of the section's term link,
     and a source label that names a note becomes one when the place is clear. A link that only
     sends the reader to a term's note stays at the top.
   - You may add a block ID to the target note. Reuse one that is there. Otherwise re-read the
     note right before editing, append ` ^<id>` (letters, digits, dashes; say what the line is
     about) to the end of that paragraph or list item, and change nothing else. A line inside a
     table, quote, or callout cannot be targeted: use the heading above it, or put the ID on its
     own line after the whole block, with a blank line before and after.
   - Link in running text, lists, tables, Q&A and check answers, and figure captions. Not in
     headings (including `<summary>` lines), the side menu, source labels, code, or text inside SVG.
   - An important term without a note stays unlinked. List those terms when delivering, and create
     notes only for the ones the user picks, or ones the user asked for: a short Markdown note,
     then the links.
   - `python3 scripts/links.py "<page>"` lists, section by section, words that have a note and no
     link in that section. It knows only note titles and the words the page already links, so it is
     a start, not the whole check. Resolve each by linking it or by judging that it should not be.
5. **Polish the first draft.** Always run `$yomiyasu` on it before anyone reads it:
   `python3 scripts/prose.py "<page>"` gives the original text; edit the page sentence by sentence,
   extract again, and run yomiyasu's check on the two texts. yomiyasu reads only files inside its
   working folder: pass both texts on standard input (`--stdin`). Keep question headings as
   questions, even where yomiyasu prefers short labels. SVG labels are not extracted, so read them
   yourself. If yomiyasu is not installed, say so when delivering.
   Text added or changed after this step is polished again before delivery, and so is the entry
   note. Put yomiyasu's check record in the delivery message, not in the page.
6. **Build.** `python3 scripts/build.py apply "<page>"` fills the style, script, tabs, side menu,
   diagram SVGs, minimum diagram widths, bar widths, inlined images, and note link URLs. It is safe
   to repeat. Mermaid diagrams are drawn by the pinned mermaid-cli that
   `scripts/setup_mermaid.sh` installs; the build never downloads anything. The setup downloads
   third-party code, so run it only when the person asks. The browser that draws gets no network,
   so a diagram cannot load a remote image. Without the renderer, draw the figures as
   hand-written SVG. `--no-diagrams` only defers rendering: `check.py` keeps reporting the
   unrendered ones, so such a page is not ready to deliver.
7. **Check.** `python3 scripts/check.py "<page>"` must report no errors. Resolve each warning or
   say why it stays.
8. **Look.** `node scripts/browser_check.mjs "<page>" --out <scratch dir>` loads the page in
   headless Chrome at phone, tablet, and desktop widths. Its pictures show every state of the step
   figures and every answer opened, in parts, and one view (pane and topic) at a time on a page of
   tabs. Open them and read them: lines that point at the
   wrong thing, clipped labels, and broken tables do not show up as errors. Check every table for
   sentence columns squeezed to a few characters a line, not only the one someone pointed at.
9. **Verify the content.** Compare every number and claim with its source. Where a source note is
   wrong or leaves something out that the reader needs, check a primary source, write what is
   right, and report the difference. Say in the page what is an illustrative example, what is
   inference, and what was not verified.
10. **Entry note.** Write or update it, following `references/entry-note.md`.
11. **Deliver.** Attach the page in the Inbox so the person can annotate it. Say what ran and what
    did not. Ask which of the important terms without a note should get one. List every block ID
    added to a note, with the note and the line. How Obsidian renders the page on each device is
    the person's to confirm unless it was seen.
12. **Final polish, with the person.** When the review rounds are over, ask whether to run
    `$yomiyasu` once more as the last pass, and run it only if they agree.

## Fixing a page

Edit the body only, then run steps 6 to 8 again. New or moved text goes through step 4; a link
that carries the explanation also gets its line in the entry note. When the conclusion or the key
numbers change, change the entry note in the same pass: they live in both places.

When a premise changes (a decision, a newer source), fix the whole page, not only the place
pointed at. Search the page for the old wording, and check that every "now" and "current" still
means the current state. Rewrite what describes the current state, with the date it became true;
do not call the current state by an old date's name. Keep the history: move sections written on
the old premise into a closed fold at the end of their section, its summary saying which date they
belong to and why they are closed. When the premise change removes or reshapes whole questions,
re-cut the sections first instead of adding notes to the old ones. On a page of topics, re-cut the
topics themselves: show the person how the old topics map to the new ones (a figure with numbered
arrows and a table) and agree on it before moving text, keep the old ids, and correct the overview
topic. A closed fold of old sections sits in a last section of its topic whose heading ends with
「(閉じてある)」, so that the side menu says it too. Afterwards search again, and report what you
left and why.

To change the look, edit `assets/`, raise `VERSION` in `scripts/build.py`, and run `apply` on the
pages to bring up to date, naming each one. Name only your own pages and the ones the person asks
for; `check.py` warns about a page built with an older template. A rebuild rewrites only the
marked blocks and what step 6 lists.

## What the page cannot do

- Obsidian does not read HTML for search or backlinks. Whatever must be findable or connected
  belongs in the entry note.
- Renaming a note or a heading does not update links inside HTML. `check.py` reports the broken
  ones, missing headings and block IDs included.
- The page needs the HTML Reader plugin in Unrestricted mode for note links to open inside
  Obsidian, and Obsidian Sync's "Sync all file types" on every device. The body stays readable
  without JavaScript.

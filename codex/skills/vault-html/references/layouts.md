# How a page scales

A page grows in three levels. Pick the level before writing, from the estimate in step 1 of
`SKILL.md`, and raise it when the page outgrows it. The level changes how the reader moves around
the page; the rules for sections, figures, links and prose stay the same at every level.

This file is the source of these rules: other skills that build pages read it instead of copying
it, and keep only their own look and examples. Keep it free of any one project's names.

## Contents

- The three levels
- Level 1: one body
- Level 2: tabs of topics
- Level 3: tabs of kinds, each holding topics
- Inside a topic
- The overview topic
- Raising the level of a page
- What the levels do not do

## The three levels

| Level | Pick it when (rough guide) | Tabs over the page | Side menu |
|---|---|---|---|
| 1. One body | one subject, up to about 600 lines had it been Markdown | none | the sections |
| 2. Tabs of topics | three or more topics that each read on their own, or more than about 600 lines | one row: the topics | every topic's sections, grouped by topic |
| 3. Tabs of kinds | two or more kinds of material on one subject (research, the sources it relies on, open questions and decisions, implementation milestones) | two rows: the kinds, then the topics of the open kind | the open kind's sections, grouped by topic |

The numbers are a guide, not a rule: a short page whose topics a reader looks up one at a time
may already want level 2, and a long explanation that reads best top to bottom may stay at level 1.
Say in the delivery which level you chose and why.

Name the tabs after their content. A level 2 page has no fixed tab names: cut the topics at the
grain the subject has. The kinds of a level 3 page are examples, not a fixed set; keep only the
kinds the subject has material for.

## Level 1: one body

The page as `SKILL.md` describes it: an opening summary, then sections read top down. Write no
pane or topic.

## Level 2: tabs of topics

Wrap the sections of each topic in a `vh-topic` (`references/components.md`). One topic is open
at a time; the build makes the row of tabs and groups the side menu by topic.

- The first topic is "0. 全体像" (see "The overview topic"). The opening summary is its first
  section, and links to each topic.
- Order the topics in the order a reader meets them (the order of the work, of a request's path,
  of a project's steps), not in the order they were written. Keep the tabs, the side menu and the
  overview table in the same order.
- Every section sits in a topic. The page header stays above them.

## Level 3: tabs of kinds, each holding topics

Wrap each kind in a `vh-pane`. A pane holds either topics (as at level 2) or plain sections when
its material is one body.

- The first pane is "全体像": the opening summary, with one line per pane saying what the reader
  finds there, and a section that says in which order to read the panes.
- A pane with several topics starts with its own "0. 全体像" topic.
- Keep each kind to its role, and link across instead of repeating:

| Kind (example) | What it holds | What it leaves to others |
|---|---|---|
| 調査 (research) | what was measured, read, or found, with its conditions and date | what to do about it |
| 依拠する文書 (sources it relies on) | the facts of an outside document or system: what it can and cannot do, quoted and linked | your judgment of them |
| 論点・設計判断 (open questions and decisions) | each question, its options, the comparison, the choice or recommendation | the facts behind them (link to the source pane's row) |
| 実装の milestone (implementation milestones) | the stages, what each delivers, its state, and the question it depends on | why a design was chosen |

A decision that rests on a source fact links to that fact's section in the source pane, and the
fact links back to the decisions that use it. A link into another pane or topic opens it first.

## Inside a topic

Every topic at levels 2 and 3 follows the same outline, so a reader who knows one knows all. The
"0. 全体像" topic is the one exception: it holds the tables described in the next part, and no cards.

1. **Head section.** Its `h2` says the conclusion or the state in one sentence. A lead paragraph
   gives the background and the question. Then three cards (`vh-cards`): at most one carries
   `.key`, and its heading starts with the words that say why it is marked (「決まった: 」,
   「設計に響く点: 」); keep the same words and position for every topic. Close with where the
   facts come from (`vh-src`).
2. **Body sections.** Each `h2` is the answer to one question, in one sentence. Show it with a
   figure whose arrows carry circled numbers, then a list that points to those numbers, then a
   table. When the section compares options, give each option its figure and a two-column table of
   strengths and weaknesses right after it (`references/components.md`, "Comparing options").
   When an option builds on an existing system, a figure of that system comes first.
3. **Last section.** 「次にすること」 or 「決めること」: what is next, or what remains to decide,
   with who decides when that is known.

## The overview topic

The "0. 全体像" topic lets a reader see every topic of the tab at once:

- A table with one row per topic: the topic (a link to it), the question it asks now, its state
  as a chip (`vh-chip`), and what comes next. Put the date the table describes in the text above
  it, and correct the table each time a topic moves.
- A second table, or a short list, that says in which order to read the topics and which part of
  the work each one belongs to.
- Put the legend of the chips right above the first table that uses them.

## Raising the level of a page

When a page outgrows its level, re-cut it before adding more: list the topics (or kinds) it now
has, map every existing section to one, and show that map to the person before moving text. Keep
section ids, so that links from notes and other pages still land. Then add the overview topic and
correct the opening summary.

## What the levels do not do

- They do not track work. A page that counts what is decided and what remains, or reads states
  from a tracker, is outside this skill; the overview topic shows states, not counts.
- They do not make one page hold several subjects. A second subject gets its own page, linked.
- Tabs never split one body's sections only to shorten it: a topic is a question a reader looks up
  on its own.

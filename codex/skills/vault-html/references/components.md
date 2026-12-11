# Body components

Write these inside `<main class="vh-main">`. Escape `<`, `>`, `&` in text and code. Add no
`<style>`, `<script>` (other than a diagram definition), or external resource of your own.

The examples use a made-up cache topic and sample numbers. Replace both.

## Contents

- Sections and side menu
- Panes and topics (levels 2 and 3)
- Opening summary
- Cards and state chips
- Text blocks
- Tables
- Code
- Note links
- Diagrams (mermaid, hand-written SVG)
- Images
- Bar charts
- Comparing options
- Figures you can step through
- Follow-up Q&A, folds, check questions
- Sources of a claim
- Related notes

## Sections and side menu

The side menu stays in place because only `<main>` scrolls. Keep the header and every section
inside it, and do not add `position: sticky` or `fixed` elements.

Every section has a unique `id` and starts with `<h2>`. The side menu is built from them; add an
`id` to an `<h3>` to list it too. The sections flow as one page, so order them to be read top
down.

```html
<section id="miss">
  <h2>キャッシュに無いときは、何が起きるのか</h2>
  <p>…</p>
  <h3 id="miss-cost">そのときの費用</h3>
</section>
```

## Panes and topics (levels 2 and 3)

Which level a page takes, and the outline inside a topic: `references/layouts.md`. Write the
wrappers and their labels; the build makes the rows of tabs over the page and groups the side menu
by topic. Every pane and topic has a unique `id` and a `data-label` (the tab's text), and holds at
least one section.

A page of topics (level 2):

```html
<div class="vh-topic" id="t-overview" data-label="0. 全体像">
  <section id="summary">…</section>
  <section id="ov-table">…</section>
</div>
<div class="vh-topic" id="t-miss" data-label="1. キャッシュに無いとき">
  <section id="miss-top">…</section>
</div>
```

A page of kinds (level 3): each `vh-pane` holds topics, or plain sections when its material is one
body.

```html
<div class="vh-pane" id="p-overview" data-label="全体像">
  <section id="summary">…</section>
</div>
<div class="vh-pane" id="p-decide" data-label="論点・設計判断">
  <div class="vh-topic" id="q-overview" data-label="0. 全体像">…</div>
  <div class="vh-topic" id="q-size" data-label="1. どれだけ載せるか">…</div>
</div>
```

- A pane never sits inside another pane or a topic, and a topic never inside a topic.
- When a page uses panes, every section is in a pane; when a page or a pane uses topics, every
  section in it is in a topic. The page header stays outside them.
- A link to a section, a topic or a pane opens what holds it, wherever the link is.
- The build reads only where a pane or topic starts; `check.py` reads where it ends. Trust
  `check.py` when the side menu puts a section in the wrong group.
- Without JavaScript every pane and topic shows one after another, so each topic's head section
  must read on its own.

## Opening summary

The first section says the conclusion before the reasons, then gives the gist of every later
section so the reader sees the whole before reading on: one item per section, two or three plain
sentences with a subject and a verb, each starting with a link to its section. Too compressed reads
as hard as too long. An option or abbreviation appears with its plain name here too.

```html
<section id="summary">
  <h2>このページの要点</h2>
  <div class="vh-summary">
    <p>…(結論)</p>
    <ul>
      <li><a href="#miss">キャッシュに無いとき</a>: …。…。</li>
    </ul>
  </div>
</section>
```

## Cards and state chips

Three cards open a topic (`references/layouts.md`). At most one carries `.key`; its heading starts
with the words that say why it is marked, the same words on every topic.

```html
<div class="vh-cards">
  <div class="vh-card key"><span class="vh-chip done">決まった</span><h4>決まった: 共有のキャッシュに置く</h4><p>…</p></div>
  <div class="vh-card"><h4>置き場所で変わること</h4><p>…</p></div>
  <div class="vh-card"><h4>ほかのトピックへの影響</h4><p>…</p></div>
</div>
```

A chip shows a state in a table or a card: `done` decided, `wait` a proposal or waiting on
someone, no class for not yet, `ng` dropped or a hole. Put the legend right above the first table
that uses them, and say the date the states describe.

```html
<p>状態の印: <span class="vh-chip done">決まった</span> <span class="vh-chip wait">案</span> <span class="vh-chip">まだ</span> <span class="vh-chip ng">取り下げ</span></p>
```

## Text blocks

`<p>`, `<ul>`, `<ol>`, `<blockquote>`, `<b>`, `<code>`. For a boxed remark:

```html
<div class="vh-note"><p>前提や補足。</p></div>
<div class="vh-warn"><p>間違えやすい点、限界。</p></div>
```

## Tables

Wrap every table so it scrolls on a narrow screen instead of widening the page. Mark numeric
cells with `class="num"`. Give a column of sentences `class="txt"` (or `txt long` for long ones) on
its `th` and `td`, so it keeps a readable width and the table scrolls instead; give id and date
columns `class="nw"`, which keeps them narrow and on one line.

```html
<div class="vh-table"><table>
  <tr><th>状況</th><th class="num">応答時間 (例)</th></tr>
  <tr><td>キャッシュにある</td><td class="num">2 ms</td></tr>
</table></div>
```

## Code

```html
<pre><code>GET /items/1</code></pre>
```

## Note links

Write the note name; the build fills `href`. The name is the file name without `.md` (keep
`.html` for another page). `check.py` rejects a name that no file has. Which terms to link, and
where: step 4 of `SKILL.md`.

```html
<a class="wl" data-note="<ノート名>">本文に出す語</a>
<a class="wl" data-note="<ノート名>#<見出し>">その節を指す言い方</a>
<a class="wl" data-note="<ノート名>#^<ブロックID>">その行を指す言い方</a>
```

Write the heading as it reads in the note, with `:`, `|`, `^`, `#`, `\`, `%%`, `[[` and `]]`
replaced by a space. `check.py` compares headings the way Obsidian does and rejects a heading or
block ID that the note does not have.

## Diagrams

Draw the thing the text is about. When the point is a structure (a tree, a queue, memory, a table
layout), draw the structure with its contents, before and after the change, and mark what moved.
A flowchart of the steps does not show where something sits or how full it is.

Number every arrow and give it a verb (「① 送る」), and point to the numbers from the text
(「③〜⑤のあいだ」). The page may grow long for that. Keep a label readable: if shortening it loses
the meaning, write it out and explain the step under the figure. A branching flowchart starts at
the event at the top and draws every branch, the one where nothing goes wrong included. Name the
real parts, not "the service". When colors carry meaning, put the legend right above each figure
that uses them, with color samples, not once at the top of the page.

Use mermaid for flows, sequences and relations. Use a hand-written SVG when positions or fill
levels carry the meaning.

### Mermaid

The build renders the definition to inline SVG beside it and renders again only when the
definition changes. The caption says what to read from it.

```html
<figure class="vh-diagram">
  <script type="text/x-mermaid">
flowchart TD
  A["要求"] --> B["キャッシュを調べる"]
  </script>
  <figcaption>図: 要求は、まずキャッシュを通ります。</figcaption>
</figure>
```

A wide diagram does not shrink its text below 70% of full size; it scrolls sideways instead.
Keep at most three or four nodes side by side so that a phone rarely needs to scroll.

### Hand-written SVG

Put the SVG straight into the figure; the build leaves it alone apart from the minimum width.
Give it a unique id starting with `vh-dg-`, `width="100%"`, a `viewBox` about 480 wide,
`style="max-width: <viewBox width>px;"`, and `role="img"` with an `aria-label`. Use text of 12px
or more. A line or arrow must end at the thing it acts on. Say in the text that sample values and
sizes are illustrative. The same rules hold for SVG inside a step figure.

```html
<figure class="vh-diagram">
<svg id="vh-dg-slots" width="100%" viewBox="0 0 480 60" style="max-width: 480px;" role="img" aria-label="4 つの枠のうち 3 つが埋まっている">
  <rect x="20" y="10" width="60" height="30" fill="#e7effd" stroke="#2b66e0"/>
</svg>
<figcaption>図: 何を読み取るか。数と大きさは説明用の例です。</figcaption>
</figure>
```

### Two figures that recur

- **Narrowing down options.** Give each fork a case ID (K1, K1-a, …). Keep the excluded paths:
  each says "✕ <case ID>" and the practical reason it drops out (a spec, a rule, cost, work),
  never just "NG". Use fixed colors for excluded / chosen / still to handle / fork, with the
  legend above, and a table under the figure: case ID, result, reason, and a link to where the
  reason comes from.
- **How facts were established over time.** Do not only list events. In each time box, write one
  line per aspect being checked (purpose, record, contents, location, …), the same aspects in the
  same order in every box, short enough not to break inside a word. Explain it under the figure
  aspect by aspect.

## Images

Name a vault image in `data-file`; the build inlines it so that the page stays one file. The name
must match exactly one file in the vault.

```html
<figure><img data-file="<画像ファイル名>.png" alt="何が写っているか"></figure>
```

Before using a screenshot, cover what identifies a person or a place: names, addresses, account
IDs, and also dates, times and places. Blur QR codes. Where you may not capture a screen, explain
it in text alone instead of drawing a stand-in.

## Bar charts

Give each bar its number in `data-value`; the build sets the widths against the largest value of
the same figure. The label carries the exact number. Add a table when one item has several
measures or the conditions of the numbers need columns.

```html
<figure class="vh-bars">
  <figcaption>応答時間 (例)。短いほうが速い</figcaption>
  <div class="vh-bar" data-value="2"><span>キャッシュにある</span><b>2 ms</b><i></i></div>
  <div class="vh-bar" data-value="40"><span>キャッシュに無い</span><b>40 ms</b><i></i></div>
</figure>
```

## Comparing options

Compare by axis in a table, and also list each option's strengths and weaknesses as bullets in a
two-column table right after that option's figure: readers look option by option as well as axis
by axis. Mark your own reading 【推測】.

## Figures you can step through

Use one when switching between states is what makes the idea visible: a path lighting up, a
structure changing one operation at a time, which items a condition hits. Each state is plain HTML
or SVG written in advance, so pages carry no script of their own. Without JavaScript all states
show one after another, so each must read on its own: say in it what to look at. SVG ids differ
between states.

```html
<figure class="vh-states" data-steps>
  <div class="vh-state" data-label="要求が来る"><p>…</p></div>
  <div class="vh-state" data-label="キャッシュに無い"><p>…</p></div>
  <figcaption>図: 「次へ」で順に追います。</figcaption>
</figure>
```

With `data-steps` the reader moves with previous and next; without it, each `data-label` becomes a
button. No scoring, no saved progress, no free input.

## Follow-up Q&A, folds, check questions

All three are closed until opened. Never fold the reason a conclusion depends on.

A follow-up question sits at the end of the section where it arises:

```html
<details class="vh-qa">
  <summary>古い内容が返ることはありませんか。</summary>
  <p>あります。…</p>
</details>
```

A fold holds material a first reading can skip:

```html
<details class="vh-fold"><summary>設定の全文</summary><pre><code>…</code></pre></details>
```

A check question asks the reader to derive an answer. It keeps no score and saves nothing:

```html
<details class="vh-check">
  <summary>キャッシュを増やすと、必ず速くなりますか?</summary>
  <p>いいえ。…</p>
</details>
```

## Sources of a claim

Label each "why" with where it comes from:

| Label | Basis |
|---|---|
| `【実測: <条件か資料>】` | measured or run |
| `【公式: <資料>】` | a primary source that was read |
| `【ノート: <ノート名>】` | a vault note, not checked against a primary source; link the name when the place is clear |
| `【推測】` | inference |
| `【未確認】` | general knowledge that was not checked |

```html
<p>…そのため、2回目の応答が速くなります。<span class="vh-src">【推測】</span></p>
```

Wherever the page quotes, summarizes, or names an outside document or one of its sections, link
the original right there, every time, table cells included, even when an earlier section linked
it. Never cite an item of another page or note by its number alone ("as in D-12"): link it and
say in a few words what it is.

## Related notes

Each line says what is related, why, and how, as one sentence that stands on its own.

```html
<ul class="vh-related">
  <li>応答が速くなる理由は <a class="wl" data-note="<ノート名>">…</a> の仕組みが前提で、…</li>
</ul>
```

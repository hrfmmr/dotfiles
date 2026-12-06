# Entry note

The entry note is a Markdown note that a reader can use on its own, without opening the HTML page:
it says the question, the conclusion, the line of reasoning, and the key numbers. The page carries
the detailed explanation, the figures, and the check questions.

The note is also the only part of the explanation Obsidian can search and show in backlinks.

## Size

Keep it well under the HTML threshold: about 40 to 80 lines, at most one diagram.

## Shape

Follow the note's existing structure when it already exists, and add only what is missing.
A new note takes this shape; leave out a heading that would be empty:

```markdown
---
bd_issue_id: <issue id, when there is one>
---
#ai-agent-note

# <topic>

parent: [[<hub or parent note>]]
詳しい解説: [[<file name>.html]] (<what the page holds, in one phrase>)

## このノートが答える問い

## 結論

## なぜそうなるか

## ほかの用語とのつながり

- <one self-contained sentence per relation, with the link inside it>
```

A note under the HTML threshold that already explains the topic needs no rewrite: add the
`詳しい解説:` line and the relation lines.

## Wikilink lines

The backlinks pane shows these lines to a reader who is looking at the *other* note, out of
context. So each line is one sentence that says what is related, why, and how concretely, and
names this note's subject itself.

Good:

> キャッシュの有効期限を短くすると [[<更新の反映の話のノート>]] で扱う古い内容は減りますが、元のサーバーへの要求はその分増えます。

Bad:

> 関連: [[<ノート A>]]、[[<ノート B>]]

Write one relation per line. Leave out a link whose relation cannot be stated.

Links inside the HTML page do not show up in backlinks. So give a relation line here to each
linked note whose relation carries the explanation: a premise, a cause or a consequence, a
contrast, or what to read next. A term the page links only in passing stays a body link; that note
then does not list this one in its backlinks. When the page gains a link that carries the
explanation, add the line in the same pass.

## Keeping both in step

The conclusion and key numbers appear in the note and in the page. Change them together.

## When the topic already has a note

Ask the user which to do, with a recommendation. If asking is not possible, leave the note as it is
and report the proposal.

- **Make it the entry note** (overwrite). Recommended when the note is long enough to be a page
  itself (150 lines or more, or 3 or more diagrams): otherwise the explanation lives twice.
- **Add the link and relation lines only.** For a note under that threshold, which already works as
  a short explanation.
- **Leave it unchanged.** The page is then not reachable from the network; say so.

Before overwriting a note:

1. Confirm the current text is committed, and keep that commit hash for the user to restore from.
   For a note that is not committed yet, wait until it is. Without version control, do not
   overwrite.
2. Read the lines in other notes that link to it. Keep in the entry note the numbers, tables,
   terms and headings they rely on.
3. The page carries only what the explanation needs, so overwriting the note can leave content in
   git history alone. Say what would be left only there. Reproduction steps and scripts that the
   page does not carry can move, word for word, into a separate note linked from the entry note;
   ask the user which they want.
4. Keep its frontmatter, tags, parent line and file name, so incoming links stay valid.
5. Compare the links before and after: none may drop.

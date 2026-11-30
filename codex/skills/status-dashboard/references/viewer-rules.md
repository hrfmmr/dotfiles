# Page rules

Rules the supervising human gave while reviewing earlier per-project status pages. `render.py` already implements those marked (R). Keep all of them when changing the page; add new ones here as they come.

## Navigation

- (R) Switch projects and issues from a left side menu, not a sticky top tab bar: a top bar overlaps the review tool's own toolbar and is hard to click. On narrow screens the menu folds behind a toggle.
- (R) Drill down project → issue and back: the overview lists projects, a project view lists its issues, each issue has a breadcrumb back.

## Links

- (R) Every issue links to its owner's discussion thread(s). Also put the thread link next to "current position" and next to each waiting or in-progress milestone, so the human can answer where the work waits.
- (R) Put a link to the source ticket (backlog item) at the top of each issue.
- (R) Every PR reference written `repo#123` or `owner/repo#123` becomes a link, across the whole page.
- (R) Never store localhost URLs in data: the review tool's port changes. Store thread ids; the renderer builds links with the current port.
- If an issue shown on the page has no thread, ask its owner to open one; the human wants a place to recap and answer.

## Content of an issue

- (R) Open with three architecture diagrams: before / now / target, each with a one-line caption.
- (R) Show how the architecture changes per major milestone, switchable step by step; what a step adds is drawn as a purple dashed box.
- Draw every arrow with a circled number (①②③…) so reading the numbers in order tells what flows where. Boxes alone do not explain a mechanism. Tall diagrams are fine. Captions point at the numbers ("the alert path ③–⑦ works").
- (R) A dedicated section for decision points: one switchable pane per point with the question, options, decision, who decided and when, and how it was reached. Add a diagram where it helps explain the choice. Undecided points are marked.
- (R) Milestones show a short summary; detail and history open on demand.
- Separate verified facts from inference (`confidence: inferred`), and list what is unverified.

## Freshness and delivery

- (R) Show, per section, when it was last written and by whom; stale sections change colour.
- (R) Offer a view of only what changed since the previous day, for when the whole page gets hard to follow.
- Update when an owner reports progress, plus one daily sweep.
- Re-attach the HTML on every update.

## Look

- (R) Light theme only; no dark-mode switch.
- No account IDs, ARNs, IP ranges, secrets or webhook URLs; the renderer refuses data that matches the configured patterns.
- Plain language in the page's own words: short sentences, explicit subjects, no metaphors.

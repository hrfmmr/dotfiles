# PR body diagrams (before / after)

A PR that changes a structure or a flow shows the reader the change as pictures before the prose details: what exists today, what exists after the merge, and, for one step of a larger plan, where this PR sits. The reader should see at a glance which parts this PR adds, changes, or removes, and which parts it leaves alone.

## When a diagram is required

Required when the change alters a structure or a flow, for example:

- infrastructure resources and how they connect (networks, buckets, queues, accounts, permissions and trust between them)
- the path of data or requests (who calls whom, where data is written or read)
- state transitions or lifecycle
- module, service, or dependency structure
- rollout or migration order, when the PR is one step of several

Not required when nothing about the structure or flow changes: wording and documentation, a dependency or version bump without a behavior change, a single value tweak (a size, a timeout, a threshold), test-only changes, and a refactor that keeps the same structure. In that case write one line in the body where the diagram would go: `図なし: <reason>` (for example `図なし: 値の変更だけで、構成と流れは変わらない`), so the reader knows the omission is deliberate.

## Which diagrams

| Diagram | When | Shows |
|---|---|---|
| Before | always, when required | today's structure or flow; what this PR removes is marked |
| After | always, when required | the structure or flow after the merge; what this PR adds or changes is marked |
| Position in the plan | the PR is one step of a multi-PR or staged plan | the steps in order, done ones, this PR, and the later ones |

For a pure addition with no existing counterpart, Before may be the smallest surrounding context the addition attaches to; do not skip it.

## Color legend (fixed)

Use these classes, with the same names, in every diagram. The text color is fixed dark so labels stay readable in GitHub's dark theme.

```text
classDef old fill:#e5e7eb,stroke:#6b7280,color:#111
classDef new fill:#fde68a,stroke:#b45309,color:#111
classDef gone fill:#fecaca,stroke:#b91c1c,color:#111,stroke-dasharray:5 3
classDef ext fill:#dbeafe,stroke:#2563eb,color:#111
```

| Class | Color | Meaning | Label text it carries |
|---|---|---|---|
| `old` | gray | exists before and after; this PR does not touch it | `変更なし` where the reader could doubt it |
| `new` | yellow | this PR adds or changes it | `この PR で足す` / `この PR で変える` |
| `gone` | red, dashed border | this PR removes it (Before diagram only) | `この PR で消す` |
| `ext` | blue | outside this PR: managed elsewhere, another PR, or a later step | `別の PR` / `別の stack が管理` / `次の段階` |

Rules that go with the colors:

- **Do not rely on color alone.** Every `new`, `gone`, and `ext` node states its status in its label text as in the table, so a reader who cannot tell the colors apart, or who reads the raw markdown, still gets it.
- **Put a one-sentence legend in the prose right above each diagram**, naming only the colors that diagram uses (for example 「灰色は前からあるもの、黄色はこの PR で足すもの、青色はこの PR の外のものです。」).
- Use no other fill colors. If a node does not fit a class, it is `old`.

## How to draw

- Use mermaid `flowchart`; GitHub renders it in the PR body. Place each diagram next to the prose that explains it.
- Keep the same node ids, labels, and direction (`LR` or `TB`) in Before and After, so the difference is the only thing that moves.
- Label every arrow with what happens along it (`"書き込む"`, `"呼び出す"`). When the reader must follow an order to understand the mechanism (a data or request flow, a sequence of steps), number every arrow in that order; this is required for such diagrams, and not used where order means nothing (pure containment, the Position-in-the-plan chain) (`"① 受け付ける"`, `"② キューに積む"`) and refer to the numbers from the prose. A diagram may grow tall to keep the order readable; a row of boxes without arrows does not explain anything.
- Use subgraphs for boundaries the reader needs (accounts, networks, services). Leave out what neither changes nor helps understanding, and say in the prose what was left out.
- Use a dashed arrow (`-.->`) for a dependency that is not a flow (encryption key, configuration source).

Mermaid syntax traps:

- Quote every label (`A["..."]`, `-->|"..."|`). Keep parentheses and bare `#` out of labels; use `<br>` for line breaks.
- Node ids must be unique within a diagram and must not collide with mermaid keywords (`end`, `graph`, `class`, `style`); prefer short uppercase ids (`API`, `Q1`).
- Put the `classDef` lines in every diagram; GitHub renders each block independently.

## Check before publishing

Render each diagram locally (mermaid-cli, `mmdc -i <file>.mmd -o <file>.svg`) and look at the result: labels complete (no clipped last character), line breaks where intended, arrows pointing the right way, colors as in the legend. If it cannot be rendered locally, say so in the report to the user. Then confirm that the diagrams agree with the prose: every node the prose names as added, changed, or removed has the matching class and label.

## Example (generic)

A PR that moves report generation off the web request path onto a queue and a worker, as step 2 of a three-step plan.

Before (灰色は前からあるもの、赤はこの PR で消すものです):

```mermaid
flowchart LR
  U["利用者"] -->|"① レポートを頼む"| API["Web API"]
  API -->|"② その場で集計する<br>この PR で消す"| GEN["同期の集計処理<br>この PR で消す"]
  GEN -->|"③ 結果を書く"| DB["データベース"]
  classDef old fill:#e5e7eb,stroke:#6b7280,color:#111
  classDef gone fill:#fecaca,stroke:#b91c1c,color:#111,stroke-dasharray:5 3
  class U,API,DB old
  class GEN gone
```

After (灰色は前からあるもの、黄色はこの PR で足すもの、青色はこの PR の外のものです):

```mermaid
flowchart LR
  U["利用者"] -->|"① レポートを頼む"| API["Web API"]
  API -->|"② 依頼を積む"| Q["キュー<br>この PR で足す"]
  Q -->|"③ 取り出す"| W["集計の worker<br>この PR で足す"]
  W -->|"④ 結果を書く"| DB["データベース"]
  MON["監視<br>別の PR"] -.->|"積み残しを見る"| Q
  classDef old fill:#e5e7eb,stroke:#6b7280,color:#111
  classDef new fill:#fde68a,stroke:#b45309,color:#111
  classDef ext fill:#dbeafe,stroke:#2563eb,color:#111
  class U,API,DB old
  class Q,W new
  class MON ext
```

Position in the plan (灰色は済んだ段階、黄色はこの PR、青色はこの PR のあとの段階です。この PR は 2 番目です):

```mermaid
flowchart LR
  S1["段階 1 済み<br>集計を関数に切り出す"] --> P["この PR<br>キューと worker を足す"] --> S3["次の段階<br>worker の数を<br>自動で増減する"]
  classDef old fill:#e5e7eb,stroke:#6b7280,color:#111
  classDef new fill:#fde68a,stroke:#b45309,color:#111
  classDef ext fill:#dbeafe,stroke:#2563eb,color:#111
  class S1 old
  class P new
  class S3 ext
```

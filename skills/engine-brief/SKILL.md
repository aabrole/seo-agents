---
name: engine-brief
description: Stage 2 (steps 10 to 13) of the seo-engine pipeline. Turns research into pre-draft questions for the human, captures their subject-matter input, writes the angle and positioning brief for approval, and plans visuals from the visual gaps. The one stage that cannot be fully automated.
---

# Engine: brief (steps 10 to 13)

Writes into `<run>/brief/`. The agent gathers and proposes; the angle call
stays with the human.

## 10. Pre-draft questions -> `questions.md`
Up to five questions, each tied to a specific finding in `research/`:
- What has worked for you on this topic?
- Where do you disagree with the pages that rank (name the claim)?
- Which customer example, number or screenshot can we share?
- Who on the team knows this subject best?
- Is there first-party data we could publish here?

## 11. Subject-matter input (gate G2) -> `context.md`
Stop and ask. Save the answers verbatim with their source (chat, call notes,
a doc, a voice memo transcript, an expert). If the human says "use what you
have", record that; the draft then makes no first-hand claims beyond the
proof points file.

## 12. Angle + positioning brief (gate G3) -> `angle.md`

```
Angle (one sentence):
Different from the pages that rank because: (3 bullets, each tied to research/gaps.md or context.md)
Format + why (from research/intent.md):
Primary keyword / secondaries / question-shaped H2s (in the words people type into AI):
Persona (one, from the ICP file):
The first 60 words must give: (the concrete answer the AI Overview rewards)
Proof points allowed (exact lines from the proof points file):
Trust requirements: named byline (+ profile link), reviewer if regulated, "as of [date]" on every price and statistic, HTML comparison table, "best for" use-case table on lists, methodology above any ranking, disclosure if the publisher ranks itself, FAQ from People Also Ask
Internal links: parent hub, product/service page it must link to, 2+ existing pages that will link in
CTA:
```

Stop and show it. The human approves, edits, or says change it. Quote the
approval in `STATUS.md`. No drafting before this gate.

## 13. Visual strategy brief -> `visuals.md`
One row per visual: where (section), what (header image, diagram, flowchart,
table, screenshot, video), why (which visual gap, e.g. "missed by 5 of 5"),
and a short build brief. Rules:
- Every article gets a header image.
- Tables are HTML `<table>`, never an image.
- Product visuals are real screenshots or product-style compositions, never
  text cards that repeat the copy next to them.
- Any label in a diagram must also appear in the body text, so an agent that
  cannot see images still gets the content.

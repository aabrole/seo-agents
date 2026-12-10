---
name: engine-draft
description: Stage 3 (steps 14 and 15) of the seo-engine pipeline. Writes an outline with visual slots, then the article with image and flowchart placeholders, from the approved angle brief, the voice DNA file and the anti-slop rules. Refuses to start without an approved brief or a voice file.
---

# Engine: draft (steps 14 and 15)

Writes into `<run>/draft/`.

## Preconditions (refuse if any fails)
- Gate G3 is quoted as passed in `STATUS.md`.
- The `voice_dna` and `anti_slop` files named in `engine.config.md` exist.
  Read both in full before writing a word.

## 14. Outline with visual slots -> `outline.md`
H1, the question-shaped H2s from the brief, and a placeholder line wherever
`brief/visuals.md` puts a visual:

```
[[VISUAL: v2 | diagram | the parts of X, labels: A, B, C]]
```

## 15. Draft -> `draft.md` (+ `factcheck.md`)
- First 60 words give the concrete answer named in the brief. No scene-setting.
- Each section's first sentence answers its own heading.
- Paragraphs of 3 sentences max, written so a model can quote any one
  sentence on its own.
- Specific over superlative: a sourced number beats an adjective.
- Use only claims marked 2 sources or 1 source in `research/claims.md`, plus
  lines from the proof points file. The human's input in `brief/context.md` is
  the first-hand layer that makes the piece different.
- Keep every `[[VISUAL: ...]]` placeholder in place.
- Comparison data goes in HTML-ready tables; prices and stats carry "as of
  [month year]".
- Follow the voice DNA file and the anti-slop rules; run the anti-slop lint
  command if the config names one and save its output to `lint.txt`.

Write `factcheck.md`: claim, source URL, verbatim quote, date read, for every
fact in the draft. Do not QA your own draft; `engine-qa` does that.

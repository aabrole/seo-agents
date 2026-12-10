---
name: engine-qa
description: Stage 5 (steps 17 to 19) of the seo-engine pipeline. Runs visual QA and article QA as separate passes by agents that did not draft, adds a cold fact verifier, fixes what it can, and merges both reports into one review doc for the human to approve or send back.
---

# Engine: QA (steps 17 to 19)

Writes into `<run>/qa/`. Visuals and copy break in different places, so they
are checked by separate agents, neither of which wrote the draft.

## 17. Visual QA -> `visual-qa.md`
Open every file in `visuals/manifest.csv` and check: matches its row in
`brief/visuals.md`; no cut-off or overlapping labels; legible at 50% width;
facts in the image match the body; alt text literal; file size under 200 KB.
Pass or fail per visual, with the fix.

## 18. Article QA -> `article-qa.md`
1. Anti-slop lint and the voice DNA rules: clean, or every warning explained.
2. Brief compliance against `brief/angle.md`: angle delivered, first 60 words
   give the concrete answer, every promised gap covered, one persona, CTA right.
3. Sources: every number and named fact in the draft appears in
   `research/claims.md` as 2 sources or 1 source.
4. Cold verifier: a separate subagent gets only the draft and re-finds a
   source for every statistic and vendor fact without seeing claims.md or
   factcheck.md. Anything it cannot confirm is cut or marked [VERIFY].
5. Page standards: byline, "as of" dates, HTML tables, question-shaped H2s,
   3-sentence paragraphs, FAQ, methodology above any ranking, disclosure if
   the publisher ranks itself, no key text only in images.
6. Recommendation test: the page gives a clear offer, proof, and a direct
   answer to the buyer's decision question. A page that only explains gets
   cited while a competitor gets recommended.
7. Cannibalization: no other page on the site targets the same primary keyword.

## 19. Review doc (gate G4) -> `REVIEW.md`

```
# Review: <title>   (<date>)
Verdict: READY / NOT READY
Primary keyword, format, angle (one line each)
Fixed during QA: (each "fixed and checked again")
Still open, needs a human: (flags, [VERIFY], design requests)
Visual QA: n pass / n fail
Article QA: lint clean y/n, checks n/n, claims n verified / n cut
Files: draft/draft.md, visuals/
```

Fix what QA can fix, re-run the failed check, then stop and show `REVIEW.md`.
The human approves or sends back; quote the answer in `STATUS.md`. Send back
returns to the stage that owns the problem, then QA runs again.

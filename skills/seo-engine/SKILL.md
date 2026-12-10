---
name: seo-engine
description: Use when the user gives a seed keyword, topic or goal and wants it taken all the way to a published article ("one keyword in, article out", "run the SEO engine on X", "write and publish an article for X"), or wants an existing page refreshed through the same pipeline. Orchestrates a 21-step, 6-stage agent pipeline (research, brief, draft, visuals, QA, publish) with 4 human gates, calling the engine-* stage skills in order.
---

# SEO Engine

One seed keyword in, one published article out. 21 steps in 6 stages. Agents
do the research, drafting, visuals and QA; the human steps in at 4 gates. Swap
the seed keyword and the same engine runs for the next article.

Framework credit: Shann Holmberg (@shannholmberg), "How to build your own SEO
engine with agents" (Nov 2026). This implementation adds gates, run folders,
a cold fact-check pass and a refresh mode.

| Stage | Steps | Skill | Human gate |
|---|---|---|---|
| 1 research | 1 to 9 | `engine-research` | **G1** seed keyword (step 1) |
| 2 brief | 10 to 13 | `engine-brief` | **G2** subject-matter input (11), **G3** approve angle (12) |
| 3 draft | 14 to 15 | `engine-draft` | none |
| 4 visuals | 16 | `engine-visuals` | none |
| 5 QA | 17 to 19 | `engine-qa` | **G4** approve review doc (19) |
| 6 publish | 20 to 21 | `engine-publish` | runs only after G4 |

## How it fits with the other skills in this repo

- **`seo-engine` vs `content-engine`.** Use `seo-engine` when the work starts
  from a seed keyword and needs the full research stack (SERP snapshot,
  competitor extraction, content and visual gaps) plus generated visuals. Use
  `content-engine` when the work item is an action from the `visibility-plan`
  ledger. A `visibility-plan` action can also be run through `seo-engine` by
  using its target query as the seed; report it done in the ledger afterwards.
- **`client-truth`.** If a `client-truth.md` (or a content-brain `brain/`
  folder) exists, it is the source for voice, proof points, ICP and approvals;
  `engine.config.md` then only needs the data, visuals and CMS lines.
- **`copy-watermark-hygiene`** runs on the final draft before stage 5.
- **`publish-and-track`** takes over after step 21 for indexing checks, the
  tracking sheet and the weekly routine.
- **`striking-distance`** and **`fanout-coverage`** feed refresh mode and
  question-shaped H2s.

## Set up once per site: `engine.config.md`

Before the first run, create `engine.config.md` in the working directory (the
scaffold script writes a template). The engine reads it at every stage:

```
site: https://www.example.com
seo_data: dataforseo | ahrefs | semrush | none        # keyword volume, difficulty, SERP
search_console: sc-domain:example.com                  # or a URL-prefix property; optional
voice_dna: brand/voice-dna.md                          # voice rules + 2 to 3 example paragraphs
anti_slop: brand/anti-slop.md                          # banned phrases, punctuation rules, lint command if any
proof_points: brand/proof-points.md                    # the only first-party numbers/claims allowed
icp: brand/icp.md                                      # personas and what each needs from a page
competitors: brand/competitors.md                      # optional
visuals: image-api | design-brief | svg                # how stage 4 renders
cms: wordpress | webflow | contentful | git | manual   # how stage 6 publishes
runs_dir: ./articles
pace: 1 to 2 articles per day                          # guide, not a cap
```

Without a voice DNA file or an anti-slop file the draft comes out generic, so
the engine refuses to start stage 3 if either is missing. It will offer to
draft both from 3 to 5 of the site's best existing pages.

## Start a run

```
python3 scripts/seo_engine_new_article.py "<seed keyword>" [--type guide|list|comparison|alternatives|review|glossary|landing] [--refresh <live URL>] [--runs-dir ./articles]
```

Creates `<runs_dir>/<YYYY-MM-DD>-<slug>/` with `research/`, `brief/`,
`draft/`, `visuals/`, `qa/`, `publish/` and `STATUS.md`. `STATUS.md` is the
run's single source of truth: one row per step, and a gate is passed only
when the human's own words are quoted next to it.

## Rules for the whole run

- **Never skip a gate.** At G2, G3 and G4 stop, show the file and end the turn.
  No drafting before G3. No publishing before G4.
- **Refresh beats new.** If research finds an existing page on the site that
  already ranks top 20 for the primary keyword, stop after stage 1 and
  recommend `--refresh` on that URL instead of creating a cannibal.
- **One page, one keyword family, one persona.**
- **Use cheaper models for fan-out.** Per-page extraction, visual work and the
  cold verifier run as subagents on a smaller model; the orchestrator keeps
  the judgement calls.
- **Separation of duties.** The agent that drafts never runs QA on its own
  draft. The fact verifier never sees the drafter's sources.
- **Nothing unsourced ships.** A claim without a source in
  `research/claims.md` is cut, not softened.
- **Don't scale thin pages.** Do not run the engine in bulk on templated
  variations of one keyword. Each run must have a real gap and an angle.

## Refresh mode (striking-distance loop)

`--refresh <URL>` runs the same 6 stages on a live page that sits in positions
11 to 20 (or lost an AI Overview citation):

- Stage 1 adds the page's own Search Console queries (last 28 days vs the 28
  before) and the AI Overview citations for its top 3 queries.
- Stage 2 skips G2 if the angle stays the same; G3 still applies to any change
  of angle, H1 or title.
- Stage 3 edits in place: intro, sections the gaps point at, FAQs, "as of"
  dates. Everything else stays byte for byte. Save the live version first as
  the rollback.
- Stage 6 updates the existing URL and bumps the visible updated date only for
  material changes.

Find candidates with the `striking-distance` skill, or from `WATCHLIST.csv`
(every published run is appended there with its target query).

Good new-article seeds: questions where AI assistants recommend no brand at
all (no incumbent), and buyer questions that repeat across sales calls or
support tickets with no page answering them yet.

## Done means

The page is live, `publish/publish-log.md` records the URL, internal links
added in both directions, schema, and index-submission result, and the URL is
in `<runs_dir>/WATCHLIST.csv` so the refresh loop picks it up later.

Related standing checklist: `docs/aeo-seo-checklist-2027.md`.

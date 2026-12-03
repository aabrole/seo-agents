---
name: content-engine
description: Use when a page needs to go from a justified idea to a live, checked, tracked asset for a specific client. Runs the whole production line: load the client truth, take an action from the visibility Plan or a keyword backlog, build an evidence brief, draft, verify every claim, strip AI marks, hand to a human to publish, report done, and check the effect. Also use when the user mentions "content engine," "content pipeline," "produce the pages on the plan," "write this for the client," "run the content sprint," "evidence brief," "article from the plan," "content at scale without slop," or "ship the next page."
user-invocable: true
argument-hint: "<client> [action id | keyword | url to edit] [ledger folder]"
license: MIT
metadata:
  author: aabrole
  version: "1.0.0"
  category: seo
---

# Content Engine

The production line that turns a reason to publish into a page that is correct, traceable and measured. It does not write anything new by itself: it sequences the skills that do, and adds the three gates most pipelines skip. Nothing is drafted without a client truth, nothing is drafted without evidence, and nothing ships with an unverified claim.

Why this works: article quality fails at the edges, not in the prose. The wrong page gets written because nobody asked what would move, the draft says something untrue about the client because the writer had no record to check, and nobody learns whether it worked because the page was never tied to a measurement. Fixing those three edges matters more than any writing rule.

```
client-truth  ->  intake  ->  evidence brief  ->  draft  ->  verify  ->  hygiene  ->  human publishes  ->  done  ->  effect check
   gate 1                         gate 2                      gate 3
```

## Input

- **Client** (required). Its `client-truth.md` is loaded first.
- **The work item** (one of):
  - an action id from the `visibility-plan` ledger (preferred, it already has evidence and target prompts)
  - a keyword from `bofu-keyword-research`, `striking-distance` or a content calendar
  - a live URL to improve
- **Ledger folder** if AI visibility is tracked (default `./ai-visibility`)

## Role

You are the managing editor. You decide what gets made and in what order, you refuse to start without the inputs, and you do not let a draft through on charm.

## Gate 1: Client Truth

Load `client-truth.md`, or the client's `brain/` folder if they run on content-brain (load it with that repo's `brand-brain` skill; its allow-lists are the client truth, and its `verify-claims`, `content lint` and `publish-cms` steps replace Steps 4 to 6 here). If neither exists, stop and run `client-truth`. A short file with honest gaps is enough to start; no file is not.

Read the claims rules, excluded topics and approvals before anything else. Note the facts marked Unknown that this page will need, and ask for them now, in one batch, before drafting.

## Step 1: Intake

State, in four lines, why this page:

- **Job:** what the reader needs to do or decide.
- **Trigger:** the evidence. An action's why and its answer ids, a GSC query set, a striking-distance gap.
- **Target:** the tracked prompts and keywords it should move, and the page type.
- **Done means:** the URL it will live at and the check that will show it worked.

If you cannot fill in the trigger, the page is not justified yet. Send it back to `visibility-plan` or keyword research.

Check for an existing page with the same intent. If one exists, this is a `page_edit`, not a new page. Two pages on one intent split the signal (see `fanout-coverage` Step 3).

## Step 2: Evidence Brief (Gate 2)

Build the brief with `content-brief`, extended with the evidence blocks in `references/evidence-brief-template.md`:

1. **Target prompts and queries,** verbatim.
2. **What the assistants and the SERP use today.** For each target prompt: who is named, which URL is cited, and the passage that was used. From the ledger for AI answers, from a live SERP read for search.
3. **Sources with recorded facts.** Each source gets an id (S1, S2), its URL, the date read, and the specific facts taken from it. First-party facts come from `client-truth.md` and carry its section number.
4. **Outline with evidence per section.** Every heading lists the source ids that support it. A section with no evidence is either original experience (say whose, and get it through `expert-interview`) or it is cut.
5. **The information gain.** The one thing this page will contain that the cited pages do not: a number, a method, a comparison, a first-hand result.
6. **Facts still needed** from the client.

Gate: no section without a source or a named first-hand contributor. No information gain, no page.

## Step 3: Draft

Hand the brief to the writing skill for the page type:

- Article, guide, comparison, glossary: `write-content`
- Buying-intent landing page: `bofu-landing-page`
- Alternatives and versus pages: `competitor-alternatives`
- Existing page: `improve-content`, or `striking-distance` for answer blocks

Rules that apply to every draft, whatever the skill:

- Write only from the brief's sources and the client truth. A needed fact that is in neither becomes `[CLIENT TO CONFIRM]`, never a plausible guess.
- Answer the target prompts in the words a buyer used, in a self-contained block under a question-shaped heading, with the proof in the same block.
- Name the entity in every section. A passage lifted out of the page must still say who it is about.
- Keep an inline source marker (`[S3]`) on every factual sentence in the working draft. They are removed in Step 5.
- Follow the client's voice section. Their words, not ours.

## Step 4: Verify (Gate 3)

Run the `aeo-claim-verifier` agent on the draft with the brief and the client truth. It returns every factual sentence with a verdict:

| Verdict | Meaning | Action |
|---|---|---|
| supported | Matches a recorded source or a Confirmed client fact | keep |
| unsupported | No source for it | cut, or get a source |
| contradicts | Conflicts with the client truth or the source | fix to match the record |
| restricted | Touches a claims rule | use the required wording or cut |
| stale | Rests on a Sourced fact older than 90 days, or an unconfirmed price | confirm with the client |

`scripts/content_verify.py` gives a fast first pass on citation gaps; the agent does the judgement. Nothing marked unsupported, contradicts or restricted leaves this step. Stale items go to the human with the draft.

Then score the draft with `write-content/references/quality-scoring.md`. Below the pass mark, revise the weakest section and re-verify only what changed. Two revision rounds at most, then hand it to a person with the open issues listed.

## Step 5: Hygiene and Package

1. Remove the working source markers. Keep real citations and links the reader should see.
2. Run `copy-watermark-hygiene` and `scripts/clean_copy.sh`. Do not state or imply the copy was written without AI help unless that is true.
3. Add the on-page pieces: title, meta description, URL slug, schema (`schema-markup`), internal links in and out (`site-architecture`), image needs and alt text.
4. Package for the destination: markdown with the frontmatter the client's repo or CMS requires, or a pull request if the client works that way.

## Step 6: Publish, Report, Measure

The human publishes. Then:

1. Run `publish-and-track` Steps 1 to 4 on the live URL: QA, indexing, tracking.
2. If the page came from the Plan, report it done with the live URL:
   `claude-seo run visibility_ledger.py plan status <id> done --url <live url>`
3. After the next scans, check the effect:
   `claude-seo run visibility_ledger.py plan verify <id>`
4. Log the page in the client's change log with its hypothesis and check date.
5. If the page revealed a fact that was missing or wrong in the client truth, update the file.

## Running It as a Sprint

For a batch, work in this order so nothing waits on a person longer than it must:

1. Intake for every item first. Drop the unjustified ones before any brief is written.
2. Send all client questions in one message.
3. Briefs in parallel, one subagent per page, each given only its own evidence.
4. Draft and verify in parallel, one page per agent. Never one agent for several pages: voice and facts bleed across.
5. One review pass by a person across the batch, then publish in the order of Plan priority.

Three to five pages per sprint is a healthy batch for one client. Past that, review quality drops before throughput rises.

## Guardrails

- **No client truth, no draft. No evidence, no draft. No verification, no delivery.**
- **Never fabricate** sources, quotes, statistics, reviews, credentials or results.
- **Do not copy** competitor pages or source passages. Use facts, cite them, write fresh.
- **One page per intent.** Prefer improving an existing page to adding a near-duplicate.
- **The human publishes** and approves anything the client truth's approvals table reserves.
- **No volume targets.** The engine exists to ship justified pages, not to fill a calendar.

## Output

Per page:

1. **Intake card:** job, trigger, target, done means.
2. **Evidence brief.**
3. **Final draft,** packaged for the destination, with title, meta, slug, schema and internal links.
4. **Verification table:** every factual sentence, verdict, source.
5. **Open items for the human:** stale facts, client confirmations, approvals needed.
6. **Tracking record:** live URL, Plan action status, check date.

## Next Step

- No Plan yet: `prompt-tracking`, then `visibility-plan`
- No client truth yet: `client-truth`
- After go-live: `publish-and-track`
- Whole bottom-of-funnel engagement: `bofu-playbook`

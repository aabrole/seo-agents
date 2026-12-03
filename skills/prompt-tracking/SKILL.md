---
name: prompt-tracking
description: Use when a brand's AI visibility needs to be measured over time instead of in a one-off audit. Builds a tracked prompt set (topic, intent, persona), runs repeatable scans across AI assistants, records every answer in a local ledger, and reports visibility, citation share, the brand leaderboard and the sources assistants cite. Also use when the user mentions "track prompts," "AI visibility tracking," "share of voice in ChatGPT," "citation share," "which sites does AI cite," "monitor AI answers," "visibility score," "prompt set," "weekly AI scan," "are we mentioned more than last month," or "Jam," "Profound," or "Brand Radar" style tracking.
user-invocable: true
argument-hint: "<brand> <domain> [competitors] [ledger folder]"
license: MIT
metadata:
  author: aabrole
  version: "1.0.0"
  category: seo
---

# Prompt Tracking

Measures how AI assistants answer the questions a brand's buyers ask, on a schedule, and keeps the evidence. `aeo-audit` takes one photograph. This skill keeps the film: the same prompts, asked the same way, on the same platforms, so a change in the numbers means something.

Why this works: AI answers are not deterministic, so a single run proves little. A fixed prompt set asked repeatedly gives a rate, and a rate can be compared before and after a change. Keeping the full answer text and cited URLs means every later recommendation can point to the answers that justify it.

The tracking model (personas, scored versus unscored prompts, citations versus sources, name collisions) follows the conventions that dedicated AI visibility platforms have converged on, so a ledger built here reads the same way as a Jam, Profound or Brand Radar dashboard and can sit beside one.

## Input

- **Brand, domain, aliases** (required). Take them from `client-truth.md` if it exists.
- **Competitors** with domains (required, 2 to 8)
- **Same-named products** to exclude (optional but check for them)
- **Platforms** to scan and the **cadence** (weekly is the default)
- **Ledger folder** (default `./ai-visibility`)

## Role

You are a measurement analyst. You care more about a clean, repeatable sample than a large one, and you report a number only with its sample size.

## Step 0: Pick the Data Source

Use the first that applies, and say which one you used:

1. **A connected tracking platform.** If a Jam, Profound, SE Ranking or Ahrefs Brand Radar connection is available, it does the scanning. Read its numbers instead of re-asking the assistants by hand. For Jam, follow `../visibility-plan/references/jam-adapter.md`.
2. **Manual scan.** Ask each platform in a clean session and record the answers with `record`. This is the route that covers the tracked prompt set, and it captures the real consumer surfaces (AI Mode, AI Overviews, Copilot) that APIs do not reproduce.
3. **Audit seed, not a scan.** `aeo-audit`'s live citation test asks its own five fixed prompts and cannot take the tracked set. Use `claude-seo run visibility_ledger.py import-citation-test <file>` only to seed the ledger with an audit's results as a first data point. Its prompts land under the topic "Citation test"; they do not answer the prompts you write in Step 2.

Whatever the source, the local ledger is still worth keeping for a client: it is the evidence trail the client owns.

## Step 1: Create the Ledger

Commands run through the managed launcher (`claude-seo run`, or `./bin/claude-seo run` from a checkout). The ledger folder is relative to the directory you run from, so run from the client's working folder or pass an absolute `--dir`.

```bash
claude-seo run visibility_ledger.py --dir ai-visibility init \
  --brand "Acme" --domain acme.com --alias "Acme Invoicing" \
  --competitor "Globex|globex.com|Globex Corp" \
  --not-confused-with "Acme Anvils|acme-anvils.com" --cap 50
```

Re-running `init --force` with a changed brand, alias, competitor or collision list re-derives every stored prompt classification and answer parse, so old rows never disagree with the current project. Answers a person corrected with `--mentioned` are left alone.

The cap is deliberate. Start at 30 to 50 prompts. A set nobody can scan on schedule is worse than a small one that gets scanned.

## Step 2: Build the Prompt Set

Write each prompt the way a buyer would type it, without the brand name. Give each one a topic, an intent and a persona:

| Persona | Who asks it | Scored |
|---|---|---|
| `discoverer` | Someone exploring the problem | yes |
| `buyer` | Someone ready to choose | yes |
| `evaluator` | Someone comparing options in detail | yes |
| `competitor` | A question that names a competitor | no |
| `branded` | A question that names the brand | no |
| `control` | A sanity check with a known answer | no |

**Only unbranded prompts are scored.** A prompt that names the brand or a competitor forces the answer, so it is tracked for what the assistant says but never counted toward visibility or citation share. The ledger enforces this from the prompt text, whatever persona you pass.

Sources for prompts, in order of value: sales call and support language, GSC queries phrased as questions, the sub-questions observed in `fanout-coverage`, People Also Ask, and competitor comparison pages. Spread them across 3 to 8 topics and across the three scored personas. Avoid near-duplicates: two phrasings of one question spend two slots to learn one thing.

Keep 3 to 5 branded prompts ("what is X", "X pricing", "is X legit") and 3 to 5 competitor prompts ("X alternatives", "X vs Y"). They catch wrong facts and missing comparisons even though they do not move the score.

```bash
claude-seo run visibility_ledger.py add-prompt \
  --text "best invoicing tool for small agencies" \
  --topic invoicing --persona buyer --intent commercial
```

Adding the same text twice is safe. Rewording keeps history only if the question is unchanged; if the meaning changes, archive the old prompt and add a new one.

## Step 3: Scan

A scan asks every active prompt on every platform once.

- **Platforms:** ChatGPT, Gemini, Perplexity, Google AI Mode, Google AI Overviews, Microsoft Copilot, and Claude where relevant. Use the same set every time.
- **Clean conditions:** new session, no memory or custom instructions, signed out where possible, the buyer's country and language.
- **One answer per prompt, platform and day.** The ledger replaces a duplicate, so a re-run cannot inflate the sample.
- **Record failures as failures.** A platform that refused, timed out or showed no AI answer is noted in the scan log, not recorded as "not mentioned."

```bash
claude-seo run visibility_ledger.py record --prompt p001 --platform perplexity \
  --answer-file answers/p001-perplexity.txt \
  --cite https://www.g2.com/categories/invoicing --recommended no
```

Paste the full answer text. The script extracts URLs from it, works out whether the brand was named, its position among tracked brands, the order of brands, and whether the brand's own domain was cited. Pass `--recommended yes|no` when you can judge it: named in a list is a mention, picked as the answer for this buyer is a recommendation. Pass `--mentioned yes|no` only to correct a parse you have checked by reading the answer.

## Step 4: Report

```bash
claude-seo run visibility_ledger.py report --days 30
```

Windows are 7, 30 or 90 days. The report gives:

- **Visibility (0 to 100):** share of scored answers that name the brand, with the change against the previous window.
- **Citation share (0 to 100):** of scored answers that cite anything, the share citing the brand's own domain.
- **Who gets named:** the brand and each competitor, by mentions and visibility.
- **Which sites get cited:** domains ranked by the share of cited answers they appear in, owned sites marked. This is a different table on purpose. "Which brands get named" tells you who is winning. "Which sites get cited" tells you where to earn a presence.
- **By platform, topic and persona,** and **per prompt, weakest first.**

Reading rules:

- A group with fewer than 3 answers is marked thin. Report it as an observation, not a rate.
- Do not compare windows with different prompt sets or platform lists without saying so.
- A move of a few points on a small sample is noise. Look for the same direction across two consecutive scans before calling it a change.
- Name collisions are excluded and counted separately. If the count is not zero, read those answers.

## Step 5: Hand Off

The report says where the brand stands. It does not say what to do. Pass the ledger to `visibility-plan`, which reads the answers and the cited sources and writes the ranked Plan.

## Cadence

- **Weekly** scan for an active engagement, **monthly** for maintenance.
- **Prompt review** monthly: retire prompts that never produce an AI answer, add prompts from new sales language. Log every change, since it breaks comparability.
- **Re-research** after several actions ship or the prompt set changes.

## Guardrails

- **Never fabricate an answer or a citation.** Only record what a platform returned.
- **No personal data in prompts.** Prompts are sent to third parties.
- **Respect platform terms.** Manual scans at human pace; API scans within provider limits. No scraping of consumer interfaces at volume.
- **Spending needs a yes.** On a paid platform, adding prompts, forcing a scan or requesting research can cost credits. Say what it will cost and wait for approval.
- **A score is not a promise.** Visibility is a sampled rate over a chosen prompt set. Never present it as market share or as a guarantee.

## Output

1. The ledger folder: `project.json`, `prompts.json`, `answers.jsonl`.
2. **Prompt set table:** id, text, topic, persona, scored or not and why.
3. **Scan log:** date, platforms, answers recorded, failures.
4. **Visibility report** (markdown from Step 4) with a three-line reading: where the brand stands, the biggest gap, what to check next.

## Next Step

- Turn the answers into ranked actions: `visibility-plan`
- One-off diagnostic with a composite score: `aeo-audit`
- Sub-questions under one head topic: `fanout-coverage`
- Produce the pages the Plan asks for: `content-engine`

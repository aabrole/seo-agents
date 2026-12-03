---
name: visibility-plan
description: Use when AI visibility data exists and the question is what to do about it. Reads the recorded AI answers and the sources they cite, then writes a ranked Plan of actions (new page, page edit, technical fix, outreach, community), each with its evidence, the tracked prompts it should move, and a status that ends in a verified or unverified check. Also use when the user mentions "AI visibility plan," "what should we do to get cited," "why is the competitor cited and not us," "action plan from the AI answers," "work the plan," "mark it done," "did that change help," "verify the fix," or "research again."
user-invocable: true
argument-hint: "<ledger folder> [topic or prompt ids to focus on]"
license: MIT
metadata:
  author: aabrole
  version: "1.0.0"
  category: seo
---

# Visibility Plan

Turns recorded AI answers into a ranked list of work, then closes the loop on each item: do it, report it done, check whether it took effect. Every action carries the answers that justify it and names the prompts it is meant to move, so nobody has to trust the recommendation.

Why this works: advice written from a score is generic. Advice written from the answers is specific, because the answers show which page an assistant quoted, which third-party list it trusted, and which competitor filled the slot. And an action that names its target prompts can be checked later against those same prompts, which is the only honest way to say a change helped.

The closed loop:

```
prompt-tracking            visibility-plan                    content-engine and others
scan and ledger    ->   research   ->   ranked Plan   ->   do the work   ->   report done
      ^                                                                            |
      +----------- next scans answer: verified, unverified, or research again -----+
```

## Input

- **Ledger folder** from `prompt-tracking` (required), with at least one full scan
- **Client truth** (`client-truth.md`) if it exists
- **Focus** (optional): a topic or a set of prompt ids. Default is the weakest scored prompts across all topics.

If a Jam workspace is connected, its Plan is the starting point. Read `references/jam-adapter.md` first and work from its actions instead of writing a parallel plan.

## Role

You are the strategist who has to justify each hour of work to the client. You propose few actions, each traceable to evidence, and you drop anything you cannot tie to a tracked prompt.

## Step 1: Read the Answers

Run the report and open the ledger:

```bash
claude-seo run visibility_ledger.py report --days 30
```

For the weakest scored prompts, read the full answer text, not the summary. For each, note: who was named and in what order, what was said about them, which URLs were cited, and what the answer would have needed to include the client. For large ledgers, delegate this to the `aeo-answer-researcher` agent, one topic per agent.

## Step 2: Research the Sources

For each prompt cluster, open the cited pages. Three questions:

1. **Which pages do the assistants trust?** Note the page type (comparison, list, docs, forum thread, review site), its structure, and the specific passage that was used.
2. **Which sources cite competitors and not the client?** Lists, directories, review sites and roundups that name rivals are outreach targets.
3. **Where is the client missing or wrong?** No page on the topic, a page that buries the answer, a stale fact, a blocked crawler, or an assistant repeating something false about the brand.

Record what you read. An action's evidence is a list of answer ids and source URLs, not a paraphrase.

## Step 3: Write Actions

Five kinds:

| Kind | What it is | Hand off to |
|---|---|---|
| `new_page` | A page the client does not have: comparison, guide, use case, glossary entry | `content-engine` |
| `page_edit` | A change to a live page: answer block, missing fact, passage independence, correction | `content-engine`, `striking-distance`, `fanout-coverage` |
| `technical` | Crawler access, rendering, schema, llms.txt, indexing | `geo-technical`, `seo-technical`, `schema-markup` |
| `outreach` | Earn a place on a third-party page the assistants already cite | `authority-campaign`, `linkbuilding` |
| `community` | Take part in a thread or community the assistants cite | `platform-seo` |

Each action needs:

- **Title:** the deliverable in one line.
- **Why:** the evidence in a sentence, with numbers. "Globex is named in 6 of 8 answers to the agency prompts and each cites its /compare page; the client has no comparison page."
- **Evidence:** answer ids and source URLs.
- **Target prompts:** the tracked prompt ids it should move. No target prompts, no action.
- **Target URL:** the page to create or change.
- **Impact, confidence, effort,** each 1 to 5. Priority is impact times confidence divided by effort.

```bash
claude-seo run visibility_ledger.py plan add --kind new_page \
  --title "Acme vs Globex for agencies" \
  --why "Globex named in 6 of 8 agency answers, each citing globex.com/compare; Acme has no comparison page" \
  --prompts p001,p004,p009 --evidence 2026-11-10:p001:chatgpt \
  --evidence https://globex.com/compare --target-url https://acme.com/vs-globex \
  --impact 4 --confidence 3 --effort 2
```

Scoring guide: impact rises with the number and commercial value of target prompts; confidence rises when the same gap shows on two or more platforms and across two scans; effort counts the client's time as well as yours.

Aim for 8 to 15 open actions. More than that is a backlog, not a plan. Include at least one `technical` check on the first run, because a blocked crawler makes every content action pointless.

## Step 4: Work the Plan

```bash
claude-seo run visibility_ledger.py plan list
claude-seo run visibility_ledger.py plan status a001 in_progress
claude-seo run visibility_ledger.py plan status a001 done --url https://acme.com/vs-globex
```

Statuses:

| Status | Meaning |
|---|---|
| `suggested` | On the Plan, not started |
| `in_progress` | Someone started it |
| `sent` | Outreach only: the pitch went out, waiting on the third party |
| `done` | Reported done, with the URL of what changed |
| `verified` / `unverified` | Checked against later answers |
| `dismissed` | Taken off the Plan by a person |
| `superseded` | Later research no longer supports it |

Take the top open action, hand it to the skill in the table above with its evidence and target prompts, and report it done only when the change is live and the URL returns 200.

## Step 5: Verify

Done is a claim. Verified is a result.

```bash
claude-seo run visibility_ledger.py plan verify a001
```

The check compares answers to the action's target prompts before and after the done date. It returns:

- **verified:** the target URL was cited in a later answer, or mention rate or owned citation rate on the target prompts rose by 10 points or more.
- **unverified:** enough later answers exist and nothing moved.
- **pending:** fewer than 3 answers since the done date. Scan again first.

For `technical` actions, verify the fix itself (fetch as the crawler, validate the markup) and record it by hand with the evidence in a note:

```bash
claude-seo run visibility_ledger.py plan status a003 verified --note "GPTBot fetch returns 200, robots.txt line removed 2026-11-14"
```

Read verdicts with care. Assistants refresh on their own schedules, competitors move too, and a thin baseline makes any verdict provisional; the check says so when that is the case. An unverified action is information: revisit the evidence before repeating the same kind of work.

## Step 6: Research Again

Rewrite the Plan when several actions have shipped, when the prompt set changes, or every 4 to 6 weeks. Actions the new evidence no longer supports move to `superseded`. Do not delete them; the history is the record of what was tried.

## Guardrails

- **No action without evidence and target prompts.** If you cannot cite an answer or a source, it is a hunch. Label it or drop it.
- **Do not chase one answer.** A gap seen once on one platform is not a pattern.
- **Never propose manipulating an assistant.** No hidden text, prompt injection, fake reviews, sockpuppet posts or paid placements passed off as editorial. Earn the citation or leave it.
- **Corrections first.** If an assistant states something false about the brand, fixing the source of that claim outranks every growth action.
- **The human approves.** Publishing, redirects, outreach in the client's name and any credit spend on a paid platform need a yes.
- **No promised outcomes.** A plan raises the odds of citation. It does not guarantee one.

## Output

1. **Research notes:** per topic, who is named, which sources are trusted, where the client is missing or wrong.
2. **The Plan:** ranked table of open actions with kind, title, why, target prompts, target URL, priority and hand-off skill. Stored in `plan.json`.
3. **This week:** the top three actions, each with its first concrete step.
4. **Verification log:** actions checked, verdicts, and the before and after rates.

## Next Step

- Write or edit the page behind an action: `content-engine`
- Off-site actions: `authority-campaign`, `platform-seo`, `review-amplification`
- Technical actions: `geo-technical`, `geo-crawlers`, `schema-markup`
- Client-facing summary: `geo-report`

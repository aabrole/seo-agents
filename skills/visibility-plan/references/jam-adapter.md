# Jam Adapter

Use this when a Jam (spreadjam.com) workspace is connected, either through its MCP server (`https://api.spreadjam.com/mcp`) or a `JAM_API_KEY` for the REST API (`https://api.spreadjam.com/v1`). Jam then does the scanning, the research and the first draft of the Plan. The skills in this repo do the work and keep the client's own evidence trail.

Not connected? Nothing here applies. Use the local ledger (`scripts/visibility_ledger.py`).

Jam's own documentation is the authority and changes over time: https://docs.spreadjam.com/llms.txt. Check a tool's description before relying on anything below.

## How the Pieces Map

| Jam | This repo |
|---|---|
| Prompts with topic, intent, persona | `prompts.json` in the ledger (`prompt-tracking` Step 2) |
| Scans (visibility runs) | A scan in `prompt-tracking` Step 3 |
| Answers | `answers.jsonl` |
| Analytics: visibility, citation share | `visibility_ledger.py report` overview |
| Analytics metric `citations` | "Who gets named" table |
| Analytics metric `sources` | "Which sites get cited" table |
| Research | `visibility-plan` Steps 1 and 2 |
| Actions (the Plan) | `plan.json` |
| Opportunity brief | The evidence brief in `content-engine` Step 2 |
| Brand profile, `notConfusedWith` | `client-truth.md` sections 1, 2, 6, 7, 8 |

The action kinds and statuses are the same on both sides (`new_page`, `page_edit`, `technical`, `outreach`, `community`; `suggested` through `verified`), so an action can be mirrored without translation.

## Session Order

1. Confirm the workspace (`get_me`). With several sites, pass the project id on every call.
2. Read where things stand: the analytics overview, the prompt list, the prompt cap, the credit balance.
3. Read the Plan (`list_actions`, suggested first), then one action in full (`get_action`) for its evidence, target prompts and agent instructions.
4. Do the work with this repo's skills. For a `new_page`, read the opportunity brief and write it through `content-engine`, checking every fact against `client-truth.md`, which Jam does not have.
5. Report it done with the live URL (`complete_action`). Jam checks the page once and marks it verified or unverified.
6. Check the research state before requesting new research. Never start a run while one is going.

Answer "what should we do" from the Plan, not from the numbers.

## Rules

- **Ask before anything that spends credits or changes what is tracked.** Adding prompts, forcing a scan, asking Jam to draft content, opening a pull request and re-running research all qualify. State the cost shown in the tool description and wait for a yes.
- **Expect one unrequested spend.** After a project's first research run, Jam drafts a few top pages from the plan's included credits. Report it as expected, not as an anomaly.
- **Drafts are not deliverables.** A Jam draft goes through `content-engine` Steps 4 to 6 (client truth check, claim verification, hygiene) before a client sees it.
- **Do not double count.** Report Jam's numbers or the local ledger's numbers for a given window, never a blend. They use different platform sets and sample sizes.
- **Keys stay out of files.** Never print or commit an API key or poll token.
- **Handle refusals plainly.** A plan-inactive or insufficient-credits error is for the human to resolve in the dashboard. A conflict on a scan or research request means one is already running: wait, do not retry.

## What Jam Does Not Replace

- The client truth file and the claim check against it.
- Traditional SEO: rankings, technical health, internal linking, GSC.
- The human approvals in `client-truth.md` section 9.
- Judgement on whether an action is worth the client's money.

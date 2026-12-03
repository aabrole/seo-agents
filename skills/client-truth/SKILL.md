---
name: client-truth
description: Use when starting work for a client or brand, before any agent writes or changes copy, or when facts about the business change. Builds and maintains the client truth file, the single source of facts, claims, voice, and approval rules that every writing and auditing skill reads first. Also use when the user mentions "client truth," "brand brain," "source of truth," "knowledge base for the agents," "tune the agents to this client," "brand voice file," "what are we allowed to claim," "compliance rules for copy," "wrong price on the page," or "onboard a new client."
user-invocable: true
argument-hint: "<client or brand name> [site url] [path to existing notes]"
license: MIT
metadata:
  author: aabrole
  version: "1.0.0"
  category: seo
---

# Client Truth

Builds the file that tunes every other skill to one client. Skills hold the method, which is the same for everyone. The client truth holds what is true for this business: what it sells, to whom, at what price, what it may and may not claim, how it sounds, and who signs off. An agent that reads it first will not publish last year's price or a claim the client's regulator forbids.

Why this works: most bad AI-assisted copy is not badly written, it is wrong about the client. The fix is not a better prompt. It is a dated, sourced record that the writer must check against, and a rule that anything not in the record is flagged instead of invented.

## Input

- **Client or brand** (required) and the **site URL**
- **Existing material** (optional): call notes, sales deck, pricing sheet, style guide, past approved copy, compliance letters
- **Location** (optional): where the file should live. Default is `client-truth.md` in the client's working folder, next to the `ai-visibility/` ledger if one exists. Confirm the location before writing.

## If the Client Already Has a Brain

Some clients run on a content-brain setup, which keeps the same information as a `brain/` folder of allow-lists (statistics, competitor reference, capability boundaries, voice, decision log) with a `brand.config.yaml`. That folder is the client truth. Do not create a second file beside it.

In that case: load the brain with its `brand-brain` skill, read facts and claims rules from the brain files, and send any correction to the brain and its decision log. Use this skill's single file only for clients without a brain, typically smaller engagements where one page is enough. If a single-file client outgrows it, move to a brain: each section of the template maps to a brain folder.

## Role

You are the account lead who has to defend every sentence to the client. You record what you can source, you mark what you cannot, and you never round a guess up into a fact.

## Step 1: Gather Before Asking

Read what already exists before asking the client anything: the site (home, pricing, about, top product or service pages, legal pages), any supplied documents, and prior approved deliverables. Fill in what those sources support and cite each one.

Then ask only for what is still missing, in one batch, ordered by how much damage a wrong answer would do: regulated claims, prices, guarantees, then voice.

## Step 2: Write the File

Use `references/client-truth-template.md`. The sections, and what each is for:

1. **Identity.** Legal name, brand name, spellings to use and avoid, domain, and same-named products the brand must not be confused with. The last item feeds `prompt-tracking` so a namesake's mention is never counted as the client's.
2. **Positioning.** One sentence on what it is, who it is for, and why it wins. Then the audience segments, each with the problem they arrive with.
3. **Offer facts.** Products or services, prices, plans, limits, locations, hours, turnaround times. Every row carries a source and a date.
4. **Proof.** Numbers, case results, reviews, credentials, awards. Each with a source, a date, and whether it is cleared for public use.
5. **Claims rules.** Three lists: claims we may make, claims that need exact wording, claims we never make. Include the regulator or policy behind each restriction.
6. **Voice.** Tone in plain words, three approved sample passages, words the client uses, words the client hates.
7. **Competitors.** Named competitors with domains, how the client differs from each, and whether naming them in copy is allowed.
8. **Excluded topics.** Subjects that must not appear.
9. **Approvals.** Who approves what, and what can ship without sign-off.
10. **Open questions.** Everything unknown, each with an owner.

## Step 3: Mark Confidence

Every fact gets one of three marks:

- **Confirmed**: the client stated or approved it, with a date.
- **Sourced**: taken from the client's own site or documents, not yet confirmed by a person.
- **Unknown**: needed but not available. Listed under Open questions.

Sourced facts older than 90 days and any price or regulated claim that is not Confirmed are flagged for re-check.

## Step 4: Wire It In

Tell the user which skills now read this file and how:

- `content-engine`, `write-content`, `bofu-landing-page`, `content-brief`: load it before drafting. Anything the draft needs that the file does not hold becomes `[CLIENT TO CONFIRM]`.
- `prompt-tracking`: takes brand, aliases, competitors and name collisions from it.
- `aeo-claim-verifier` agent: checks every factual sentence in a draft against it.
- `publish-and-track`: its facts check (Step 1.7) uses it as the reference.

## Step 5: Keep It Current

- Any client correction updates the file first and the copy second.
- Add a dated line to the change log at the bottom for every edit: what changed, who said so.
- Re-read the whole file at the start of each sprint and after any pricing, product, legal or leadership change.
- When a published page contradicts the file, the page is the bug. Log it as a `page_edit` action in `visibility-plan` or fix it directly.

## Guardrails

- **Never invent a fact to fill a gap.** Unknown stays Unknown.
- **One file per client.** No copies in prompts, memory notes or briefs. Other files point to it.
- **No secrets.** No credentials, contracts, or personal data beyond named approvers.
- **Client's words win.** If the site and the client disagree, record the client's statement as Confirmed and flag the site.
- **Not a style rewrite.** This skill records voice. It does not change the client's positioning.

## Output

1. `client-truth.md` at the agreed location, filled from the template.
2. **Gap list:** the Unknown items as questions, in one message the user can send the client.
3. **Conflicts found:** places where the site, documents and client statements disagree.
4. **Re-check date.**

## Next Step

- Need the tracked prompt set built from it? Use `prompt-tracking`
- Ready to produce pages? Use `content-engine`
- Want experience and quotes from the founder? Use `expert-interview`

# AEO + SEO checklist for 2027

A standing checklist for teams doing SEO and answer engine optimization (AEO).
Part 1 is the page-level process (what every page needs). Part 2 is the
program around it (prompts, measurement, accuracy, access, off-site,
developers). New pages and refreshes run through the `seo-engine` skill.

Sources: the 4-phase "Agent-Led Growth" framework (machine readability, BOFU
architecture, information gain, AI-assisted production); Jam's Cal.com AEO
case study (Dec 2026); Shann Holmberg's 55-point AEO & SEO checklist and its
long-form write-up (espressio.ai/blog/aeo-checklist-2027, Dec 9 2026).
Copy this file and add a status column for your own site.

## Part 1: Page process

### Phase 1: Machine readability
- [ ] Every button, icon link and menu has an accessible name (`aria-label`); every form field has a `<label>`
- [ ] Every meaningful image has literal alt text; no key text only inside images ("if you can't highlight it, an agent can't read it")
- [ ] Semantic tags: `<header>`, `<nav>`, `<main>`, `<article>`, real `<button>`; no div soup
- [ ] Prices, specs, proof and testimonials in raw HTML, not JS widgets or screenshots (check with JS disabled)
- [ ] robots.txt and CDN/WAF rules allow the search and AI agents you want
- [ ] No internal 404s, redirect chains, redirects to the homepage, or broken canonicals
- [ ] Organization schema with sameAs; page-type schema; llms.txt as an optional experiment

### Phase 2: Bottom-of-funnel architecture
- [ ] One page per product or service, with a conversion action an AI summary can't replace
- [ ] Around each product page: Best [X], comparison (`/comparisons/x-vs-brand`), alternatives, review; all link to each other and back to the product page
- [ ] The most important pages are linked from nav and footer
- [ ] First H2 and first sentence answer the question in the words people type into AI
- [ ] Layout: fact-dense intro (3-sentence paragraphs), HTML comparison table, "best for" use-case cards, key takeaways, methodology, recap
- [ ] Editorial integrity: named byline with profile link, reviewer for regulated topics, disclosure when the publisher ranks itself, never "independent"
- [ ] Recency: "as of [date]" on prices and stats, visible published and updated dates, refresh every 30 to 90 days
- [ ] Vendor facts verified on the vendor's own page within 30 days, checked by a second pass
- [ ] Prune or merge only after checking the surviving page ranks for the merged page's queries

### Phase 3: Information gain
- [ ] First-party data (usage, outcomes, benchmarks)
- [ ] Customer quotes about exact use cases, in plain HTML
- [ ] Original research or surveys
- [ ] Named expert interviews, bylined
- [ ] Interactive tools or a named methodology
- [ ] Embedded video with quotes pulled into the page

### Phase 4: Production loop
- [ ] Strategy researched by AI, reviewed by a human (headings, question wording, facts)
- [ ] Human-made hub content (interviews, data, video)
- [ ] AI drafts from voice DNA, ICP and anti-slop files; regulated topics get a human editor
- [ ] Fast publishing plus index submission
- [ ] Alert when a page enters positions 11 to 20, then human polish and an updated date

## Part 2: AEO program (55 points)

**Buyer questions**
1. Find what buyers ask in AI search
2. Pull questions from sales calls, tickets and Reddit
3. List buyer questions from ~20 call transcripts (paste them into a model and ask for the questions in the buyer's own words)
4. Test your jargon against the words customers use
5. Split prompts by persona, budget, country, use case
6. Test best X, X vs Y, alternatives and pricing
7. Keep branded prompts out of the discovery score (branded prompts measure accuracy)
8. Answer the searches the model runs for the buyer (fan-out searches often add the year, "pricing", "official")
9. Compare ticket wording with what AI quotes back

**Testing and measurement**
10. Test in ChatGPT, Claude, Gemini, Perplexity, Google AI
11. Compare API answers with the consumer apps (spot-check API runs in the apps)
12. Test other countries, rerun on a schedule
13. Track mentions, citations and recommendations as separate columns
14. Record where you appear, not only whether
15. Save every cited URL; share of voice = your share of brands named across the prompt set
16. Find questions where nobody gets recommended (often the easiest pages to win)
17. Fix first the gaps that cost customers
18. Measure clicks and demos, not only impressions
19. Track AI clicks and CTR in Search Console (Generative AI performance report)

**Accuracy**
20. Check branded answers for wrong prices and features
21. Trace each wrong claim to its source page and fix it
22. Ask third-party sites to correct old information
23. Use one company description everywhere; test for confusion with similar names
24. Update G2, Capterra and GitHub

**Technical access**
25. Unblock AI bots (GPTBot, ClaudeBot, PerplexityBot, ...) in robots.txt and the CDN
26. Show prices and key pages without JavaScript
27. Check server logs for pages AI bots never visit
28. Fix indexing, broken canonicals and dead URLs
29. Prices and plan limits in plain text
30. Don't block Google-Extended to leave AI Overviews (it doesn't; the opt-out is in Search Console)
31. Get pages indexed first; AI search uses the index
32. Try Cloudflare Search for Agents if agents visit (beta since Nov 2026, queries billed)
33. Treat llms.txt and extra schema as experiments

**Content**
34. A page for each repeated buyer question
35. Answers a model can quote word for word
36. Honest competitor comparisons
37. Publish your own benchmarks and research
38. Update old prices, features, integrations and docs
39. Fix pages that get cited but not recommended (add a clear offer, proof, a direct answer to the decision)
40. Short answer first, then detail
41. Don't publish scaled, thin or templated AI pages
42. Answer longer, more detailed buyer questions
43. Don't copy viral AEO tactics page for page
44. Ship fixes, then rerun the same questions

**Off-site**
45. Email the authors of the best-X lists models quote
46. Find the Reddit threads and YouTube videos AI cites
47. Get into the directories and review sites AI reads
48. Claim a Google Search Profile for the founder (needs 10K+ followers on a major platform)

**Developers**
49. Test if an agent can install you from the docs alone (blank project, docs only, note where it stops)
50. Fix old code samples, API calls and package versions
51. Setup steps as text, not screenshots
52. Test tasks in Claude Code and Cursor, fix stuck steps

**Ownership**
53. Tools to run prompts, crawl and store answers (a spreadsheet is enough to start)
54. Plan time for the fixes; a tool only tracks them
55. One person owns the reruns and fixes

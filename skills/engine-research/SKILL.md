---
name: engine-research
description: Stage 1 (steps 1 to 9) of the seo-engine pipeline. Turns a seed keyword into keyword data, a dated SERP snapshot, structured competitor page extraction, search intent and winning format, content and visual gap matrices, internal evidence, and externally validated claims. Use from seo-engine, or alone when asked to research a keyword before writing.
---

# Engine: research (steps 1 to 9)

Writes into `<run>/research/`. Every file is dated and names its sources.
Read `engine.config.md` first for the data provider and site.

## 1. Seed (gate G1)
The human gives a seed keyword, topic or goal. Record it verbatim in
`STATUS.md`. If it is a goal ("win more citations for X"), propose 3 seed
keywords with a one-line reason each and wait for a pick.

## 2. Keyword enrichment -> `keywords.md`
From the configured SEO data API (`seo-dataforseo`, Ahrefs MCP, or similar):
volume, difficulty, intent, parent topic, SERP features for the seed; then
the top 30 matching and related terms. Group into one primary keyword plus
secondaries that share the same results page. Add the site's own Search
Console queries containing the seed's core words (90 days), and pull out
long, question-shaped variants (10+ words) as H2 and FAQ candidates; these
mirror the searches AI assistants run for the buyer.

## 3. SERP snapshot -> `serp.md`
Organic top 10 with titles and dates, AI Overview citations, People Also Ask,
video and forum results. Date the snapshot. Sponsored results are not the AI
Overview and not rank 1; exclude them.

## 4. Competitor page extraction -> `competitors/<n>-<domain>.md`
Top 5 organic plus any AI-Overview-cited page outside them, one subagent per
page. Decision model: keep headings, tables, images and diagrams, FAQs,
length, shown dates, byline, schema types; drop menus, ads, footers.
Extraction model fills exactly:

```
URL | format (guide/list/comparison/tool/vendor page/forum/video) | words | updated date shown | byline
H1:
H2/H3 outline:
Tables (what each compares):
Visuals (header, diagrams, screenshots, video):
FAQs:
First 60 words, verbatim:
The concrete value given up front (number, steps, named picks, definition):
```

## 5. Intent + ranking format -> `intent.md`
Learn, compare or buy, with the count of page-1 results per format. If page 1
is vendor product pages, forums or video for a query the user wanted a blog
post for, write "Intent mismatch" and recommend the right format.

## 6 and 7. Content gap + visual gap -> `gaps.md`
One matrix: subtopics as rows, ranking pages as columns, each cell covered /
thin / missed / outdated. A second matrix for visuals: diagram, comparison
table, flowchart, screenshot, video, calculator. Anything missed or thin on 4
or 5 of 5 pages is an angle candidate. Also list what the ranking pages get
wrong or have out of date.

## 8. Internal research -> `internal.md`
The site's own docs, past articles (search the sitemap), proof points file,
ICP file, Search Console data for related pages, and any call notes or
transcripts the user points to. Flag any existing page that already ranks top
20 for the primary keyword: that is a refresh, not a new article.

## 9. External validation -> `claims.md`
Every number or factual claim the research surfaced, one row each: claim,
source URL, verbatim quote, date read, second source, status (2 sources / 1
source / removed). Vendor facts (prices, features) come only from the vendor's
own page, read within the last 30 days, never from a roundup or an AI answer.
Unsourced claims are marked removed and may not be used in the draft.

## Hand-off
Update `STATUS.md` steps 1 to 9 and summarize in 5 lines: primary keyword and
volume, intent and winning format, top 3 gaps, refresh-vs-new call, and the
questions stage 2 will ask.

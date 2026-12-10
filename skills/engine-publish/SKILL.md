---
name: engine-publish
description: Stage 6 (steps 20 and 21) of the seo-engine pipeline. Writes the meta title, description and slug, adds internal links in both directions and schema markup, then pushes the approved article to the CMS or commits it to git, submits it for indexing, and adds it to the refresh watch list. Runs only after the review doc is approved.
---

# Engine: publish (steps 20 and 21)

Runs only when gate G4 is quoted as passed in `STATUS.md`. Writes into
`<run>/publish/`.

## 20. Publish prep -> `item.json` / `body.html`
- **Meta title** under 60 characters, primary keyword first.
- **Meta description** under 155 characters, answers the query.
- **Slug**: the primary keyword, lowercase, no dates. Confirm it is free (HTTP
  404 on the target URL).
- **Schema**: Article (real author, datePublished, dateModified) plus FAQPage
  for visible FAQs and ItemList for lists. Validate with `seo-schema`.
- **Internal links**: link to the parent hub and the matching product or
  service page; find at least 2 existing pages to link in, using anchor text
  that already exists in their copy. Record both directions.
- **Body**: one H1 (often supplied by the template), images with alt text,
  tables as `<table>`, absolute internal URLs if the CMS rewrites relative ones.

## 21. Distribution (from `engine.config.md` `cms:`)
- **CMS** (WordPress, Webflow, Contentful, ...): create the item as a draft via
  the CMS API or MCP, read it back and compare body length, then publish.
- **git**: write the article into the site repo's content folder, commit
  (`add <slug> article`), and push or open a PR per the repo's rules.
- **manual**: hand over `body.html`, `item.json` and the visuals folder.

Then:
1. Apply the inbound link edits on the existing pages (save each page's
   previous version first).
2. Submit the new and edited URLs (IndexNow, or Search Console URL inspection).
3. Verify live: HTTP 200, H1, schema parses, links resolve, images load.
4. Append `url,primary_query,published,target_position` to
   `<runs_dir>/WATCHLIST.csv` for the striking-distance refresh loop.
5. Write `publish-log.md`: URL, publish time, links in and out, schema,
   submission result, rollback files.

---
name: engine-visuals
description: Stage 4 (step 16) of the seo-engine pipeline. Fills every visual placeholder in the draft (header image, diagrams, flowcharts, screenshots) according to the visual strategy brief, through an image model API, hand-written SVG, or a design brief for a design tool.
---

# Engine: visuals (step 16)

Input: `brief/visuals.md` and the `[[VISUAL: ...]]` placeholders in
`draft/draft.md`. Output: `<run>/visuals/` plus `visuals/manifest.csv`
(placeholder id, file, alt text, width x height, how it was made).

| Visual | Default route |
|---|---|
| Header image | Image model API (e.g. the `seo-image-gen` skill) or the site's own cover template. Keep a consistent house style; no AI-rendered text inside the image. |
| Diagram / flowchart | Hand-written SVG from the build brief (one subagent per visual), rendered to PNG/WebP. Exact labels, brand colors, readable at 50% width. |
| Comparison table | HTML `<table>` in the body, never an image. |
| Product screenshot | A real capture of the product. Never invent UI. |
| Anything needing a designer | Write `visuals/design-requests/<id>.md` (purpose, size, content, labels, style refs) and leave the placeholder; note it in `STATUS.md`. |

Rules:
- No text inside an image that is not also in the body copy.
- Alt text describes literally what the image shows.
- WebP under 200 KB; keep the master file.

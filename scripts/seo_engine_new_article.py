#!/usr/bin/env python3
"""Scaffold one run of the seo-engine pipeline (skills/seo-engine/SKILL.md).

Creates <runs-dir>/<YYYY-MM-DD>-<slug>/ with one folder per stage and a
STATUS.md table of the 21 steps and 4 human gates. Also creates
<runs-dir>/WATCHLIST.csv and, with --init-config, an engine.config.md template
in the current directory. Never overwrites an existing run or config.

Usage:
    python3 scripts/seo_engine_new_article.py "content brief template"
    python3 scripts/seo_engine_new_article.py "ai receptionist" --type comparison
    python3 scripts/seo_engine_new_article.py "x" --refresh https://example.com/blog/x
    python3 scripts/seo_engine_new_article.py --init-config

Output: JSON on stdout, e.g. {"run_dir": "...", "status": "...", "created": true}
"""
import argparse
import datetime
import json
import os
import re
import sys

TYPES = ["guide", "list", "comparison", "alternatives", "review", "glossary", "landing"]

STEPS = [
    ("research", 1, "Seed keyword", "G1"),
    ("research", 2, "Keyword enrichment -> research/keywords.md", ""),
    ("research", 3, "SERP snapshot -> research/serp.md", ""),
    ("research", 4, "Competitor page extraction -> research/competitors/", ""),
    ("research", 5, "Intent + ranking format -> research/intent.md", ""),
    ("research", 6, "Content gap -> research/gaps.md", ""),
    ("research", 7, "Visual gap -> research/gaps.md", ""),
    ("research", 8, "Internal research -> research/internal.md", ""),
    ("research", 9, "External validation -> research/claims.md", ""),
    ("brief", 10, "Pre-draft questions -> brief/questions.md", ""),
    ("brief", 11, "Subject-matter input -> brief/context.md", "G2"),
    ("brief", 12, "Angle + positioning brief -> brief/angle.md", "G3"),
    ("brief", 13, "Visual strategy brief -> brief/visuals.md", ""),
    ("draft", 14, "Outline with visual slots -> draft/outline.md", ""),
    ("draft", 15, "Draft with placeholders -> draft/draft.md", ""),
    ("visuals", 16, "Visuals -> visuals/ + manifest.csv", ""),
    ("qa", 17, "Visual QA -> qa/visual-qa.md", ""),
    ("qa", 18, "Article QA -> qa/article-qa.md", ""),
    ("qa", 19, "Review doc -> qa/REVIEW.md", "G4"),
    ("publish", 20, "Publish prep -> publish/item.json", ""),
    ("publish", 21, "Distribution + watch list -> publish/publish-log.md", ""),
]

CONFIG_TEMPLATE = """# engine.config.md (read by the seo-engine skills)

site: https://www.example.com
seo_data: dataforseo            # dataforseo | ahrefs | semrush | none
search_console: sc-domain:example.com
voice_dna: brand/voice-dna.md   # voice rules + 2 to 3 example paragraphs (required before drafting)
anti_slop: brand/anti-slop.md   # banned phrases, punctuation rules, lint command (required before drafting)
proof_points: brand/proof-points.md
icp: brand/icp.md
competitors: brand/competitors.md
visuals: svg                    # image-api | design-brief | svg
cms: manual                     # wordpress | webflow | contentful | git | manual
runs_dir: ./articles
pace: 1 to 2 articles per day
"""


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:70]


def status_md(seed, mode, page_type, today):
    lines = [
        f"# SEO engine run: {seed}",
        "",
        f"- Started: {today}",
        f"- Mode: {mode}",
        f"- Format: {page_type or 'TBD (research/intent.md decides)'}",
        "- Primary keyword: TBD",
        "- Live URL: (set at publish)",
        "",
        "A gate is passed only with the human's own words quoted in Notes.",
        "",
        "| Step | Stage | What | Gate | Status | Notes |",
        "|---|---|---|---|---|---|",
    ]
    for stage, num, what, gate in STEPS:
        done = num == 1
        note = f'seed: "{seed}"' if done else ""
        lines.append(f"| {num} | {stage} | {what} | {gate} | {'done' if done else 'todo'} | {note} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("seed", nargs="?", help="seed keyword or topic")
    ap.add_argument("--type", choices=TYPES, help="article format, if already known")
    ap.add_argument("--refresh", metavar="URL", help="refresh an existing live page")
    ap.add_argument("--runs-dir", default="./articles", help="where runs are created")
    ap.add_argument("--init-config", action="store_true", help="write engine.config.md template")
    args = ap.parse_args()

    out = {}
    if args.init_config:
        path = os.path.abspath("engine.config.md")
        if os.path.exists(path):
            out["config"] = {"path": path, "created": False}
        else:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(CONFIG_TEMPLATE)
            out["config"] = {"path": path, "created": True}
        if not args.seed:
            print(json.dumps(out))
            return 0

    if not args.seed:
        print(json.dumps({"error": "seed keyword required"}))
        return 2

    today = datetime.date.today().isoformat()
    runs_dir = os.path.abspath(args.runs_dir)
    run_dir = os.path.join(runs_dir, f"{today}-{slugify(args.seed)}")
    if os.path.exists(run_dir):
        print(json.dumps({"run_dir": run_dir, "created": False, "error": "run already exists"}))
        return 1

    for sub in ["research/competitors", "brief", "draft", "visuals/design-requests", "qa", "publish"]:
        os.makedirs(os.path.join(run_dir, sub))
    mode = f"refresh of {args.refresh}" if args.refresh else "new article"
    status = os.path.join(run_dir, "STATUS.md")
    with open(status, "w", encoding="utf-8") as fh:
        fh.write(status_md(args.seed, mode, args.type, today))

    watch = os.path.join(runs_dir, "WATCHLIST.csv")
    if not os.path.exists(watch):
        with open(watch, "w", encoding="utf-8") as fh:
            fh.write("url,primary_query,published,target_position\n")

    out.update({"run_dir": run_dir, "status": status, "watchlist": watch,
                "mode": mode, "created": True})
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())

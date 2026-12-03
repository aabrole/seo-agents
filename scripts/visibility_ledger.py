#!/usr/bin/env python3
"""
AI visibility ledger.

A local, append-only record of how AI assistants answer the questions buyers
ask, plus the Plan of actions that record justifies. It turns a one-off
citation test into something you can measure across weeks.

The ledger is a folder (default ./ai-visibility) holding four files:

  project.json    brand, domain, aliases, competitors, name collisions, cap
  prompts.json    the tracked prompt set (topic, intent, persona, scored?)
  answers.jsonl   one row per prompt x platform x day, parsed on the way in
  plan.json       ranked actions with evidence, target prompts and status

Design rules
============
1. Only unbranded prompts are scored. A prompt that names the brand or a
   tracked competitor is still tracked, but it never counts toward
   visibility or citation share, because the answer is forced.
2. One answer per prompt, platform and day. Recording the same triple again
   replaces the earlier row, so a re-run cannot inflate the sample.
3. Mentions and citations are different. "Which brands get named" and
   "which sites get cited" are reported as two separate tables.
4. A same-named product on another domain is not a mention of the brand.
5. Every number carries its sample size. Thin samples are labelled.

Standard library only. No network access.

Usage
=====
    visibility_ledger.py init --brand Acme --domain acme.com \\
        --competitor "Globex|globex.com|Globex Corp" --cap 50
    visibility_ledger.py add-prompt --text "best invoicing tool for agencies" \\
        --topic invoicing --persona buyer --intent commercial
    visibility_ledger.py record --prompt p001 --platform chatgpt \\
        --answer-file answer.txt --cite https://acme.com/pricing
    visibility_ledger.py import-citation-test audit-data/live-citation.json
    visibility_ledger.py report --days 30
    visibility_ledger.py plan add --kind new_page --title "..." --why "..." \\
        --prompts p001,p004 --impact 4 --confidence 3 --effort 2
    visibility_ledger.py plan status a001 done --url https://acme.com/x
    visibility_ledger.py plan verify a001
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

PERSONAS = ("discoverer", "buyer", "evaluator", "competitor", "branded", "control")
UNSCORED_PERSONAS = {"competitor", "branded", "control"}
ACTION_KINDS = ("new_page", "page_edit", "technical", "outreach", "community")
STATUSES = (
    "suggested", "in_progress", "sent", "done",
    "verified", "unverified", "dismissed", "superseded",
)
# status -> statuses it may move to (same-status repeats are always accepted)
TRANSITIONS = {
    "suggested": {"in_progress", "sent", "done", "dismissed", "superseded"},
    "in_progress": {"sent", "done", "dismissed", "superseded"},
    "sent": {"done", "dismissed", "superseded"},
    "done": {"verified", "unverified"},
    "unverified": {"verified", "done"},
    "verified": {"unverified"},
    "dismissed": {"suggested"},
    "superseded": {"suggested"},
}
URL_RE = re.compile(r"https?://[^\s<>\"')\]]+", re.I)
THIN_SAMPLE = 3


class LedgerError(Exception):
    """A problem the caller can fix; printed without a traceback."""


# ---------------------------------------------------------------------------
# storage
# ---------------------------------------------------------------------------

def _read_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_project(root: Path) -> dict:
    project = _read_json(root / "project.json", None)
    if project is None:
        raise LedgerError(f"No ledger at {root}. Run `init` first.")
    return project


def load_prompts(root: Path) -> list[dict]:
    return _read_json(root / "prompts.json", [])


def load_answers(root: Path) -> list[dict]:
    path = root / "answers.jsonl"
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def save_answers(root: Path, rows: list[dict]) -> None:
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    (root / "answers.jsonl").write_text(body, encoding="utf-8")


def load_plan(root: Path) -> list[dict]:
    return _read_json(root / "plan.json", [])


# ---------------------------------------------------------------------------
# parsing
# ---------------------------------------------------------------------------

def host_of(url_or_domain: str) -> str:
    """Lower-case host without scheme, path, port or a leading www."""
    value = (url_or_domain or "").strip().lower()
    if not value:
        return ""
    if "//" not in value:
        value = "//" + value
    host = urlparse(value).netloc.split("@")[-1].split(":")[0]
    return host[4:] if host.startswith("www.") else host


def same_site(host: str, domain: str) -> bool:
    """True when host is the domain or one of its subdomains."""
    host, domain = host_of(host), host_of(domain)
    return bool(domain) and (host == domain or host.endswith("." + domain))


def domain_label(domain: str) -> str:
    """The registrable-looking label: acme.com -> acme, docs.acme.co.uk -> docs."""
    host = host_of(domain)
    return host.split(".")[0] if host else ""


def name_terms(name: str, domain: str = "", aliases=None) -> list[str]:
    """Every string that counts as naming this brand, longest first."""
    terms = {name.strip()} if name and name.strip() else set()
    for alias in aliases or []:
        if alias and alias.strip():
            terms.add(alias.strip())
    host = host_of(domain)
    if host:
        terms.add(host)
        label = domain_label(host)
        if len(label) >= 4:  # short labels ("go", "hq") match too much text
            terms.add(label)
    return sorted(terms, key=len, reverse=True)


def first_index(text: str, terms: list[str]) -> int:
    """Earliest whole-word position of any term in text, or -1."""
    best = -1
    for term in terms:
        match = re.search(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", text, re.I)
        if match and (best == -1 or match.start() < best):
            best = match.start()
    return best


def extract_urls(text: str) -> list[str]:
    seen, out = set(), []
    for raw in URL_RE.findall(text or ""):
        url = raw.rstrip(".,;:!?")
        if url not in seen:
            seen.add(url)
            out.append(url)
    return out


def classify_prompt(text: str, persona: str, project: dict) -> tuple[str, bool, str | None]:
    """Return (persona, scored, unscored_reason) for a prompt text."""
    own = name_terms(project["brand"], project.get("domain", ""), project.get("aliases"))
    if first_index(text, own) != -1:
        return "branded", False, "names_brand"
    for comp in project.get("competitors", []):
        terms = name_terms(comp["name"], comp.get("domain", ""), comp.get("aliases"))
        if first_index(text, terms) != -1:
            return "competitor", False, "names_competitor"
    if persona in UNSCORED_PERSONAS:
        return persona, False, f"persona_{persona}"
    return persona, True, None


def parse_answer(text: str, cited_urls: list[str], project: dict) -> dict:
    """Derive mention, position, brand order and citation facts from an answer."""
    urls = list(dict.fromkeys(list(cited_urls) + extract_urls(text)))
    hosts = [host_of(u) for u in urls]
    domain = project.get("domain", "")
    owned_citation = any(same_site(h, domain) for h in hosts)

    own_terms = name_terms(project["brand"], domain, project.get("aliases"))
    own_at = first_index(text, own_terms)

    # A same-named product elsewhere is not us, unless our own site is in play.
    collision = False
    for other in project.get("not_confused_with", []):
        other_host = host_of(other.get("domain", ""))
        if not other_host:
            continue
        if other_host in text.lower() or any(same_site(h, other_host) for h in hosts):
            collision = True
    own_site_in_play = owned_citation or (host_of(domain) and host_of(domain) in text.lower())
    collision_suspect = collision and own_at != -1 and not own_site_in_play
    mentioned = own_at != -1 and not collision_suspect

    order = []
    if mentioned:
        order.append((own_at, project["brand"]))
    for comp in project.get("competitors", []):
        at = first_index(text, name_terms(comp["name"], comp.get("domain", ""), comp.get("aliases")))
        if at != -1:
            order.append((at, comp["name"]))
    order.sort()
    brands = [name for _, name in order]
    position = brands.index(project["brand"]) + 1 if mentioned else None

    return {
        "mentioned": mentioned,
        "position": position,
        "brands_in_order": brands,
        "cited_urls": urls,
        "owned_citation": owned_citation,
        "collision_suspect": collision_suspect,
    }


# ---------------------------------------------------------------------------
# commands: project and prompts
# ---------------------------------------------------------------------------

def _split_spec(spec: str) -> dict:
    """'Name|domain|alias1,alias2' -> {name, domain, aliases}."""
    parts = [p.strip() for p in spec.split("|")]
    if not parts or not parts[0]:
        raise LedgerError(f"Bad spec {spec!r}. Use 'Name|domain|alias1,alias2'.")
    entry = {"name": parts[0], "domain": host_of(parts[1]) if len(parts) > 1 else ""}
    entry["aliases"] = [a.strip() for a in parts[2].split(",") if a.strip()] if len(parts) > 2 else []
    return entry


def cmd_init(root: Path, args) -> dict:
    if (root / "project.json").exists() and not args.force:
        raise LedgerError(f"{root / 'project.json'} already exists. Pass --force to rewrite it.")
    root.mkdir(parents=True, exist_ok=True)
    project = {
        "brand": args.brand,
        "domain": host_of(args.domain),
        "aliases": args.alias or [],
        "competitors": [_split_spec(s) for s in args.competitor or []],
        "not_confused_with": [
            {k: v for k, v in _split_spec(s).items() if k != "aliases"}
            for s in args.not_confused_with or []
        ],
        "prompt_cap": args.cap,
        "created": date.today().isoformat(),
    }
    _write_json(root / "project.json", project)
    for name, empty in (("prompts.json", []), ("plan.json", [])):
        if not (root / name).exists():
            _write_json(root / name, empty)
    # A changed identity (aliases, competitors, collisions) changes what counts
    # as branded or as a mention, so stored classifications are rebuilt.
    project["reconciled"] = reconcile(root)
    return project


def reconcile(root: Path) -> dict:
    """Re-derive prompt scoring and answer parsing from the current project."""
    project = load_project(root)
    prompts, changed_prompts = load_prompts(root), 0
    for prompt in prompts:
        base = prompt.get("declared_persona", prompt["persona"])
        persona, scored, reason = classify_prompt(prompt["text"], base, project)
        if (persona, scored, reason) != (prompt["persona"], prompt["scored"], prompt["unscored_reason"]):
            prompt.update(persona=persona, scored=scored, unscored_reason=reason)
            changed_prompts += 1
    if prompts:
        _write_json(root / "prompts.json", prompts)
    answers, changed_answers = load_answers(root), 0
    for row in answers:
        if row.get("mention_override"):
            continue  # a person read this answer; keep their call
        fresh = parse_answer(row["answer_text"], row.get("cited_urls", []), project)
        if any(row.get(k) != v for k, v in fresh.items()):
            row.update(fresh)
            changed_answers += 1
    if answers:
        save_answers(root, answers)
    return {"prompts_reclassified": changed_prompts, "answers_reparsed": changed_answers}


def _next_id(rows: list[dict], prefix: str) -> str:
    used = [int(r["id"][len(prefix):]) for r in rows if r["id"][len(prefix):].isdigit()]
    return f"{prefix}{(max(used) + 1 if used else 1):03d}"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower()).rstrip("?.! ")


def add_prompt(root: Path, text: str, topic: str = "General", persona: str = "discoverer",
               intent: str = "", today: str | None = None) -> dict:
    project = load_project(root)
    prompts = load_prompts(root)
    text = text.strip()
    if not 3 <= len(text) <= 500:
        raise LedgerError("A prompt must be 3 to 500 characters.")
    if persona not in PERSONAS:
        raise LedgerError(f"persona must be one of: {', '.join(PERSONAS)}")
    for existing in prompts:
        if _norm(existing["text"]) == _norm(text):
            return {**existing, "existing": True}
    active = [p for p in prompts if p["status"] == "active"]
    cap = project.get("prompt_cap") or 0
    if cap and len(active) >= cap:
        raise LedgerError(f"Prompt cap reached ({cap}). Archive a prompt or raise the cap.")
    declared = persona
    persona, scored, reason = classify_prompt(text, persona, project)
    prompt = {
        "id": _next_id(prompts, "p"),
        "declared_persona": declared,
        "text": text,
        "topic": topic or "General",
        "intent": intent,
        "persona": persona,
        "scored": scored,
        "unscored_reason": reason,
        "status": "active",
        "added": today or date.today().isoformat(),
    }
    prompts.append(prompt)
    _write_json(root / "prompts.json", prompts)
    return prompt


def set_prompt_status(root: Path, prompt_id: str, status: str) -> dict:
    prompts = load_prompts(root)
    cap = load_project(root).get("prompt_cap") or 0
    for prompt in prompts:
        if prompt["id"] == prompt_id:
            active = sum(p["status"] == "active" for p in prompts)
            if status == "active" and prompt["status"] != "active" and cap and active >= cap:
                raise LedgerError(f"Prompt cap reached ({cap}). Archive a prompt or raise the cap.")
            prompt["status"] = status
            _write_json(root / "prompts.json", prompts)
            return prompt
    raise LedgerError(f"No prompt {prompt_id}.")


# ---------------------------------------------------------------------------
# commands: answers
# ---------------------------------------------------------------------------

def record_answer(root: Path, prompt_id: str, platform: str, text: str, cited_urls=None,
                  day: str | None = None, recommended: bool | None = None,
                  mentioned: bool | None = None, source: str = "manual") -> dict:
    project = load_project(root)
    if prompt_id not in {p["id"] for p in load_prompts(root)}:
        raise LedgerError(f"No prompt {prompt_id}. Add it before recording answers.")
    if not text or not text.strip():
        raise LedgerError("Refusing to record an empty answer. Log the failure instead.")
    day = day or date.today().isoformat()
    datetime.strptime(day, "%Y-%m-%d")  # validate
    platform = platform.strip().lower()
    row = {
        "id": f"{day}:{prompt_id}:{platform}",
        "date": day,
        "prompt_id": prompt_id,
        "platform": platform,
        "source": source,
        "recommended": recommended,
        "answer_text": text,
        **parse_answer(text, cited_urls or [], project),
    }
    if mentioned is not None:
        row["mention_override"] = True  # a person read it; reconcile leaves it alone
    if mentioned is not None and mentioned != row["mentioned"]:
        row["mentioned"] = mentioned
        if not mentioned:
            row["position"] = None
            row["brands_in_order"] = [b for b in row["brands_in_order"] if b != project["brand"]]
        elif project["brand"] not in row["brands_in_order"]:
            row["brands_in_order"].append(project["brand"])
            row["position"] = len(row["brands_in_order"])
    rows = [r for r in load_answers(root) if r["id"] != row["id"]]
    rows.append(row)
    rows.sort(key=lambda r: r["id"])
    save_answers(root, rows)
    return row


CITATION_TEST_PERSONA = {
    "name": "branded", "category": "buyer", "problem": "discoverer",
    "comparison": "competitor", "alternative": "competitor",
}


def import_citation_test(root: Path, path: Path, day: str | None = None) -> dict:
    """Load raw_results from aeo-audit's live_citation_test.py output."""
    data = json.loads(path.read_text(encoding="utf-8"))
    results = data.get("raw_results")
    if results is None:
        raise LedgerError(f"{path} has no raw_results; is it live_citation_test.py output?")
    imported = skipped = 0
    for result in results:
        if result.get("error") or not (result.get("response_text") or "").strip():
            skipped += 1
            continue
        label = (result.get("prompt_label") or result.get("prompt_id") or "").lower()
        persona = next((v for k, v in CITATION_TEST_PERSONA.items() if k in label), "discoverer")
        prompt = add_prompt(root, result["prompt_text"], topic="Citation test", persona=persona)
        record_answer(root, prompt["id"], result.get("provider", "unknown"),
                      result["response_text"], result.get("citations") or [],
                      day=day, source="live_citation_test")
        imported += 1
    return {"imported": imported, "skipped": skipped}


# ---------------------------------------------------------------------------
# report
# ---------------------------------------------------------------------------

def _pct(part: int, whole: int):
    return round(100 * part / whole, 1) if whole else None


def _window(rows: list[dict], start: date, end: date) -> list[dict]:
    return [r for r in rows if start <= date.fromisoformat(r["date"]) <= end]


def _summary(rows: list[dict]) -> dict:
    cited = [r for r in rows if r["cited_urls"]]
    positions = [r["position"] for r in rows if r.get("position")]
    judged = [r for r in rows if r.get("recommended") is not None]
    return {
        "answers": len(rows),
        "visibility": _pct(sum(r["mentioned"] for r in rows), len(rows)),
        "citation_share": _pct(sum(r["owned_citation"] for r in cited), len(cited)),
        "answers_with_citations": len(cited),
        "avg_position": round(sum(positions) / len(positions), 2) if positions else None,
        "recommended_rate": _pct(sum(bool(r["recommended"]) for r in judged), len(judged)),
        "thin": len(rows) < THIN_SAMPLE,
    }


def _group(rows: list[dict], key) -> dict:
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return {name: _summary(items) for name, items in sorted(groups.items())}


def build_report(root: Path, days: int = 30, as_of: str | None = None) -> dict:
    project = load_project(root)
    prompts = {p["id"]: p for p in load_prompts(root)}
    end = date.fromisoformat(as_of) if as_of else date.today()
    start = end - timedelta(days=days - 1)
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)

    everything = [r for r in load_answers(root) if r["prompt_id"] in prompts]
    scored = [r for r in everything if prompts[r["prompt_id"]]["scored"]]
    current, previous = _window(scored, start, end), _window(scored, prev_start, prev_end)
    now, before = _summary(current), _summary(previous)

    def delta(field: str):
        if now[field] is None or before[field] is None:
            return None
        return round(now[field] - before[field], 1)

    # Brand leaderboard: who gets named, and who gets cited.
    brands = [{"name": project["brand"], "domain": project.get("domain", ""), "own": True}]
    brands += [{"name": c["name"], "domain": c.get("domain", ""), "own": False}
               for c in project.get("competitors", [])]
    cited_rows = [r for r in current if r["cited_urls"]]
    leaderboard = []
    for brand in brands:
        named = sum(brand["name"] in r["brands_in_order"] for r in current)
        cites = sum(
            any(same_site(host_of(u), brand["domain"]) for u in r["cited_urls"])
            for r in cited_rows
        ) if brand["domain"] else 0
        leaderboard.append({
            "brand": brand["name"], "own": brand["own"],
            "mentions": named, "visibility": _pct(named, len(current)),
            "citation_share": _pct(cites, len(cited_rows)) if brand["domain"] else None,
        })
    leaderboard.sort(key=lambda b: (b["visibility"] or 0, b["mentions"]), reverse=True)

    # Sources: which sites the assistants cite, whoever they belong to.
    url_count, answer_count = Counter(), Counter()
    for row in cited_rows:
        hosts = [host_of(u) for u in row["cited_urls"]]
        url_count.update(hosts)
        answer_count.update(set(hosts))
    sources = [{
        "domain": host, "cited_urls": url_count[host], "answers": answer_count[host],
        "answer_share": _pct(answer_count[host], len(cited_rows)),
        "is_owned": same_site(host, project.get("domain", "")),
    } for host, _ in answer_count.most_common(25)]

    per_prompt = []
    for pid, items in sorted(_bucket(current, "prompt_id").items()):
        rivals = Counter(b for r in items for b in r["brands_in_order"] if b != project["brand"])
        per_prompt.append({
            "prompt_id": pid, "text": prompts[pid]["text"], "topic": prompts[pid]["topic"],
            "persona": prompts[pid]["persona"], **_summary(items),
            "top_rival": rivals.most_common(1)[0][0] if rivals else None,
        })
    per_prompt.sort(key=lambda p: (p["visibility"] or 0, p["citation_share"] or 0))

    active = [p for p in prompts.values() if p["status"] == "active"]
    return {
        "brand": project["brand"],
        "window": {"days": days, "start": start.isoformat(), "end": end.isoformat()},
        "prompts": {
            "active": len(active),
            "scored": sum(p["scored"] for p in active),
            "unscored": sum(not p["scored"] for p in active),
            "cap": project.get("prompt_cap"),
            "scored_without_answers": sorted(
                p["id"] for p in active
                if p["scored"] and p["id"] not in {r["prompt_id"] for r in current}
            ),
        },
        "overview": {**now, "delta_visibility": delta("visibility"),
                     "delta_citation_share": delta("citation_share"),
                     "previous_answers": before["answers"]},
        "leaderboard": leaderboard,
        "sources": sources,
        "by_platform": _group(current, lambda r: r["platform"]),
        "by_topic": _group(current, lambda r: prompts[r["prompt_id"]]["topic"]),
        "by_persona": _group(current, lambda r: prompts[r["prompt_id"]]["persona"]),
        "per_prompt": per_prompt,
        "unscored_answers": len(_window(everything, start, end)) - len(current),
        "collision_suspects": sum(bool(r.get("collision_suspect")) for r in current),
    }


def _bucket(rows: list[dict], field: str) -> dict:
    out = defaultdict(list)
    for row in rows:
        out[row[field]].append(row)
    return out


def _fmt(value, suffix: str = "") -> str:
    return "n/a" if value is None else f"{value}{suffix}"


def render_markdown(report: dict) -> str:
    over, win = report["overview"], report["window"]
    lines = [
        f"# AI visibility: {report['brand']}",
        "",
        f"Window: {win['start']} to {win['end']} ({win['days']} days). "
        f"Scored answers: {over['answers']} (previous window: {over['previous_answers']}).",
        "",
        "| Metric | Value | Change |",
        "|---|---|---|",
        f"| Visibility (0 to 100) | {_fmt(over['visibility'])} | {_fmt(over['delta_visibility'])} |",
        f"| Citation share (0 to 100) | {_fmt(over['citation_share'])} | {_fmt(over['delta_citation_share'])} |",
        f"| Average position when named | {_fmt(over['avg_position'])} | |",
        f"| Recommended rate | {_fmt(over['recommended_rate'])} | |",
        "",
    ]
    if over["thin"]:
        lines += [f"Sample is thin (under {THIN_SAMPLE} scored answers). Treat every number as a single observation.", ""]
    pr = report["prompts"]
    lines += [
        f"Prompts: {pr['active']} active, {pr['scored']} scored, {pr['unscored']} tracked but unscored"
        + (f", cap {pr['cap']}." if pr["cap"] else "."),
    ]
    if pr["scored_without_answers"]:
        lines.append("Scored prompts with no answer in this window: " + ", ".join(pr["scored_without_answers"]) + ".")
    if report["collision_suspects"]:
        lines.append(f"{report['collision_suspects']} answer(s) looked like a same-named product and were not counted as mentions.")
    lines += ["", "## Who gets named", "", "| Brand | Mentions | Visibility | Citation share |", "|---|---|---|---|"]
    for row in report["leaderboard"]:
        name = f"**{row['brand']}**" if row["own"] else row["brand"]
        lines.append(f"| {name} | {row['mentions']} | {_fmt(row['visibility'])} | {_fmt(row['citation_share'])} |")
    lines += ["", "## Which sites get cited", "", "| Domain | Answers | Share of cited answers | Cited URLs | Owned |", "|---|---|---|---|---|"]
    for row in report["sources"]:
        lines.append(f"| {row['domain']} | {row['answers']} | {_fmt(row['answer_share'])} | {row['cited_urls']} | {'yes' if row['is_owned'] else ''} |")
    for title, key in (("By platform", "by_platform"), ("By topic", "by_topic"), ("By persona", "by_persona")):
        lines += ["", f"## {title}", "", "| Group | Answers | Visibility | Citation share | Avg position |", "|---|---|---|---|---|"]
        for name, row in report[key].items():
            flag = " (thin)" if row["thin"] else ""
            lines.append(f"| {name}{flag} | {row['answers']} | {_fmt(row['visibility'])} | {_fmt(row['citation_share'])} | {_fmt(row['avg_position'])} |")
    lines += ["", "## Per prompt, weakest first", "", "| Prompt | Topic | Persona | Answers | Visibility | Citation share | Top rival |", "|---|---|---|---|---|---|---|"]
    for row in report["per_prompt"]:
        lines.append(
            f"| {row['prompt_id']}: {row['text']} | {row['topic']} | {row['persona']} | {row['answers']} | "
            f"{_fmt(row['visibility'])} | {_fmt(row['citation_share'])} | {row['top_rival'] or ''} |"
        )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# plan
# ---------------------------------------------------------------------------

def priority(impact: int, confidence: int, effort: int) -> float:
    return round(impact * confidence / effort, 2)


def plan_add(root: Path, kind: str, title: str, why: str, prompt_ids: list[str],
             evidence=None, target_url: str = "", impact: int = 3, confidence: int = 3,
             effort: int = 3, today: str | None = None) -> dict:
    if kind not in ACTION_KINDS:
        raise LedgerError(f"kind must be one of: {', '.join(ACTION_KINDS)}")
    if not why.strip():
        raise LedgerError("An action needs a why: the evidence that justifies it.")
    known = {p["id"] for p in load_prompts(root)}
    missing = [p for p in prompt_ids if p not in known]
    if missing:
        raise LedgerError(f"Unknown target prompts: {', '.join(missing)}")
    if not prompt_ids:
        raise LedgerError("An action must name the tracked prompts it should move.")
    for score in (impact, confidence, effort):
        if not 1 <= score <= 5:
            raise LedgerError("impact, confidence and effort are each 1 to 5.")
    plan = load_plan(root)
    today = today or date.today().isoformat()
    action = {
        "id": _next_id(plan, "a"), "kind": kind, "title": title.strip(), "why": why.strip(),
        "evidence": evidence or [], "target_prompts": prompt_ids, "target_url": target_url,
        "impact": impact, "confidence": confidence, "effort": effort,
        "priority": priority(impact, confidence, effort),
        "status": "suggested", "done_url": "", "done_date": None, "check": None,
        "history": [{"date": today, "status": "suggested", "note": "added"}],
    }
    plan.append(action)
    _write_json(root / "plan.json", plan)
    return action


def plan_list(root: Path, status: str | None = None, include_superseded: bool = False) -> dict:
    plan = load_plan(root)
    counts = Counter(a["status"] for a in plan)
    rows = [a for a in plan if (status and a["status"] == status)
            or (not status and (include_superseded or a["status"] != "superseded"))]
    rows.sort(key=lambda a: (-a["priority"], a["id"]))
    return {"actions": rows, "counts_by_status": dict(counts)}


def _find_action(plan: list[dict], action_id: str) -> dict:
    for action in plan:
        if action["id"] == action_id:
            return action
    raise LedgerError(f"No action {action_id}.")


def plan_status(root: Path, action_id: str, status: str, url: str = "", note: str = "",
                today: str | None = None) -> dict:
    if status not in STATUSES:
        raise LedgerError(f"status must be one of: {', '.join(STATUSES)}")
    plan = load_plan(root)
    action = _find_action(plan, action_id)
    current = action["status"]
    if status == current:
        return {**action, "changed": False}
    if status not in TRANSITIONS[current]:
        raise LedgerError(f"{action_id} is {current}; it cannot move to {status}.")
    if status == "sent" and action["kind"] != "outreach":
        raise LedgerError("Only outreach actions can be marked sent.")
    if status in ("verified", "unverified") and not note.strip():
        raise LedgerError("Setting verified or unverified by hand needs --note with the evidence. "
                          "Use `plan verify` to decide from the answers.")
    today = today or date.today().isoformat()
    if status == "done":
        action["done_date"] = today
        action["done_url"] = url or action.get("done_url") or action.get("target_url", "")
    action["status"] = status
    action["history"].append({"date": today, "status": status, "note": note})
    _write_json(root / "plan.json", plan)
    return {**action, "changed": True}


def page_key(url: str) -> str:
    """Host and path only, so tracking parameters and slashes do not matter."""
    value = (url or "").strip()
    if not value:
        return ""
    parsed = urlparse(value if "//" in value else "//" + value)
    return host_of(value) + parsed.path.rstrip("/").lower()


def _rates(rows: list[dict], url: str) -> dict:
    cited = [r for r in rows if r["cited_urls"]]
    target = page_key(url)
    return {
        "answers": len(rows),
        "mention_rate": _pct(sum(r["mentioned"] for r in rows), len(rows)),
        "owned_citation_rate": _pct(sum(r["owned_citation"] for r in cited), len(cited)),
        "target_url_cited": sum(
            any(page_key(u) == target for u in r["cited_urls"])
            for r in rows
        ) if target else 0,
    }


def plan_verify(root: Path, action_id: str, baseline_days: int = 30, min_answers: int = THIN_SAMPLE,
                threshold: float = 10.0, today: str | None = None) -> dict:
    """Decide verified / unverified from answers to the action's target prompts."""
    plan = load_plan(root)
    action = _find_action(plan, action_id)
    if action["status"] not in ("done", "unverified", "verified"):
        raise LedgerError(f"{action_id} is {action['status']}; report it done before verifying.")
    done = date.fromisoformat(action["done_date"])
    rows = [r for r in load_answers(root) if r["prompt_id"] in action["target_prompts"]]
    before = _window(rows, done - timedelta(days=baseline_days), done - timedelta(days=1))
    after = [r for r in rows if date.fromisoformat(r["date"]) > done]
    url = action.get("done_url") or action.get("target_url") or ""
    base, now = _rates(before, url), _rates(after, url)

    def gain(field: str) -> float:
        return (now[field] or 0) - (base[field] or 0)

    reasons = []
    if now["target_url_cited"]:
        reasons.append(f"target URL cited in {now['target_url_cited']} answer(s)")
    if gain("mention_rate") >= threshold:
        reasons.append(f"mention rate up {round(gain('mention_rate'), 1)} points")
    if gain("owned_citation_rate") >= threshold:
        reasons.append(f"owned citation rate up {round(gain('owned_citation_rate'), 1)} points")

    if now["answers"] < min_answers:
        verdict = "pending"
        reasons = [f"only {now['answers']} answer(s) since {action['done_date']}; need {min_answers}"]
    elif reasons:
        verdict = "verified"
    else:
        verdict = "unverified"
        reasons = ["no target URL citation and no gain of "
                   f"{threshold} points on mention or owned citation rate"]
    if base["answers"] < min_answers and verdict != "pending":
        reasons.append(f"baseline is thin ({base['answers']} answer(s)); read the verdict as provisional")

    today = today or date.today().isoformat()
    action["check"] = {"date": today, "verdict": verdict, "reasons": reasons,
                       "baseline": base, "after": now}
    if verdict != "pending" and verdict != action["status"]:
        action["status"] = verdict
        action["history"].append({"date": today, "status": verdict, "note": "; ".join(reasons)})
    _write_json(root / "plan.json", plan)
    return action


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _bool(value: str | None):
    if value is None:
        return None
    if value.lower() in ("yes", "y", "true", "1"):
        return True
    if value.lower() in ("no", "n", "false", "0"):
        return False
    raise LedgerError("Use yes or no.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local AI visibility ledger and Plan.")
    parser.add_argument("--dir", default="ai-visibility", help="ledger folder (default: ./ai-visibility)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="create the ledger")
    p.add_argument("--brand", required=True)
    p.add_argument("--domain", required=True)
    p.add_argument("--alias", action="append")
    p.add_argument("--competitor", action="append", help="'Name|domain|alias1,alias2'")
    p.add_argument("--not-confused-with", action="append", help="'Name|domain' of a same-named product")
    p.add_argument("--cap", type=int, default=50)
    p.add_argument("--force", action="store_true")

    p = sub.add_parser("add-prompt", help="track a prompt")
    p.add_argument("--text", required=True)
    p.add_argument("--topic", default="General")
    p.add_argument("--persona", default="discoverer", choices=PERSONAS)
    p.add_argument("--intent", default="")

    p = sub.add_parser("prompts", help="list prompts")
    p = sub.add_parser("prompt-status", help="pause, resume or archive a prompt")
    p.add_argument("prompt_id")
    p.add_argument("status", choices=("active", "paused", "archived"))

    p = sub.add_parser("record", help="record one AI answer")
    p.add_argument("--prompt", required=True)
    p.add_argument("--platform", required=True)
    p.add_argument("--date")
    p.add_argument("--answer")
    p.add_argument("--answer-file")
    p.add_argument("--cite", action="append", help="a cited URL (repeatable)")
    p.add_argument("--recommended", help="yes or no: did the answer recommend the brand")
    p.add_argument("--mentioned", help="yes or no: override the parsed mention")

    p = sub.add_parser("import-citation-test", help="load aeo-audit live_citation_test.py output")
    p.add_argument("path")
    p.add_argument("--date")

    p = sub.add_parser("report", help="visibility report")
    p.add_argument("--days", type=int, default=30, choices=(7, 30, 90))
    p.add_argument("--as-of")
    p.add_argument("--format", default="md", choices=("md", "json"))

    plan = sub.add_parser("plan", help="the ranked Plan of actions").add_subparsers(dest="plan_cmd", required=True)
    p = plan.add_parser("add")
    p.add_argument("--kind", required=True, choices=ACTION_KINDS)
    p.add_argument("--title", required=True)
    p.add_argument("--why", required=True)
    p.add_argument("--prompts", required=True, help="comma-separated prompt ids")
    p.add_argument("--evidence", action="append", help="answer id or source URL (repeatable)")
    p.add_argument("--target-url", default="")
    for name in ("impact", "confidence", "effort"):
        p.add_argument(f"--{name}", type=int, default=3)
    p = plan.add_parser("list")
    p.add_argument("--status", choices=STATUSES)
    p.add_argument("--include-superseded", action="store_true")
    p = plan.add_parser("status")
    p.add_argument("action_id")
    p.add_argument("status", choices=STATUSES)
    p.add_argument("--url", default="")
    p.add_argument("--note", default="")
    p = plan.add_parser("verify")
    p.add_argument("action_id")
    p.add_argument("--baseline-days", type=int, default=30)
    p.add_argument("--min-answers", type=int, default=THIN_SAMPLE)
    p.add_argument("--threshold", type=float, default=10.0)
    return parser


def run(argv=None) -> object:
    args = build_parser().parse_args(argv)
    root = Path(args.dir)
    if args.cmd == "init":
        return cmd_init(root, args)
    if args.cmd == "add-prompt":
        return add_prompt(root, args.text, args.topic, args.persona, args.intent)
    if args.cmd == "prompts":
        load_project(root)
        return load_prompts(root)
    if args.cmd == "prompt-status":
        return set_prompt_status(root, args.prompt_id, args.status)
    if args.cmd == "record":
        if args.answer_file:
            text = Path(args.answer_file).read_text(encoding="utf-8")
        elif args.answer is not None:
            text = args.answer
        else:
            text = sys.stdin.read()
        row = record_answer(root, args.prompt, args.platform, text, args.cite, args.date,
                            _bool(args.recommended), _bool(args.mentioned))
        return {k: v for k, v in row.items() if k != "answer_text"}
    if args.cmd == "import-citation-test":
        return import_citation_test(root, Path(args.path), args.date)
    if args.cmd == "report":
        report = build_report(root, args.days, args.as_of)
        return render_markdown(report) if args.format == "md" else report
    if args.plan_cmd == "add":
        ids = [p.strip() for p in args.prompts.split(",") if p.strip()]
        return plan_add(root, args.kind, args.title, args.why, ids, args.evidence,
                        args.target_url, args.impact, args.confidence, args.effort)
    if args.plan_cmd == "list":
        return plan_list(root, args.status, args.include_superseded)
    if args.plan_cmd == "status":
        return plan_status(root, args.action_id, args.status, args.url, args.note)
    return plan_verify(root, args.action_id, args.baseline_days, args.min_answers, args.threshold)


def main(argv=None) -> int:
    try:
        result = run(argv)
    except LedgerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(result if isinstance(result, str) else json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

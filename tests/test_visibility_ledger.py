"""Tests for scripts/visibility_ledger.py (AI visibility ledger and Plan)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS = _REPO_ROOT / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import visibility_ledger as vl  # noqa: E402


@pytest.fixture()
def ledger(tmp_path: Path) -> Path:
    root = tmp_path / "ai-visibility"
    vl.cmd_init(root, argparse.Namespace(
        brand="Acme", domain="https://www.acme.com/", alias=["Acme Invoicing"],
        competitor=["Globex|globex.com|Globex Corp", "Initech|initech.io"],
        not_confused_with=["Acme Anvils|acme-anvils.com"], cap=5, force=False,
    ))
    return root


def _seed(root: Path) -> dict:
    return vl.add_prompt(root, "best invoicing tool for small agencies", "invoicing", "buyer")


# --- parsing helpers -------------------------------------------------------

def test_host_and_site_matching():
    assert vl.host_of("https://www.Acme.com:443/pricing?x=1") == "acme.com"
    assert vl.same_site("docs.acme.com", "acme.com")
    assert not vl.same_site("notacme.com", "acme.com")
    assert not vl.same_site("acme.com", "")


def test_first_index_respects_word_boundaries():
    assert vl.first_index("Try Acme today", ["Acme"]) == 4
    assert vl.first_index("The acmeist movement", ["Acme"]) == -1
    assert vl.first_index("pre-acme era", ["Acme"]) == -1


def test_extract_urls_dedupes_and_trims_punctuation():
    text = "See https://acme.com/pricing. Also (https://globex.com/x), and https://acme.com/pricing."
    assert vl.extract_urls(text) == ["https://acme.com/pricing", "https://globex.com/x"]


# --- prompts ---------------------------------------------------------------

def test_init_normalises_domain_and_refuses_overwrite(ledger: Path):
    project = vl.load_project(ledger)
    assert project["domain"] == "acme.com"
    assert project["competitors"][0] == {"name": "Globex", "domain": "globex.com", "aliases": ["Globex Corp"]}
    with pytest.raises(vl.LedgerError):
        vl.cmd_init(ledger, argparse.Namespace(
            brand="X", domain="x.com", alias=None, competitor=None,
            not_confused_with=None, cap=5, force=False))


def test_unbranded_prompt_is_scored(ledger: Path):
    prompt = _seed(ledger)
    assert prompt["id"] == "p001"
    assert prompt["scored"] is True and prompt["unscored_reason"] is None


@pytest.mark.parametrize("text,persona,reason", [
    ("Acme reviews", "branded", "names_brand"),
    ("is acme.com any good", "branded", "names_brand"),
    ("Globex Corp alternatives", "competitor", "names_competitor"),
])
def test_named_prompts_are_tracked_but_unscored(ledger: Path, text, persona, reason):
    prompt = vl.add_prompt(ledger, text, persona="buyer")
    assert prompt["scored"] is False
    assert prompt["persona"] == persona
    assert prompt["unscored_reason"] == reason


def test_control_persona_is_unscored(ledger: Path):
    prompt = vl.add_prompt(ledger, "what is the capital of France", persona="control")
    assert prompt["scored"] is False and prompt["unscored_reason"] == "persona_control"


def test_add_prompt_is_idempotent_and_enforces_cap(ledger: Path):
    first = _seed(ledger)
    again = vl.add_prompt(ledger, "  Best invoicing tool for small agencies? ")
    assert again["existing"] is True and again["id"] == first["id"]
    for i in range(4):
        vl.add_prompt(ledger, f"how do agencies handle late invoices {i}")
    with pytest.raises(vl.LedgerError, match="cap"):
        vl.add_prompt(ledger, "one prompt too many")
    vl.set_prompt_status(ledger, first["id"], "archived")
    assert vl.add_prompt(ledger, "one prompt too many")["id"] == "p006"


# --- answers ---------------------------------------------------------------

def test_record_parses_mention_position_and_citations(ledger: Path):
    prompt = _seed(ledger)
    row = vl.record_answer(
        ledger, prompt["id"], "ChatGPT",
        "Top picks: Globex for enterprises, then Acme Invoicing for agencies. See https://acme.com/pricing.",
        ["https://www.g2.com/categories/invoicing"], day="2026-11-01",
    )
    assert row["platform"] == "chatgpt"
    assert row["mentioned"] is True and row["position"] == 2
    assert row["brands_in_order"] == ["Globex", "Acme"]
    assert row["owned_citation"] is True
    assert row["cited_urls"] == ["https://www.g2.com/categories/invoicing", "https://acme.com/pricing"]


def test_same_prompt_platform_day_replaces_not_appends(ledger: Path):
    prompt = _seed(ledger)
    vl.record_answer(ledger, prompt["id"], "perplexity", "Globex.", day="2026-11-01")
    vl.record_answer(ledger, prompt["id"], "perplexity", "Acme.", day="2026-11-01")
    rows = vl.load_answers(ledger)
    assert len(rows) == 1 and rows[0]["mentioned"] is True


def test_name_collision_is_not_a_mention(ledger: Path):
    prompt = _seed(ledger)
    row = vl.record_answer(
        ledger, prompt["id"], "gemini",
        "Acme makes great anvils.", ["https://acme-anvils.com/shop"], day="2026-11-01")
    assert row["collision_suspect"] is True and row["mentioned"] is False
    assert row["position"] is None
    ours = vl.record_answer(
        ledger, prompt["id"], "gemini",
        "Acme (acme.com) is an invoicing tool, unlike acme-anvils.com.", day="2026-11-02")
    assert ours["mentioned"] is True and ours["collision_suspect"] is False


def test_mention_override_and_guards(ledger: Path):
    prompt = _seed(ledger)
    row = vl.record_answer(ledger, prompt["id"], "claude", "They suggest the usual vendors.",
                           day="2026-11-01", mentioned=True)
    assert row["mentioned"] is True and row["mention_override"] is True and row["position"] == 1
    with pytest.raises(vl.LedgerError, match="empty"):
        vl.record_answer(ledger, prompt["id"], "claude", "   ")
    with pytest.raises(vl.LedgerError, match="No prompt"):
        vl.record_answer(ledger, "p999", "claude", "text")
    with pytest.raises(ValueError):
        vl.record_answer(ledger, prompt["id"], "claude", "text", day="11/01/2026")


def test_import_citation_test_maps_personas_and_skips_errors(ledger: Path, tmp_path: Path):
    payload = {"raw_results": [
        {"prompt_id": "category", "prompt_label": "Category query", "provider": "openai",
         "prompt_text": "What are the best invoicing tools in 2026?",
         "response_text": "Acme and Globex lead.", "citations": []},
        {"prompt_id": "name", "prompt_label": "Name query", "provider": "openai",
         "prompt_text": "What is Acme? What do they do?",
         "response_text": "Acme sells invoicing software.", "citations": []},
        {"prompt_id": "problem", "prompt_label": "Problem query", "provider": "perplexity",
         "prompt_text": "I need help with late client payments.", "response_text": "", "error": "timeout"},
    ]}
    path = tmp_path / "live.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert vl.import_citation_test(ledger, path, day="2026-11-01") == {"imported": 2, "skipped": 1}
    prompts = {p["text"]: p for p in vl.load_prompts(ledger)}
    assert prompts["What are the best invoicing tools in 2026?"]["scored"] is True
    assert prompts["What is Acme? What do they do?"]["scored"] is False
    with pytest.raises(vl.LedgerError):
        bad = tmp_path / "bad.json"
        bad.write_text("{}", encoding="utf-8")
        vl.import_citation_test(ledger, bad)


# --- report ----------------------------------------------------------------

def _populate(root: Path) -> None:
    scored = _seed(root)
    branded = vl.add_prompt(root, "Acme pricing")
    # previous window: never named
    for day in ("2026-10-05", "2026-10-06"):
        vl.record_answer(root, scored["id"], "chatgpt", "Globex is the usual pick.",
                         ["https://globex.com/"], day=day)
    # current window: named in 2 of 4, own site cited once
    vl.record_answer(root, scored["id"], "chatgpt", "Acme, then Globex.",
                     ["https://acme.com/pricing", "https://g2.com/a"], day="2026-11-03")
    vl.record_answer(root, scored["id"], "perplexity", "Globex, then Acme.",
                     ["https://g2.com/a", "https://g2.com/b"], day="2026-11-03")
    vl.record_answer(root, scored["id"], "chatgpt", "Globex and Initech.",
                     ["https://globex.com/"], day="2026-11-10")
    vl.record_answer(root, scored["id"], "perplexity", "Initech.", day="2026-11-10")
    # branded answers must never move the score
    vl.record_answer(root, branded["id"], "chatgpt", "Acme costs $20.", day="2026-11-10")


def test_report_scores_only_unbranded_answers(ledger: Path):
    _populate(ledger)
    report = vl.build_report(ledger, days=30, as_of="2026-11-15")
    over = report["overview"]
    assert over["answers"] == 4 and report["unscored_answers"] == 1
    assert over["visibility"] == 50.0
    assert over["answers_with_citations"] == 3
    assert over["citation_share"] == 33.3
    assert over["avg_position"] == 1.5
    assert over["delta_visibility"] == 50.0  # 0 -> 50 against the previous window
    assert over["previous_answers"] == 2
    assert report["prompts"]["scored"] == 1 and report["prompts"]["unscored"] == 1


def test_report_separates_brand_citations_from_sources(ledger: Path):
    _populate(ledger)
    report = vl.build_report(ledger, days=30, as_of="2026-11-15")
    board = {b["brand"]: b for b in report["leaderboard"]}
    assert report["leaderboard"][0]["brand"] == "Globex"
    assert board["Globex"]["visibility"] == 75.0 and board["Acme"]["own"] is True
    assert board["Globex"]["citation_share"] == 33.3
    sources = {s["domain"]: s for s in report["sources"]}
    # g2.com is cited in 2 answers by 3 URLs: answers, not URLs, drive the share
    assert sources["g2.com"]["answers"] == 2 and sources["g2.com"]["cited_urls"] == 3
    assert sources["g2.com"]["answer_share"] == 66.7 and sources["g2.com"]["is_owned"] is False
    assert sources["acme.com"]["is_owned"] is True
    assert report["by_platform"]["chatgpt"]["visibility"] == 50.0
    assert report["by_platform"]["chatgpt"]["thin"] is True


def test_report_flags_scored_prompts_without_answers_and_renders(ledger: Path):
    _populate(ledger)
    silent = vl.add_prompt(ledger, "how to chase overdue invoices politely")
    report = vl.build_report(ledger, days=30, as_of="2026-11-15")
    assert report["prompts"]["scored_without_answers"] == [silent["id"]]
    text = vl.render_markdown(report)
    assert "| **Acme** |" in text and "## Which sites get cited" in text
    assert "no answer in this window: " + silent["id"] in text
    empty = vl.build_report(ledger, days=7, as_of="2026-01-01")
    assert empty["overview"]["visibility"] is None
    assert "n/a" in vl.render_markdown(empty)


# --- plan ------------------------------------------------------------------

def _action(root: Path, prompt_id: str, kind: str = "new_page", **kw) -> dict:
    return vl.plan_add(root, kind, "Agency invoicing comparison",
                       "Globex is named in 3 of 4 answers; no Acme page compares the two.",
                       [prompt_id], today="2026-11-11", **kw)


def test_plan_add_requires_evidence_and_known_prompts(ledger: Path):
    prompt = _seed(ledger)
    action = _action(ledger, prompt["id"], impact=4, confidence=3, effort=2)
    assert action["id"] == "a001" and action["priority"] == 6.0 and action["status"] == "suggested"
    with pytest.raises(vl.LedgerError, match="why"):
        vl.plan_add(ledger, "new_page", "t", " ", [prompt["id"]])
    with pytest.raises(vl.LedgerError, match="Unknown target prompts"):
        vl.plan_add(ledger, "new_page", "t", "because", ["p404"])
    with pytest.raises(vl.LedgerError, match="must name"):
        vl.plan_add(ledger, "new_page", "t", "because", [])
    with pytest.raises(vl.LedgerError, match="1 to 5"):
        vl.plan_add(ledger, "new_page", "t", "because", [prompt["id"]], effort=0)


def test_plan_list_ranks_by_priority_and_hides_superseded(ledger: Path):
    prompt = _seed(ledger)
    low = _action(ledger, prompt["id"], impact=2, confidence=2, effort=4)
    high = _action(ledger, prompt["id"], impact=5, confidence=4, effort=1)
    gone = _action(ledger, prompt["id"])
    vl.plan_status(ledger, gone["id"], "superseded")
    listing = vl.plan_list(ledger)
    assert [a["id"] for a in listing["actions"]] == [high["id"], low["id"]]
    assert listing["counts_by_status"] == {"suggested": 2, "superseded": 1}
    assert len(vl.plan_list(ledger, include_superseded=True)["actions"]) == 3


def test_plan_status_transitions(ledger: Path):
    prompt = _seed(ledger)
    page = _action(ledger, prompt["id"])
    pitch = _action(ledger, prompt["id"], kind="outreach")
    assert vl.plan_status(ledger, page["id"], "in_progress")["changed"] is True
    assert vl.plan_status(ledger, page["id"], "in_progress")["changed"] is False  # safe to repeat
    with pytest.raises(vl.LedgerError, match="outreach"):
        vl.plan_status(ledger, page["id"], "sent")
    assert vl.plan_status(ledger, pitch["id"], "sent")["status"] == "sent"
    with pytest.raises(vl.LedgerError, match="cannot move"):
        vl.plan_status(ledger, page["id"], "verified", note="x")
    done = vl.plan_status(ledger, page["id"], "done", url="https://acme.com/vs-globex", today="2026-11-12")
    assert done["done_date"] == "2026-11-12" and done["done_url"] == "https://acme.com/vs-globex"
    with pytest.raises(vl.LedgerError, match="needs --note"):
        vl.plan_status(ledger, page["id"], "verified")
    vl.plan_status(ledger, pitch["id"], "dismissed")
    assert vl.plan_status(ledger, pitch["id"], "suggested")["status"] == "suggested"


def test_plan_verify_pending_then_verified(ledger: Path):
    prompt = _seed(ledger)
    for day in ("2026-11-01", "2026-11-05", "2026-11-09"):
        vl.record_answer(ledger, prompt["id"], "chatgpt", "Globex.", ["https://globex.com/"], day=day)
    action = _action(ledger, prompt["id"])
    with pytest.raises(vl.LedgerError, match="report it done"):
        vl.plan_verify(ledger, action["id"])
    vl.plan_status(ledger, action["id"], "done", url="https://acme.com/vs-globex/", today="2026-11-12")
    vl.record_answer(ledger, prompt["id"], "chatgpt", "Globex.", day="2026-11-13")
    pending = vl.plan_verify(ledger, action["id"], today="2026-11-14")
    assert pending["status"] == "done" and pending["check"]["verdict"] == "pending"
    vl.record_answer(ledger, prompt["id"], "chatgpt", "Acme or Globex.",
                     ["https://acme.com/vs-globex?utm_source=chatgpt"], day="2026-11-20")
    vl.record_answer(ledger, prompt["id"], "perplexity", "Globex.", day="2026-11-20")
    verified = vl.plan_verify(ledger, action["id"], today="2026-11-21")
    assert verified["status"] == "verified"
    assert verified["check"]["after"]["target_url_cited"] == 1
    assert verified["check"]["baseline"]["mention_rate"] == 0.0
    assert verified["history"][-1]["status"] == "verified"


def test_plan_verify_unverified_when_nothing_moved(ledger: Path):
    prompt = _seed(ledger)
    action = _action(ledger, prompt["id"])
    vl.plan_status(ledger, action["id"], "done", url="https://acme.com/x", today="2026-11-12")
    for day in ("2026-11-13", "2026-11-14", "2026-11-15"):
        vl.record_answer(ledger, prompt["id"], "chatgpt", "Globex.", day=day)
    result = vl.plan_verify(ledger, action["id"], today="2026-11-16")
    assert result["status"] == "unverified"
    assert any("baseline is thin" in r for r in result["check"]["reasons"])


# --- CLI -------------------------------------------------------------------

def test_cli_round_trip(tmp_path: Path, capsys):
    root = str(tmp_path / "led")
    assert vl.main(["--dir", root, "init", "--brand", "Acme", "--domain", "acme.com",
                    "--competitor", "Globex|globex.com"]) == 0
    assert vl.main(["--dir", root, "add-prompt", "--text", "best invoicing tool", "--persona", "buyer"]) == 0
    assert vl.main(["--dir", root, "record", "--prompt", "p001", "--platform", "chatgpt",
                    "--answer", "Acme is solid.", "--recommended", "yes"]) == 0
    capsys.readouterr()
    assert vl.main(["--dir", root, "report", "--days", "7"]) == 0
    assert "# AI visibility: Acme" in capsys.readouterr().out
    assert vl.main(["--dir", root, "plan", "add", "--kind", "technical", "--title", "Unblock GPTBot",
                    "--why", "robots.txt disallows GPTBot", "--prompts", "p001"]) == 0
    assert vl.main(["--dir", root, "plan", "status", "a001", "sent"]) == 2
    assert "error:" in capsys.readouterr().err
    assert vl.main(["--dir", str(tmp_path / "nope"), "report"]) == 2


# --- review fixes ----------------------------------------------------------

def test_reinit_reconciles_prompts_and_answers(ledger: Path):
    prompt = vl.add_prompt(ledger, "Hooli alternatives for agencies", persona="buyer")
    assert prompt["scored"] is True
    seeded = _seed(ledger)
    vl.record_answer(ledger, seeded["id"], "chatgpt", "Acme sells widgets, see widgets-acme.io.",
                     day="2026-11-01")
    kept = vl.record_answer(ledger, seeded["id"], "gemini", "Acme at widgets-acme.io.",
                            day="2026-11-01", mentioned=True)
    assert kept["mention_override"] is True
    project = vl.cmd_init(ledger, argparse.Namespace(
        brand="Acme", domain="acme.com", alias=None, competitor=["Hooli|hooli.com"],
        not_confused_with=["Acme Widgets|widgets-acme.io"], cap=5, force=True))
    assert project["reconciled"] == {"prompts_reclassified": 1, "answers_reparsed": 1}
    prompts = {p["id"]: p for p in vl.load_prompts(ledger)}
    assert prompts[prompt["id"]]["scored"] is False
    assert prompts[prompt["id"]]["unscored_reason"] == "names_competitor"
    rows = {r["platform"]: r for r in vl.load_answers(ledger)}
    assert rows["chatgpt"]["mentioned"] is False and rows["chatgpt"]["collision_suspect"] is True
    assert rows["gemini"]["mentioned"] is True  # a person's correction survives
    # dropping the competitor again restores the declared persona
    vl.cmd_init(ledger, argparse.Namespace(
        brand="Acme", domain="acme.com", alias=None, competitor=None,
        not_confused_with=None, cap=5, force=True))
    restored = {p["id"]: p for p in vl.load_prompts(ledger)}[prompt["id"]]
    assert restored["scored"] is True and restored["persona"] == "buyer"


def test_reactivating_a_prompt_respects_the_cap(ledger: Path):
    first = _seed(ledger)
    for i in range(4):
        vl.add_prompt(ledger, f"filler prompt number {i}")
    assert vl.set_prompt_status(ledger, first["id"], "active")["status"] == "active"  # idempotent at cap
    vl.set_prompt_status(ledger, first["id"], "paused")
    vl.add_prompt(ledger, "replacement prompt")
    with pytest.raises(vl.LedgerError, match="cap"):
        vl.set_prompt_status(ledger, first["id"], "active")


@pytest.mark.parametrize("target,cited", [
    ("https://acme.com/new/", "https://acme.com/new/?utm_source=chatgpt"),
    ("https://acme.com/new?ref=plan", "https://www.acme.com/new"),
    ("acme.com/New", "https://acme.com/new/#pricing"),
])
def test_target_url_matching_ignores_query_slash_and_www(ledger: Path, target, cited):
    assert vl.page_key(target) == vl.page_key(cited) == "acme.com/new"
    prompt = _seed(ledger)
    action = _action(ledger, prompt["id"])
    vl.plan_status(ledger, action["id"], "done", url=target, today="2026-11-12")
    for day in ("2026-11-13", "2026-11-14"):
        vl.record_answer(ledger, prompt["id"], "chatgpt", "Globex.", day=day)
    vl.record_answer(ledger, prompt["id"], "chatgpt", "Globex.", [cited], day="2026-11-15")
    result = vl.plan_verify(ledger, action["id"], today="2026-11-16")
    assert result["check"]["after"]["target_url_cited"] == 1 and result["status"] == "verified"
    assert vl.page_key("https://acme.com/newer") != vl.page_key(target)


def test_launcher_allowlist_and_docs_use_managed_runtime():
    import runtime
    assert "visibility_ledger.py" in runtime.ALLOWED_CORE_SCRIPTS
    for rel in ("skills/prompt-tracking/SKILL.md", "skills/visibility-plan/SKILL.md",
                "skills/content-engine/SKILL.md", "agents/aeo-answer-researcher.md",
                "agents/aeo-claim-verifier.md"):
        text = (_REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "python3 scripts/" not in text, rel

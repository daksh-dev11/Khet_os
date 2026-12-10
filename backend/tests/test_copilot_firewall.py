from __future__ import annotations

import ast
import json
from decimal import Decimal
from pathlib import Path
from string import Formatter

from app.copilot.firewall import allowed_numbers, canonical, find_leaks
from app.copilot.summary import build_verified_summary
from helpers import run_engines

ROOT = Path(__file__).resolve().parents[2]
FAQ_PLACEHOLDERS = {
    "q_lph",
    "area_ha",
    "zone_count",
    "zone_area_ha",
    "zone_run_minutes",
    "total_run_minutes",
    "dry_run_threshold_a",
    "dry_run_confirm_s",
    "rated_current_a",
    "gross_inr",
    "subsidy_rate_pct",
    "pmksy_subsidy_inr",
    "net_payable_inr",
}


def _preset_session(preset_id, data, clock, respx_mock):
    return run_engines(preset_id, 6, data, clock, respx_mock)


def test_firewall_only_allows_summary_numbers(data, clock, respx_mock):
    session = _preset_session("nashik_onion_1_5ha", data, clock, respx_mock)
    summary = build_verified_summary(session, "en")
    allowed = allowed_numbers(summary)

    assert find_leaks("7 zones", allowed) == ["7"]
    assert find_leaks("₹1,30,000", allowed) == ["1,30,000"]
    assert find_leaks("3 zones, ₹1,26,800, 164 minutes", allowed) == []


def test_firewall_normalises_format_and_splits_bad_comma_groups():
    allowed = allowed_numbers({"amount": "1.50"})
    assert find_leaks("1.5", allowed) == []
    assert find_leaks("1.50%", allowed) == []
    assert find_leaks("1,2,3", set()) == ["1", "2", "3"]
    assert find_leaks("१२", allowed) == ["non_latin_digit"]


def test_summary_hash_is_not_an_allowed_number():
    summary = {"summary_hash": "sha256:9876543210"}
    assert Decimal("9876543210") not in allowed_numbers(summary)


def test_summary_size_for_all_presets_and_locales(data, clock, respx_mock):
    for preset_id in (
        "nashik_onion_1_5ha",
        "jalna_tomato_0_8ha",
        "karnal_wheat_3_2ha",
    ):
        session = _preset_session(preset_id, data, clock, respx_mock)
        for locale in ("en", "hi"):
            summary = build_verified_summary(session, locale)
            serialized = json.dumps(
                summary, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            assert len(serialized) <= 4096
            assert summary["summary_hash"] == f"sha256:{canonical(summary)}"


def test_copilot_faq_uses_only_allowed_placeholders():
    for locale in ("en", "hi"):
        faq = json.loads(
            (ROOT / "public" / "data" / f"i18n.{locale}.json").read_text(
                encoding="utf-8"
            )
        )["copilot_faq"]
        for item in faq:
            names = {
                name
                for _, name, _, _ in Formatter().parse(item["a"])
                if name is not None
            }
            assert names <= FAQ_PLACEHOLDERS


def _imported_modules(tree: ast.Module) -> set[str]:
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


def test_copilot_import_graph_is_isolated():
    app_dir = ROOT / "backend" / "app"
    engine_files = list((app_dir / "engine").rglob("*.py"))
    copilot_files = list((app_dir / "copilot").rglob("*.py"))

    for path in engine_files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert not any(
            module == "app.copilot" or module.startswith("app.copilot.")
            for module in _imported_modules(tree)
        )
    for path in copilot_files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert not any(
            module == "app.engine" or module.startswith("app.engine.")
            for module in _imported_modules(tree)
        )

    llm_tree = ast.parse(
        (app_dir / "copilot" / "llm.py").read_text(encoding="utf-8")
    )
    ask_llm = next(
        node
        for node in ast.walk(llm_tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "ask_llm"
    )
    arguments = ask_llm.args.args + ask_llm.args.kwonlyargs
    assert "tools" not in {argument.arg for argument in arguments}

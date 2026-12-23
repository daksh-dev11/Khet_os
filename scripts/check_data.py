import gzip
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "public" / "data"
PRESET_DIR = ROOT / "public" / "presets"
DATA_FILES = (
    "crops.json",
    "kvk_directory.json",
    "catalog_and_rules.json",
    "i18n.en.json",
    "i18n.hi.json",
)
PRESET_FILES = (
    "nashik_onion_1_5ha.json",
    "karnal_wheat_3_2ha.json",
    "jalna_tomato_0_8ha.json",
)
SIZES = (32, 40, 50, 63, 75, 90, 110)
ALL_CHECK_KEYS = {
    "G1": (
        "boundary_matches_field",
        "crop_and_sowing_confirmed",
        "area_reasonable_confirmed",
    ),
    "G2": (
        "kvk_reviewed",
        "sampling_guide_understood",
        "soil_values_copied_from_card",
        "provisional_acknowledged",
    ),
    "G3": (
        "inventory_physically_seen",
        "pump_nameplate_read",
        "pipe_measured",
        "spare_phone_tested",
    ),
    "G4": (
        "bucket_test_physically_done",
        "pipe_measurements_confirmed",
        "power_hours_confirmed",
    ),
    "G5": (
        "dealer_quote_obtained",
        "bis_marks_verified",
        "net_payable_accepted",
    ),
    "G6": (
        "handover_cards_shared",
        "earthing_verified",
        "ct_sensor_and_relay_installed",
        "live_cutoff_test_done",
    ),
}
C12_CODES = (
    "AUDIT_NO_PUMP",
    "AUDIT_EXISTING_SYSTEM_CONFLICT",
    "KVK_NONE_IN_STATE_SHARD",
    "KVK_PHONE_MISSING",
    "KVK_COORD_APPROXIMATE",
    "SOIL_EC_HIGH",
    "SOIL_MODE_SWITCH_AFTER_PASS",
    "SUB_LANDHOLDING_MISSING",
    "SUB_QUOTE_BELOW_CAP",
    "SUB_NEGATIVE_NET",
    "GATE_EVIDENCE_INVALID",
    "GATE_CHECKS_UNKNOWN",
    "SESSION_FORBIDDEN",
    "PRESET_NOT_FOUND",
    "PLOT_POLYGON_NOT_CLOSED",
    "PLOT_STATE_UNSUPPORTED",
    "COPILOT_OFFLINE_FAQ",
    "DEFICIT_IRRIGATION",
    "SCHEDULE_SCALED",
    "KUSUM_COMPONENT_B_CANDIDATE",
    "HYD_OFFLINE_NO_RECOMPUTE",
)


def fail(message: str) -> None:
    print(message)


def load_json(path: Path, failures: list[str]):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        failures.append(f"{path.relative_to(ROOT)}: cannot read valid UTF-8 JSON ({exc})")
        return None


def iter_values(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from iter_values(item)
    elif isinstance(value, list):
        for item in value:
            yield from iter_values(item)
    else:
        yield value


def required_rule_skus(rules: dict) -> set[str]:
    required = set(rules["shared"])
    required.update(item["sku_id"] for item in rules["optional"])
    required.add(rules["adapter_sku_gi"])
    required.add(rules["storage_sku"])
    required.update(rules["starter_sku_by_pump_type"].values())
    for key in ("valve_by_flow", "filter_by_flow"):
        required.update(item["sku_id"] for item in rules[key])
    for method in rules["methods"].values():
        for component in ("lateral", "head", "fittings"):
            item = method.get(component)
            if item is not None:
                required.add(item["sku_id"])
    for family in ("submain_family", "mainline_family"):
        required.update(f"{rules[family]}-{size}" for size in SIZES)
    return required


def data_error_codes() -> set[str]:
    spec = ROOT / "docs" / "01_PRD_AND_DOMAIN_SPEC.md"
    if not spec.is_file():
        return set()
    text = spec.read_text(encoding="utf-8")
    codes = set()
    sections = re.findall(
        r"#### 6\.\d+\.5 Failure and Edge Cases(.*?)(?=#### |### |\Z)",
        text,
        re.S,
    )
    for section in sections:
        codes.update(re.findall(r"\|\s*`([A-Z][A-Z0-9_]*)`\s*\|", section))
    return codes


def validate_i18n(locales: dict[str, dict], failures: list[str]) -> None:
    en, hi = locales["en"], locales["hi"]
    for locale, document in locales.items():
        strings = document.get("strings", {})
        plan_text = document.get("plan_text", {})
        if any(not isinstance(value, str) or not value.strip() for value in strings.values()):
            failures.append(f"i18n.{locale}.json: empty or non-string strings value")
        if any(not isinstance(value, str) or not value.strip() for value in plan_text.values()):
            failures.append(f"i18n.{locale}.json: empty or non-string plan_text value")
        if any(isinstance(value, str) and not value.strip() for value in iter_values(document["copilot_faq"])):
            failures.append(f"i18n.{locale}.json: empty FAQ value")
        for day in range(1, 8):
            prefix = f"schedule.{day}."
            expected_tasks = 2 if day == 6 else 3
            expected = {prefix + "title"} | {
                prefix + f"task.{task}" for task in range(1, expected_tasks + 1)
            }
            missing = expected - plan_text.keys()
            if missing:
                failures.append(
                    f"i18n.{locale}.json: schedule day {day} missing {', '.join(sorted(missing))}"
                )
        for step in range(1, 7):
            if f"wiring.{step}" not in plan_text:
                failures.append(f"i18n.{locale}.json: missing wiring.{step}")
    for member in ("strings", "plan_text"):
        if set(en[member]) != set(hi[member]):
            failures.append(f"i18n: en/hi {member} key sets differ")
    en_faq = {item.get("id") for item in en["copilot_faq"] if isinstance(item, dict)}
    hi_faq = {item.get("id") for item in hi["copilot_faq"] if isinstance(item, dict)}
    if en_faq != hi_faq or len(en_faq) != len(en["copilot_faq"]) or len(hi_faq) != len(hi["copilot_faq"]):
        failures.append("i18n: copilot_faq ids differ or are missing")

    required = {f"code.{code}" for code in data_error_codes() | set(C12_CODES)}
    required.update(f"check.{key}" for keys in ALL_CHECK_KEYS.values() for key in keys)
    required.update(f"stage.{stage}.title" for stage in range(1, 7))
    required.update(
        f"gate.status.{key}"
        for key in ("locked", "active", "awaiting_hitl", "passed", "rejected", "invalidated")
    )
    required.update(
        f"gate.mode.{key}"
        for key in ("on_site", "remote_attested", "preset_attested", "electrician_signed")
    )
    required.update(
        {
            "bom.amount",
            "bom.item",
            "bom.qty",
            "class.excessive",
            "class.high",
            "class.marginal",
            "class.ok",
            "comfort.label",
            "common.preview",
            "copilot.source",
            "copilot.source.fallback",
            "copilot.source.llm",
            "copilot.summary_hash",
            "crop.days_after_sowing",
            "crop.kc_today",
            "deficit.accept",
            "deficit.reduce",
            "deficit.source",
            "field.budget_inr",
            "field.docs_ready",
            "field.has_filter",
            "field.has_spare_android",
            "field.irrigation_method",
            "field.planned_area",
            "field.total_landholding",
            "hyd.bucket_litres",
            "hyd.deficit_pct",
            "hyd.flow",
            "hyd.friction",
            "hyd.velocity",
            "method.surface",
            "power.solar",
            "kvk.call",
            "kvk.directions",
            "kvk.distance",
            "kvk.distance_label",
            "hyd.remove_last",
            "hyd.total_minutes",
            "hyd.zone_minutes",
            "plan.delta_line_count",
            "plot.area_acres",
            "plot.area_bigha",
            "resources.inventory.sump_tank_l",
            "resources.budget_inr_per_ha",
            "sim.dry_run_banner",
            "sim.dry_threshold",
            "sim.over_threshold",
            "sim.pump_off",
            "sim.pump_on",
            "sim.rated_current",
            "sim.relay_closed",
            "sim.relay_tripped",
            "sim.trip_below",
            "soil.mode",
            "sub.price_basis.catalog_estimate",
            "sub.price_basis.dealer_quote",
            "sub.kusum_none",
            "sub.affordable",
            "sub.not_subsidised",
            "sub.not_affordable",
            "sub.price_basis.catalog_estimate",
            "sub.price_basis.dealer_quote",
            "sub.phase_zones",
            "sub.rate",
            "sub.upsize_forced",
            "unit.km",
            "unit.inr_per_ha",
            "water.municipal",
            "water.tank",
            "preset.pill.a",
            "preset.pill.b",
            "preset.pill.c",
        }
    )
    for locale, document in locales.items():
        missing = required - document["strings"].keys()
        if missing:
            failures.append(
                f"i18n.{locale}.json: missing required strings: {', '.join(sorted(missing))}"
            )


def main() -> int:
    failures: list[str] = []
    documents = {}
    actual_data_files = {path.name for path in DATA_DIR.glob("*.json")}
    if actual_data_files != set(DATA_FILES):
        failures.append(
            f"public/data: expected exactly {', '.join(DATA_FILES)}"
        )
    for filename in DATA_FILES:
        path = DATA_DIR / filename
        document = load_json(path, failures)
        if document is None:
            continue
        documents[filename] = document
        meta = document.get("meta")
        if (
            not isinstance(meta, dict)
            or meta.get("as_of") != "2026-12-02"
            or not meta.get("source_note")
        ):
            failures.append(
                f"{path.relative_to(ROOT)}: meta.as_of must be 2026-12-02 and meta.source_note is required"
            )
        limit = 25_600
        if len(gzip.compress(path.read_bytes())) > limit:
            failures.append(f"{path.relative_to(ROOT)}: gzip size exceeds {limit} bytes")

    actual_presets = {path.name for path in PRESET_DIR.glob("*.json")}
    if actual_presets != set(PRESET_FILES):
        failures.append(
            f"public/presets: expected exactly {', '.join(PRESET_FILES)}"
        )
    presets = {}
    for filename in PRESET_FILES:
        path = PRESET_DIR / filename
        document = load_json(path, failures)
        if document is None:
            continue
        presets[path.stem] = document
        if len(gzip.compress(path.read_bytes())) > 15_360:
            failures.append(f"{path.relative_to(ROOT)}: gzip size exceeds 15360 bytes")
        required = {
            "plot",
            "crop",
            "soil",
            "resources",
            "hydraulics",
            "subsidy",
            "label_en",
            "label_hi",
            "locale",
            "preset_id",
        }
        missing = required - document.keys()
        if missing:
            failures.append(f"{path.relative_to(ROOT)}: missing keys {', '.join(sorted(missing))}")
        if "power_start_local" not in document.get("hydraulics", {}):
            failures.append(f"{path.relative_to(ROOT)}: hydraulics.power_start_local is required")

    catalog_doc = documents.get("catalog_and_rules.json", {})
    rules = catalog_doc.get("required_bom_rules")
    catalog_skus = {
        row.get("sku_id") for row in catalog_doc.get("catalog_prices", []) if isinstance(row, dict)
    }
    if isinstance(rules, dict):
        missing_skus = required_rule_skus(rules) - catalog_skus
        if missing_skus:
            failures.append(f"catalog_and_rules.json: missing required SKUs: {', '.join(sorted(missing_skus))}")

    locales = {
        locale: documents[f"i18n.{locale}.json"]
        for locale in ("en", "hi")
        if f"i18n.{locale}.json" in documents
    }
    if len(locales) == 2:
        validate_i18n(locales, failures)
    if "jalna_tomato_0_8ha" in presets:
        jalna = presets["jalna_tomato_0_8ha"]
        if jalna.get("hydraulics", {}).get("deficit_resolution") != "accept_deficit_irrigation":
            failures.append("jalna_tomato_0_8ha.json: deficit_resolution must accept deficit irrigation")
        docs_ready = jalna.get("subsidy", {}).get("docs_ready", {})
        if not docs_ready or not all(value is True for value in docs_ready.values()):
            failures.append("jalna_tomato_0_8ha.json: all docs_ready values must be true")

    if failures:
        for failure in failures:
            fail(failure)
        return 1
    print("Data files and presets passed validation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

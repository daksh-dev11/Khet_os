import hashlib
import json
from dataclasses import dataclass, fields
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import load_settings


@dataclass(frozen=True)
class DataBundle:
    crops: dict[str, dict[str, Any]]
    et0_climatology: dict[str, Any]
    district_soil_baseline: dict[str, Any]
    soil_rating_thresholds: dict[str, Any]
    kvk: dict[str, list[dict[str, Any]]]
    neighbours: dict[str, list[str]]
    state_centroids: list[dict[str, Any]]
    bigha_conversion: dict[str, Any]
    hc: dict[str, Any]
    pipe_inner_mm: dict[int, float]
    reuse_rules: dict[str, Any]
    required_bom_rules: dict[str, Any]
    catalog: dict[str, dict[str, Any]]
    pmksy_rates: dict[str, Any]
    pmksy_normative_costs: dict[str, dict[str, Any]]
    kusum_rules: dict[str, Any]
    i18n: dict[str, dict[str, Any]]
    data_version: str


DATA_FILES = (
    "crops.json",
    "kvk_directory.json",
    "catalog_and_rules.json",
    "i18n.en.json",
    "i18n.hi.json",
)


def load_bundle(data_dir: Path | None = None) -> DataBundle:
    directory = data_dir if data_dir is not None else load_settings().khet_data_dir
    raw_files = [(directory / name).read_bytes() for name in DATA_FILES]
    documents = [json.loads(raw.decode("utf-8")) for raw in raw_files]
    crops_doc, kvk_doc, catalog_doc, i18n_en, i18n_hi = documents
    digest = hashlib.sha256()
    for raw in raw_files:
        digest.update(raw)

    hydraulic_constants = catalog_doc["hydraulic_constants"]
    return DataBundle(
        crops={row["crop_id"]: row for row in crops_doc["crop_catalog"]},
        et0_climatology=crops_doc["et0_climatology"],
        district_soil_baseline=crops_doc["district_soil_baseline"],
        soil_rating_thresholds=crops_doc["soil_rating_thresholds"],
        kvk=kvk_doc["kvk"],
        neighbours=kvk_doc["neighbours"],
        state_centroids=kvk_doc["state_centroids"],
        bigha_conversion=kvk_doc["bigha_conversion"],
        hc=hydraulic_constants,
        pipe_inner_mm={
            int(size): float(inner_diameter)
            for size, inner_diameter in hydraulic_constants["pipe_inner_mm"].items()
        },
        reuse_rules=catalog_doc["reuse_rules"],
        required_bom_rules=catalog_doc["required_bom_rules"],
        catalog={row["sku_id"]: row for row in catalog_doc["catalog_prices"]},
        pmksy_rates=catalog_doc["pmksy_rates"],
        pmksy_normative_costs={
            row["method"]: row for row in catalog_doc["pmksy_normative_costs"]
        },
        kusum_rules=catalog_doc["kusum_rules"],
        i18n={"en": i18n_en, "hi": i18n_hi},
        data_version="sha256:" + digest.hexdigest(),
    )


@lru_cache(maxsize=1)
def get_bundle() -> DataBundle:
    return load_bundle()


def snapshot_hash(bundle: DataBundle) -> str:
    contents = {field.name: getattr(bundle, field.name) for field in fields(bundle)}
    encoded = json.dumps(contents, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

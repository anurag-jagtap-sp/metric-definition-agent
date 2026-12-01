"""The annotated house-schema template must carry every required field."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "doc" / "templates" / "metric_definition.template.yml"
REQUIRED_META = {"owner", "status", "domain", "formula_text", "sources"}
REQUIRED_SOURCE = {"url", "page_version", "quote"}

document = yaml.safe_load(TEMPLATE.read_text(encoding="utf-8"))


def test_semantic_models_are_described_and_keyed():
    for model in document["semantic_models"]:
        assert model["description"]
        assert model["model"].startswith("ref(")
        assert model["defaults"]["agg_time_dimension"]
        assert [e["type"] for e in model["entities"]].count("primary") == 1


def test_time_dimensions_state_calendar_or_fiscal():
    for model in document["semantic_models"]:
        for dimension in model["dimensions"]:
            if dimension["type"] == "time":
                assert any(word in dimension["description"] for word in ("calendar", "fiscal"))


def test_measures_are_described():
    for model in document["semantic_models"]:
        for measure in model["measures"]:
            assert measure["description"]
            assert measure["expr"]


def test_metrics_carry_required_meta():
    for metric in document["metrics"]:
        meta = metric["config"]["meta"]
        assert metric["description"]
        assert REQUIRED_META <= meta.keys()
        assert meta["status"] == "draft"
        for source in meta["sources"]:
            assert REQUIRED_SOURCE <= source.keys()

"""Rule-based formula detection on synthetic sentences (no Confluence content)."""

import pytest

from metric_agent.detect.rules import detect

# (text, expected kind, certain)
FORMULAS = [
    (
        "Net revenue is calculated as gross sales divided by units sold.",
        "calculation_sentence",
        True,
    ),
    ("Margin = (revenue - cost) / revenue", "equation", True),
    ("Total = first + second", "equation", True),
    ("Average deal size equals the sum of closed amounts.", "calculation_sentence", True),
    ("Discount is 12% of list price.", "calculation_sentence", True),
    ("Formula: (x - y) * 0.2", "equation", True),
    ("Revenue / headcount", "equation", False),
    ("| Net revenue | gross - returns |", "table_row", False),
]

NOT_FORMULAS = [
    "ACV = Annual Contract Value.",
    "Net revenue is reported monthly in the finance dashboard.",
    "Currently we don't have a formula.",
    "Owner: finance team (see the glossary).",
    "",
]


@pytest.mark.parametrize(("text", "kind", "certain"), FORMULAS)
def test_formula_is_detected(text, kind, certain):
    candidates = detect(text)

    assert len(candidates) == 1
    assert candidates[0].kind == kind
    assert candidates[0].certain is certain


@pytest.mark.parametrize("text", NOT_FORMULAS)
def test_mention_or_definition_is_not_detected(text):
    assert detect(text) == []


def test_each_formula_line_is_one_candidate_in_a_section():
    section = "Intro.\nTotal = first + second\nNothing here.\n- Discount is 5% of price."
    spans = [candidate.span for candidate in detect(section)]

    assert spans == ["Total = first + second", "Discount is 5% of price."]


def test_bold_and_escapes_are_removed_from_span():
    (candidate,) = detect(r"**Total** = first \* second")
    assert candidate.span == "Total = first * second"

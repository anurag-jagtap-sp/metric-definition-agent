"""Rule-based formula detection on markdown text.

Certain candidates have a stated calculation rule, an equation with an operator on the right, or
a formula label with operators. Uncertain candidates only have operators between terms (for
example "and/or" or "A / B"); the Gemini Flash classifier decides those later.
"""

import re
from dataclasses import dataclass
from typing import Literal

Kind = Literal["equation", "calculation_sentence", "table_row"]

# Stated calculation rules: "calculated as", "sum of", "divided by", "18% of", and similar.
CALCULATION_PHRASE = re.compile(
    r"\b(?:calculated|computed|derived|determined)\s+(?:as|by|from)\b"
    r"|\bsum of\b|\bdivided by\b|\bmultiplied by\b|\broll[- ]?up of\b|\bratio of\b"
    r"|\d(?:\.\d+)?\s*%\s*of\b|\bpercent(?:age)?\s+of\b",
    re.IGNORECASE,
)
EQUALS = re.compile(r"==?")
# Operators or grouping on the right of "=", e.g. "A = B / C" or "A = (B - C)".
OPERATOR_RIGHT_OF_EQUALS = re.compile(r"[+*/%(]|\s-\s|\bIF\(")
# Operators between two terms, e.g. "A / B", "(X) * 0.2", "A + B". Also matches "and/or".
OPERATOR_BETWEEN_TERMS = re.compile(r"(?:\w|\))\s*[+*/]\s*[\w(.]|\s-\s")
FORMULA_LABEL = re.compile(r"\bformula\s*:", re.IGNORECASE)
BULLET = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")


@dataclass(frozen=True)
class Candidate:
    span: str
    kind: Kind
    certain: bool


def detect(markdown: str) -> list[Candidate]:
    """One candidate per line that states a formula or calculation rule."""
    candidates = []
    for raw in markdown.splitlines():
        if candidate := _detect_line(_clean(raw)):
            candidates.append(candidate)
    return candidates


def _detect_line(line: str) -> Candidate | None:
    is_table = line.lstrip().startswith("|")
    span = _table_span(line) if is_table else BULLET.sub("", line).strip()
    if not span:
        return None

    phrase = CALCULATION_PHRASE.search(span)
    equation = _is_equation(span)
    operators = OPERATOR_BETWEEN_TERMS.search(span)
    labelled = FORMULA_LABEL.search(span) and operators
    if not (phrase or equation or operators):
        return None

    kind: Kind
    if is_table:
        kind = "table_row"
    elif phrase:
        kind = "calculation_sentence"
    else:
        kind = "equation"
    return Candidate(span=span, kind=kind, certain=bool(phrase or equation or labelled))


def _is_equation(span: str) -> bool:
    match = EQUALS.search(span)
    return bool(match and OPERATOR_RIGHT_OF_EQUALS.search(span[match.end() :]))


def _table_span(line: str) -> str:
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return " | ".join(cell for cell in cells if cell)


def _clean(line: str) -> str:
    """Drop bold markers and markdown escapes, so the span matches the rendered text."""
    return re.sub(r"\\(.)", r"\1", line.replace("**", ""))

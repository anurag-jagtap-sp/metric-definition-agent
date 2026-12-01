"""Phase 1 exit check on the Phase 0 formula examples.

The rules must flag every formula example and no mention-only example. The real examples are in
the gitignored formula_examples.local.yaml, so this test is skipped where that file is absent.
"""

from pathlib import Path

import pytest
import yaml

from metric_agent.detect.rules import detect

LOCAL = Path(__file__).resolve().parents[1] / "fixtures" / "formula_examples.local.yaml"


@pytest.mark.skipif(not LOCAL.exists(), reason="formula_examples.local.yaml not present")
def test_rules_flag_every_formula_example_and_no_mention():
    examples = yaml.safe_load(LOCAL.read_text(encoding="utf-8"))["examples"]
    misses = []
    for example in examples:
        candidates = detect(example["text"])
        if example["expected_formula"]:
            if not any(example["text"] in candidate.span for candidate in candidates):
                misses.append(example["id"])
        elif candidates:
            misses.append(example["id"])

    assert misses == [], f"examples the rules get wrong: {misses}"

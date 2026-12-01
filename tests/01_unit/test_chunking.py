from metric_agent.ingest.chunking import split_sections

PAGE = """Intro text.

# Finance KPIs
Overview.

## ARR
### Definition
ARR is the annualised value.

## Churn
Churn rate text.
"""


def test_sections_keep_heading_path_from_page_title():
    sections = split_sections(PAGE, title="Glossary")

    assert [(s.section_path, s.text) for s in sections] == [
        ("Glossary", "Intro text."),
        ("Glossary > Finance KPIs", "Overview."),
        ("Glossary > Finance KPIs > ARR > Definition", "ARR is the annualised value."),
        ("Glossary > Finance KPIs > Churn", "Churn rate text."),
    ]


def test_headings_without_text_are_skipped():
    sections = split_sections("# Only heading\n## Empty\n", title="Page")
    assert sections == []


def test_sibling_heading_replaces_previous_sibling_in_path():
    sections = split_sections("## A\nfirst\n## B\nsecond\n", title="Page")
    assert [s.section_path for s in sections] == ["Page > A", "Page > B"]

"""Heading-aware splitting of markdown pages into sections that keep their heading path."""

import re
from dataclasses import dataclass

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


@dataclass(frozen=True)
class Section:
    section_path: str
    text: str


def split_sections(markdown: str, title: str) -> list[Section]:
    """Split on headings. Paths start at the page title and join headings with ' > '.

    Sections with no text under their heading are dropped.
    """
    headings: list[tuple[int, str]] = [(0, title)]
    sections: list[Section] = []
    lines: list[str] = []
    path = title
    for line in markdown.splitlines():
        match = HEADING.match(line)
        if not match:
            lines.append(line)
            continue
        _append(sections, path, lines)
        lines = []
        level = len(match.group(1))
        while headings[-1][0] >= level:
            headings.pop()
        headings.append((level, match.group(2)))
        path = " > ".join(text for _, text in headings)
    _append(sections, path, lines)
    return sections


def _append(sections: list[Section], path: str, lines: list[str]) -> None:
    text = "\n".join(lines).strip()
    if text:
        sections.append(Section(section_path=path, text=text))

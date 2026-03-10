from __future__ import annotations

from collections import OrderedDict
from typing import List, Tuple

from .mapping_store import MappingEntry
from .ner import Entity, NaiveHeuristicNER


def build_placeholder(prefix: str, index: int, suffix: str) -> str:
    return f"{prefix}{index:03d}{suffix}"


def deidentify_text(
    text: str,
    ner: NaiveHeuristicNER,
    person_prefix: str = "@@P",
    org_prefix: str = "@@O",
    suffix: str = "@@",
) -> Tuple[str, List[MappingEntry]]:
    entities: List[Entity] = ner.recognize(text)

    # stable mapping within request
    person_map: "OrderedDict[str, str]" = OrderedDict()
    org_map: "OrderedDict[str, str]" = OrderedDict()

    # allocate placeholders by first appearance order
    for e in entities:
        if e.entity_type == "PERSON":
            if e.text not in person_map:
                person_map[e.text] = build_placeholder(person_prefix, len(person_map) + 1, suffix)
        elif e.entity_type == "ORG":
            if e.text not in org_map:
                org_map[e.text] = build_placeholder(org_prefix, len(org_map) + 1, suffix)

    # replace using span-based to avoid overlapping issues
    # Build list of (start,end,repl) for recognized entities by longest first at same start
    spans: List[Tuple[int, int, str, str]] = []
    for e in entities:
        repl = person_map.get(e.text) if e.entity_type == "PERSON" else org_map.get(e.text)
        if repl:
            spans.append((e.start, e.end, repl, e.entity_type))

    spans.sort(key=lambda x: (x[0], -(x[1] - x[0])))

    out = []
    cur = 0
    used = []
    for s, e, repl, et in spans:
        if s < cur:
            continue
        out.append(text[cur:s])
        out.append(repl)
        used.append((repl, text[s:e], et))
        cur = e
    out.append(text[cur:])

    mapping = [MappingEntry(placeholder=p, original=o, entity_type=et) for p, o, et in used]
    # de-dup mapping by placeholder
    seen = set()
    mapping2 = []
    for m in mapping:
        if m.placeholder in seen:
            continue
        seen.add(m.placeholder)
        mapping2.append(m)

    return "".join(out), mapping2


def reidentify_text(text: str, mapping: List[MappingEntry]) -> str:
    # replace placeholders with originals; safe because placeholders are disjoint tokens
    # replace longer placeholders first (though they are same length)
    for m in sorted(mapping, key=lambda x: len(x.placeholder), reverse=True):
        text = text.replace(m.placeholder, m.original)
    return text

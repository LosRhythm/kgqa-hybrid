# -*- coding: utf-8 -*-
"""Data structures for MetaQA-style knowledge graphs and questions."""
from __future__ import annotations
from dataclasses import dataclass
import collections
import json
import os
import re
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .features import strip_entity

_ENTITY_RE = re.compile(r"\[(.+?)\]")


@dataclass
class Question:
    text: str
    template: str
    topic: str
    answers: Set[str]
    intent: Optional[Tuple[Tuple[str, int], ...]] = None


def template_of(question: str) -> str:
    return _ENTITY_RE.sub("[X]", question).strip().lower()


def load_qa(path: str) -> List[Question]:
    rows: List[Question] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if "\t" not in line:
                continue
            q, ans = line.split("\t", 1)
            m = _ENTITY_RE.search(q)
            if not m:
                continue
            rows.append(
                Question(
                    text=q,
                    template=template_of(q),
                    topic=m.group(1),
                    answers=set(ans.split("|")) if ans else set(),
                )
            )
    return rows


def load_kb(path: str):
    """Return adjacency list, triples and basic statistics.

    Each adjacency item is (relation, direction, neighbour), where direction
    is +1 when following the stored head->tail edge and -1 when traversing it
    backwards.  The KG is treated as an undirected graph during path search.
    """
    adj: Dict[str, List[Tuple[str, int, str]]] = collections.defaultdict(list)
    triples = []
    relations = collections.Counter()
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or "|" not in line:
                continue
            parts = line.split("|")
            if len(parts) != 3:
                continue
            h, r, t = parts
            triples.append((h, r, t))
            relations[r] += 1
            adj[h].append((r, 1, t))
            adj[t].append((r, -1, h))
    stats = {
        "entities": len(adj),
        "triples": len(triples),
        "relations": len(relations),
        "relation_counts": dict(relations),
    }
    return adj, triples, stats


def load_intent_labels(path: str):
    """Load template -> relation sequence mapping.

    Returns (template2intent, intents, intent2id).
    """
    raw = json.load(open(path, encoding="utf-8"))
    template2intent = {
        k: tuple((r, int(d)) for r, d in v["label"]) for k, v in raw.items()
    }
    intents = sorted(set(template2intent.values()))
    intent2id = {intent: i for i, intent in enumerate(intents)}
    return template2intent, intents, intent2id


def attach_intents(rows: Iterable[Question], template2intent) -> List[Question]:
    out = []
    for row in rows:
        if row.template not in template2intent:
            continue
        row.intent = template2intent[row.template]
        out.append(row)
    return out


def sample_k_per_intent(rows: Sequence[Question], k: int, seed: int = 1):
    """Balanced few-shot sample: k questions for every relation intent."""
    import random

    rng = random.Random(seed)
    by = collections.defaultdict(list)
    for row in rows:
        by[row.intent].append(row)
    out: List[Question] = []
    for intent in sorted(by):
        out.extend(rng.sample(by[intent], min(k, len(by[intent]))))
    rng.shuffle(out)
    return out


def find_entity(question: str, entities: Iterable[str]) -> Optional[str]:
    """Find the longest KG entity mentioned in a natural-language question."""
    q = question.lower()
    best = None
    best_len = 0
    for entity in entities:
        e = entity.lower()
        if len(e) <= 1:
            continue
        if e in q and len(e) > best_len:
            best = entity
            best_len = len(e)
    return best

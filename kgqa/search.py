# -*- coding: utf-8 -*-
"""Semantic-guided best-first path search over a knowledge graph."""
from __future__ import annotations
from dataclasses import dataclass
import heapq
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np


@dataclass
class SearchHit:
    answer: str
    score: float
    intent: Tuple[Tuple[str, int], ...]
    path: Tuple[Tuple[str, str, int, str], ...]


class PathSearcher:
    """Best-first search guided by the intent posterior.

    The search follows the prefix tree of relation intents.  A state is
    (entity, relation-prefix, path); its priority is the summed posterior of
    all intents that extend the prefix.  At depth H the state emits an answer
    with the posterior of the full intent as score.  A budget caps the number
    of expanded states, which makes the search usable on large KGs.
    """

    def __init__(self, adj, intents):
        self.adj = adj
        self.intents = [tuple((r, int(d)) for r, d in intent) for intent in intents]

    def _prefix_probs(self, probs, top_ids):
        prefix_prob = {}
        for cid in top_ids:
            intent = self.intents[cid]
            p = float(probs[cid])
            if p <= 0:
                continue
            for length in range(1, len(intent) + 1):
                prefix = intent[:length]
                prefix_prob[prefix] = prefix_prob.get(prefix, 0.0) + p
        return prefix_prob

    def execute_intent(self, topic: str, intent):
        """Enumerate all paths of one relation intent, grouped by answer."""
        results = {}

        def dfs(entity, index, path_edges):
            if index == len(intent):
                if entity != topic:
                    results.setdefault(entity, path_edges)
                return
            relation, direction = intent[index]
            for r, d, nxt in self.adj.get(entity, ()):
                if r == relation and d == direction:
                    dfs(nxt, index + 1, path_edges + ((entity, r, d, nxt),))

        dfs(topic, 0, ())
        return results

    def best_first_search(self, topic: str, probs, top_k: int = 3, max_expansions: int = 2000):
        self.last_expansions = 0
        probs = np.asarray(probs, dtype=float)
        top_ids = [int(i) for i in np.argsort(-probs)[:top_k] if probs[i] > 1e-9]
        if not top_ids:
            return []
        prefix_prob = self._prefix_probs(probs, top_ids)
        max_hop = len(self.intents[top_ids[0]])
        if any(len(self.intents[i]) != max_hop for i in top_ids):
            max_hop = max(len(self.intents[i]) for i in top_ids)

        heap = []
        counter = 0
        # priority: larger prefix probability first
        heapq.heappush(heap, (-1.0, counter, topic, (), (), ()))
        seen = {(topic, ())}
        hits: Dict[str, SearchHit] = {}
        expansions = 0
        while heap and expansions < max_expansions:
            neg_p, _, entity, prefix, path_edges, _ = heapq.heappop(heap)
            expansions += 1
            depth = len(prefix)
            if depth == max_hop:
                # only full intents that are actually present
                intent = prefix
                if intent in self.intents and len(intent) == max_hop and entity != topic:
                    score = -neg_p
                    hit = SearchHit(answer=entity, score=score, intent=intent, path=path_edges)
                    old = hits.get(entity)
                    if old is None or hit.score > old.score:
                        hits[entity] = hit
                continue
            for r, d, nxt in self.adj.get(entity, ()):
                new_prefix = prefix + ((r, d),)
                if new_prefix not in prefix_prob:
                    continue
                key = (nxt, new_prefix)
                if key in seen:
                    continue
                seen.add(key)
                score = prefix_prob[new_prefix]
                counter += 1
                heapq.heappush(
                    heap,
                    (-score, counter, nxt, new_prefix, path_edges + ((entity, r, d, nxt),), ()),
                )
        self.last_expansions = expansions
        return sorted(hits.values(), key=lambda h: (-h.score, h.answer))

    def find_answer_paths(self, topic: str, intent):
        """Return category-level answer paths for display."""
        found = self.execute_intent(topic, intent)
        return [
            {"answer": answer, "path": list(edges)}
            for answer, edges in found.items()
        ]

    @staticmethod
    def path_to_json(path):
        out = []
        for head, relation, direction, tail in path:
            out.append(
                {
                    "head": head,
                    "relation": relation,
                    "direction": "forward" if direction == 1 else "backward",
                    "tail": tail,
                }
            )
        return out

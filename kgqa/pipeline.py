# -*- coding: utf-8 -*-
"""End-to-end question answering pipeline."""
from __future__ import annotations
import json
import re
import time
from typing import Dict, List, Optional

import numpy as np

from .data import find_entity, load_kb
from .models import fuse_proba, load_models
from .search import PathSearcher

_ENTITY_RE = re.compile(r"\[(.+?)\]")


def intent_to_text(intent) -> str:
    parts = []
    for relation, direction in intent:
        parts.append(relation + ("（逆向）" if direction == -1 else ""))
    return " → ".join(parts)


class HybridQA:
    def __init__(self, kb_path: str, model_path: str, confidence_threshold: float = 0.5):
        self.adj, self.triples, self.kb_stats = load_kb(kb_path)
        self.nb, self.retriever, self.weights, self.intents, self.meta = load_models(model_path)
        self.prior = np.exp(self.nb.logprior)
        self.prior = self.prior / self.prior.sum()
        self.searcher = PathSearcher(self.adj, self.intents)
        self.entities = list(self.adj.keys())
        self.confidence_threshold = confidence_threshold

    def link_entity(self, question: str) -> Optional[str]:
        m = _ENTITY_RE.search(question)
        if m:
            return m.group(1)
        return find_entity(question, self.entities)

    def predict(self, question: str):
        p_nb = self.nb.predict_proba(question)
        p_ret = self.retriever.predict_proba(question)
        p = fuse_proba(p_nb, p_ret, self.prior, self.weights)
        return p, p_nb, p_ret

    def query(self, question: str, top_k: int = 3, limit: int = 8):
        t0 = time.perf_counter()
        entity = self.link_entity(question)
        if not entity or entity not in self.adj:
            return {
                "ok": False,
                "error": "未能在知识图谱中识别主题实体，请在问题中用 [实体名] 标出，或检查实体是否存在于图谱中。",
                "question": question,
                "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
            }
        p, p_nb, p_ret = self.predict(question)
        hits = self.searcher.best_first_search(entity, p, top_k=top_k)
        top_intent_id = int(np.argmax(p))
        confidence = float(p[top_intent_id])
        alternatives = []
        for i in np.argsort(-p)[:top_k]:
            alternatives.append(
                {
                    "intent": intent_to_text(self.intents[int(i)]),
                    "probability": round(float(p[int(i)]), 4),
                }
            )
        answer_hits = []
        for hit in hits[:limit]:
            answer_hits.append(
                {
                    "answer": hit.answer,
                    "score": round(float(hit.score), 4),
                    "intent": intent_to_text(hit.intent),
                    "path": PathSearcher.path_to_json(hit.path),
                }
            )
        return {
            "ok": True,
            "question": question,
            "entity": entity,
            "answer": answer_hits[0]["answer"] if answer_hits else None,
            "answers": answer_hits,
            "confidence": round(confidence, 4),
            "confidence_threshold": self.confidence_threshold,
            "abstained": confidence < self.confidence_threshold,
            "alternatives": alternatives,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
            "kb_stats": self.kb_stats,
            "model_meta": self.meta,
        }

    def query_json(self, question: str, **kwargs) -> str:
        return json.dumps(self.query(question, **kwargs), ensure_ascii=False)

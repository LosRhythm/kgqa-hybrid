# -*- coding: utf-8 -*-
"""Intent classifier, contrastive retriever, fusion and genetic calibration."""
from __future__ import annotations
import collections
import json
import math
from typing import Dict, List, Sequence

import numpy as np

from .data import Question
from .features import FEATURE_FUNCTIONS


# ---------------------------------------------------------------------------
# Naive Bayes intent classifier
# ---------------------------------------------------------------------------
class NaiveBayesIntent:
    def __init__(self, feature_fn="char", alpha=1.0):
        self.feature_fn = feature_fn
        self.alpha = alpha
        self.vocab = {}
        self.logp = None
        self.logprior = None
        self.intents = []
        self.intent2id = {}
        self.feature = FEATURE_FUNCTIONS[feature_fn]

    def fit(self, rows: Sequence[Question], intents):
        self.intents = [tuple((r, int(d)) for r, d in intent) for intent in intents]
        self.intent2id = {intent: i for i, intent in enumerate(self.intents)}
        C = len(self.intents)
        self.vocab = {}
        per_class = [collections.Counter() for _ in range(C)]
        cls_count = np.zeros(C)
        totals = np.zeros(C)
        for row in rows:
            y = self.intent2id[row.intent]
            cls_count[y] += 1
            for feature in self.feature(row.text):
                j = self.vocab.get(feature)
                if j is None:
                    j = len(self.vocab)
                    self.vocab[feature] = j
                per_class[y][j] += 1
                totals[y] += 1
        V = len(self.vocab)
        self.logp = np.zeros((C, V))
        for y in range(C):
            denom = totals[y] + self.alpha * V
            self.logp[y, :] = math.log(self.alpha) - math.log(denom)
            for j, count in per_class[y].items():
                self.logp[y, j] = math.log(count + self.alpha) - math.log(denom)
        self.logprior = np.log((cls_count + 1) / (cls_count.sum() + C))
        return self

    def predict_proba(self, question: str):
        scores = self.logprior.copy()
        for feature in self.feature(question):
            j = self.vocab.get(feature)
            if j is not None:
                scores += self.logp[:, j]
        scores -= scores.max()
        p = np.exp(scores)
        return p / p.sum()

    def to_dict(self):
        return {
            "type": "naive_bayes_intent",
            "feature_fn": self.feature_fn,
            "alpha": self.alpha,
            "vocab": self.vocab,
            "logp": self.logp.tolist(),
            "logprior": self.logprior.tolist(),
            "intents": [[list(x) for x in intent] for intent in self.intents],
        }

    @classmethod
    def from_dict(cls, d):
        obj = cls(feature_fn=d["feature_fn"], alpha=d.get("alpha", 1.0))
        obj.vocab = d["vocab"]
        obj.logp = np.asarray(d["logp"], dtype=float)
        obj.logprior = np.asarray(d["logprior"], dtype=float)
        obj.intents = [tuple((r, int(direction)) for r, direction in intent) for intent in d["intents"]]
        obj.intent2id = {intent: i for i, intent in enumerate(obj.intents)}
        return obj


# ---------------------------------------------------------------------------
# TF-IDF contrastive retriever over question templates
# ---------------------------------------------------------------------------
class ContrastiveRetriever:
    def __init__(self, lam=0.5, tau=10.0, topm=1, feature_fn="word"):
        self.lam = lam
        self.tau = tau
        self.topm = topm
        self.feature_fn = feature_fn
        self.feature = FEATURE_FUNCTIONS[feature_fn]
        self.templates = []
        self.n_classes = 0
        self.labels = np.array([], dtype=int)
        self.vocab = {}
        self.idf = np.array([])
        self.matrix = None

    def fit(self, rows: Sequence[Question], intents):
        self.n_classes = len(intents)
        intent2id = {tuple((r, int(d)) for r, d in intent): i for i, intent in enumerate(intents)}
        by_template = collections.defaultdict(list)
        for row in rows:
            by_template[row.template].append(intent2id[row.intent])
        self.templates = sorted(by_template)
        self.labels = np.array(
            [collections.Counter(by_template[t]).most_common(1)[0][0] for t in self.templates],
            dtype=int,
        )
        df = collections.Counter()
        for template in self.templates:
            for feature in set(self.feature(template)):
                df[feature] += 1
        self.vocab = {feature: i for i, feature in enumerate(sorted(df))}
        self.idf = np.array(
            [math.log((len(self.templates) + 1) / (df[f] + 1)) + 1 for f in sorted(df)],
            dtype=float,
        )
        self.matrix = np.vstack([self._vector(t) for t in self.templates])
        return self

    def _vector(self, question: str):
        v = np.zeros(len(self.vocab))
        for feature in self.feature(question):
            j = self.vocab.get(feature)
            if j is not None:
                v[j] += 1
        v = np.log1p(v) * self.idf
        norm = np.linalg.norm(v)
        return v / norm if norm > 0 else v

    def predict_proba(self, question: str):
        v = self._vector(question)
        sims = self.matrix @ v
        scores = np.full(self.n_classes, -1e9)
        for c in range(self.n_classes):
            pos = sims[self.labels == c]
            other = sims[self.labels != c]
            if len(pos) == 0:
                continue
            sp = np.sort(pos)[-self.topm:].mean()
            sn = other.max() if len(other) else 0.0
            scores[c] = sp - self.lam * sn
        scores -= scores.max()
        p = np.exp(self.tau * scores)
        return p / p.sum()

    def to_dict(self):
        return {
            "type": "contrastive_retriever",
            "lam": self.lam,
            "tau": self.tau,
            "topm": self.topm,
            "feature_fn": self.feature_fn,
            "templates": self.templates,
            "n_classes": self.n_classes,
            "labels": self.labels.tolist(),
            "vocab": self.vocab,
            "idf": self.idf.tolist(),
            "matrix": self.matrix.tolist(),
        }

    @classmethod
    def from_dict(cls, d):
        obj = cls(lam=d["lam"], tau=d["tau"], topm=d["topm"], feature_fn=d["feature_fn"])
        obj.templates = d["templates"]
        obj.n_classes = int(d.get("n_classes", len(set(d["labels"]))))
        obj.labels = np.asarray(d["labels"], dtype=int)
        obj.vocab = d["vocab"]
        obj.idf = np.asarray(d["idf"], dtype=float)
        obj.matrix = np.asarray(d["matrix"], dtype=float)
        return obj


# ---------------------------------------------------------------------------
# Fusion and genetic calibration
# ---------------------------------------------------------------------------
def softmax(x):
    x = x - x.max()
    p = np.exp(x)
    return p / p.sum()


def fuse_proba(p_nb, p_ret, prior, weights):
    eps = 1e-12
    logits = (
        weights[0] * np.log(p_nb + eps)
        + weights[1] * np.log(p_ret + eps)
        + weights[2] * np.log(prior + eps)
    )
    logits -= logits.max()
    p = np.exp(logits)
    return p / p.sum()


def fuse_batch(p_nb, p_ret, prior, weights):
    eps = 1e-12
    logits = (
        weights[0] * np.log(p_nb + eps)
        + weights[1] * np.log(p_ret + eps)
        + weights[2] * np.log(prior + eps)
    )
    logits -= logits.max(axis=1, keepdims=True)
    p = np.exp(logits)
    return p / p.sum(axis=1, keepdims=True)


def accuracy_from_probs(p, y):
    return float(np.mean(np.argmax(p, axis=1) == np.asarray(y)))


def ga_calibrate(
    p_nb_cal,
    p_ret_cal,
    prior,
    y_cal,
    seed=1,
    pop_size=24,
    generations=30,
    bounds=(0.0, 2.0),
):
    """Search fusion weights on a small calibration set.

    Genome = (w_nb, w_ret, w_prior).  Fitness is intent accuracy on the
    calibration set.  The implementation uses elitism, tournament selection,
    BLX-alpha crossover and Gaussian mutation.
    """
    p_nb_cal = np.asarray(p_nb_cal, dtype=float)
    p_ret_cal = np.asarray(p_ret_cal, dtype=float)
    y_cal = np.asarray(y_cal, dtype=int)
    prior = np.asarray(prior, dtype=float)
    rng = np.random.default_rng(seed)
    lo, hi = bounds

    def fitness(w):
        p = fuse_batch(p_nb_cal, p_ret_cal, prior, w)
        return accuracy_from_probs(p, y_cal)

    pop = rng.uniform(lo, hi, size=(pop_size, 3))
    seeds = np.array(
        [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [1.0, 1.0, 0.0], [0.5, 0.5, 0.25]],
        dtype=float,
    )
    pop[: len(seeds)] = seeds
    fits = np.array([fitness(w) for w in pop])
    for _ in range(generations):
        order = np.argsort(-fits)
        new_pop = [pop[i].copy() for i in order[:4]]
        while len(new_pop) < pop_size:
            i, j = rng.integers(pop_size, size=2)
            parent = pop[i] if fits[i] >= fits[j] else pop[j]
            other = pop[j] if fits[i] >= fits[j] else pop[i]
            alpha = rng.uniform(0, 1)
            child = alpha * parent + (1 - alpha) * other
            if rng.random() < 0.5:
                child = child + rng.normal(0, 0.15, size=3)
            child = np.clip(child, lo, hi)
            new_pop.append(child)
        pop = np.array(new_pop)
        fits = np.array([fitness(w) for w in pop])
    best_index = int(np.argmax(fits))
    return pop[best_index].copy(), float(fits[best_index])


def save_models(path: str, nb, retriever, weights, intents, meta=None):
    payload = {
        "format": "kgqa-hybrid-v1",
        "intents": [[list(x) for x in intent] for intent in intents],
        "fusion_weights": [float(x) for x in weights],
        "naive_bayes": nb.to_dict(),
        "retriever": retriever.to_dict(),
        "meta": meta or {},
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)


def load_models(path: str):
    payload = json.load(open(path, encoding="utf-8"))
    nb = NaiveBayesIntent.from_dict(payload["naive_bayes"])
    retriever = ContrastiveRetriever.from_dict(payload["retriever"])
    weights = np.asarray(payload["fusion_weights"], dtype=float)
    return nb, retriever, weights, payload.get("intents", []), payload.get("meta", {})

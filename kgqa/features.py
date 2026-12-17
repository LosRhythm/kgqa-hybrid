# -*- coding: utf-8 -*-
"""Question normalization and lexical features used by the intent models."""
import re

_ENTITY_RE = re.compile(r"\[(.+?)\]")
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def strip_entity(question: str) -> str:
    """Replace the marked topic entity with a placeholder and lowercase."""
    return _ENTITY_RE.sub("[x]", question).strip().lower()


def tokenize(question: str):
    return _TOKEN_RE.findall(strip_entity(question))


def word_features(question: str):
    toks = tokenize(question)
    feats = ["u:" + w for w in toks]
    feats += ["b:" + a + "_" + b for a, b in zip(toks, toks[1:])]
    return feats


def char_features(question: str):
    """Word unigrams/bigrams plus character 3-5 grams of every word.

    The character features make rare morphological variants (director /
    directed / directors) share statistics when only a few templates are seen.
    """
    toks = tokenize(question)
    feats = ["u:" + w for w in toks]
    feats += ["b:" + a + "_" + b for a, b in zip(toks, toks[1:])]
    for w in toks:
        padded = "^" + w + "$"
        for n in (3, 4, 5):
            for i in range(len(padded) - n + 1):
                feats.append("c%d:" % n + padded[i:i + n])
    return feats


FEATURE_FUNCTIONS = {
    "word": word_features,
    "char": char_features,
}

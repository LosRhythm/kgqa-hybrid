# -*- coding: utf-8 -*-
"""Infer a relation-sequence intent for every question template.

This is distant supervision: for each template we sample questions from the
training split, enumerate 2-hop paths from the topic entity to the gold
answers, and keep the relation sequence with the highest answer-set F1.
In MetaQA this recovers the 21 question types defined by the benchmark.
"""
import argparse
import collections
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kgqa.data import load_kb, load_qa, template_of  # noqa: E402


def f1(pred, gold):
    if not pred:
        return 0.0
    inter = len(pred & gold)
    if inter == 0:
        return 0.0
    p = inter / len(pred)
    r = inter / len(gold)
    return 2 * p * r / (p + r)


def answer_sets_2hop(adj, topic):
    out = collections.defaultdict(set)
    for r1, d1, e in adj.get(topic, []):
        for r2, d2, x in adj.get(e, []):
            if x != topic:
                out[((r1, d1), (r2, d2))].add(x)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--out", default="data/labels_2hop.json")
    ap.add_argument("--samples", type=int, default=20)
    args = ap.parse_args()

    adj, _, _ = load_kb(os.path.join(args.data_dir, "kb.txt"))
    rows = load_qa(os.path.join(args.data_dir, "qa_train_2hop.txt"))
    random.seed(42)
    by_template = collections.defaultdict(list)
    for row in rows:
        by_template[row.template].append(row)

    result = {}
    for template, items in sorted(by_template.items()):
        sample = random.sample(items, min(args.samples, len(items)))
        scores = collections.defaultdict(float)
        for row in sample:
            labels = answer_sets_2hop(adj, row.topic)
            for label, pred in labels.items():
                pred = set(pred)
                pred.discard(row.topic)
                s = f1(pred, row.answers)
                if s:
                    scores[label] += s
        if not scores:
            continue
        best_label, total = max(scores.items(), key=lambda kv: kv[1])
        result[template] = {
            "label": [[r, int(d)] for r, d in best_label],
            "score": round(total / len(sample), 4),
            "examples": len(items),
        }

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    intents = collections.Counter(tuple(tuple(x) for x in v["label"]) for v in result.values())
    print("templates:", len(result), "intents:", len(intents))
    for intent, count in intents.most_common():
        print(count, intent)


if __name__ == "__main__":
    main()

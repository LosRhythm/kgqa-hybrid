# -*- coding: utf-8 -*-
"""Answer-level evaluation, search budget and confidence analysis."""
import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kgqa.data import attach_intents, load_intent_labels, load_qa  # noqa: E402
from kgqa.models import fuse_proba, load_models  # noqa: E402
from kgqa.search import PathSearcher  # noqa: E402
from kgqa.data import load_kb  # noqa: E402


def f1_set(pred, gold):
    if not pred:
        return 0.0
    inter = len(pred & gold)
    if inter == 0:
        return 0.0
    p = inter / len(pred)
    r = inter / len(gold)
    return 2 * p * r / (p + r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--labels", default="data/labels_2hop.json")
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", default="artifacts/eval_answers.json")
    ap.add_argument("--budgets", default="1,3,5")
    ap.add_argument("--max-expansions", type=int, default=5000)
    ap.add_argument("--error-limit", type=int, default=12)
    args = ap.parse_args()

    template2intent, intents, intent2id = load_intent_labels(args.labels)
    test = attach_intents(load_qa(os.path.join(args.data_dir, "qa_test_2hop.txt")), template2intent)
    adj, _, _ = load_kb(os.path.join(args.data_dir, "kb.txt"))
    nb, retriever, weights, model_intents, meta = load_models(args.model)
    prior = np.exp(nb.logprior)
    prior = prior / prior.sum()
    searcher = PathSearcher(adj, intents)
    budgets = [int(x) for x in args.budgets.split(",")]

    n = len(test)
    intent_ok = 0
    hit1 = 0
    f1s = []
    exact = 0
    errors = []
    budget_stats = {b: {"intent_recall": 0, "answer_recall": 0.0, "f1": 0.0, "candidates": 0.0, "expansions": 0.0} for b in budgets}
    conf_rows = []
    t0 = time.perf_counter()
    for idx, row in enumerate(test):
        y_true = intent2id[row.intent]
        p = fuse_proba(nb.predict_proba(row.text), retriever.predict_proba(row.text), prior, weights)
        top_id = int(np.argmax(p))
        correct = top_id == y_true
        intent_ok += int(correct)
        top_intent = intents[top_id]
        top_answers = set(searcher.execute_intent(row.topic, top_intent).keys())
        f1s.append(f1_set(top_answers, row.answers))
        exact += int(top_answers == row.answers)
        hits1 = searcher.best_first_search(row.topic, p, top_k=1, max_expansions=args.max_expansions)
        if hits1 and hits1[0].answer in row.answers:
            hit1 += 1
        if not correct and len(errors) < args.error_limit:
            errors.append(
                {
                    "question": row.text,
                    "gold_intent": " -> ".join("%s(%+d)" % (r, d) for r, d in row.intent),
                    "pred_intent": " -> ".join("%s(%+d)" % (r, d) for r, d in top_intent),
                    "p_true": round(float(p[y_true]), 4),
                    "p_pred": round(float(p[top_id]), 4),
                    "gold": sorted(row.answers)[:6],
                    "pred": sorted(top_answers)[:6],
                }
            )
        for b in budgets:
            hits = searcher.best_first_search(row.topic, p, top_k=b, max_expansions=args.max_expansions)
            pred = {h.answer for h in hits}
            top_b = set(np.argsort(-p)[:b].tolist())
            budget_stats[b]["intent_recall"] += int(y_true in top_b)
            budget_stats[b]["answer_recall"] += (len(pred & row.answers) / len(row.answers)) if row.answers else 0.0
            budget_stats[b]["f1"] += f1_set(pred, row.answers)
            budget_stats[b]["candidates"] += len(pred)
            budget_stats[b]["expansions"] += searcher.last_expansions
        conf_rows.append((float(p[top_id]), correct))
        if (idx + 1) % 2000 == 0:
            print("processed", idx + 1, "elapsed", round(time.perf_counter() - t0, 1), flush=True)

    result = {
        "model": os.path.basename(args.model),
        "examples": n,
        "intent_accuracy": round(intent_ok / n, 4),
        "answer_hit1": round(hit1 / n, 4),
        "answer_f1": round(float(np.mean(f1s)), 4),
        "answer_exact": round(exact / n, 4),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "budgets": {},
        "confidence": {},
        "errors": errors,
        "meta": meta,
    }
    for b, s in budget_stats.items():
        result["budgets"][str(b)] = {
            "intent_recall": round(s["intent_recall"] / n, 4),
            "answer_recall": round(s["answer_recall"] / n, 4),
            "f1_union": round(s["f1"] / n, 4),
            "avg_candidates": round(s["candidates"] / n, 2),
            "avg_expansions": round(s["expansions"] / n, 2),
        }
    for threshold in [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]:
        answered = [c for conf, c in conf_rows if conf >= threshold]
        result["confidence"][str(threshold)] = {
            "coverage": round(len(answered) / n, 4),
            "accuracy_on_answered": round(sum(answered) / len(answered), 4) if answered else None,
            "correct_answered": len(answered),
        }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in result.items() if k not in ("errors", "meta")}, ensure_ascii=False, indent=1))
    print("errors:")
    for e in errors[:6]:
        print(e)


if __name__ == "__main__":
    main()

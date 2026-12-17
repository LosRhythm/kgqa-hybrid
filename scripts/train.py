# -*- coding: utf-8 -*-
"""Train the intent classifier, retrieval index and fusion weights."""
import argparse
import os
import random
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kgqa.data import (  # noqa: E402
    attach_intents,
    load_intent_labels,
    load_qa,
    sample_k_per_intent,
)
from kgqa.models import (  # noqa: E402
    ContrastiveRetriever,
    NaiveBayesIntent,
    fuse_proba,
    ga_calibrate,
    save_models,
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--labels", default="data/labels_2hop.json")
    ap.add_argument("--out", default="artifacts/model.json")
    ap.add_argument("--k", type=int, default=0, help="examples per intent; 0 means use the full training split")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--calib-size", type=int, default=500)
    ap.add_argument("--calib-seed", type=int, default=42)
    ap.add_argument("--ga-seed", type=int, default=1)
    ap.add_argument("--feature", default="char", choices=["char", "word"])
    ap.add_argument("--eval-test", action="store_true")
    args = ap.parse_args()

    template2intent, intents, intent2id = load_intent_labels(args.labels)
    train = attach_intents(load_qa(os.path.join(args.data_dir, "qa_train_2hop.txt")), template2intent)
    dev = attach_intents(load_qa(os.path.join(args.data_dir, "qa_dev_2hop.txt")), template2intent)
    if args.k > 0:
        train = sample_k_per_intent(train, args.k, seed=args.seed)

    nb = NaiveBayesIntent(feature_fn=args.feature).fit(train, intents)
    retriever = ContrastiveRetriever(feature_fn="word").fit(train, intents)
    prior = np.exp(nb.logprior)
    prior = prior / prior.sum()

    rng = random.Random(args.calib_seed)
    calib = rng.sample(dev, min(args.calib_size, len(dev)))
    p_nb_cal = np.vstack([nb.predict_proba(r.text) for r in calib])
    p_ret_cal = np.vstack([retriever.predict_proba(r.text) for r in calib])
    y_cal = np.array([intent2id[r.intent] for r in calib])
    t0 = time.time()
    weights, calib_acc = ga_calibrate(p_nb_cal, p_ret_cal, prior, y_cal, seed=args.ga_seed)
    train_seconds = round(time.time() - t0, 3)

    meta = {
        "k_per_intent": args.k,
        "seed": args.seed,
        "calib_size": len(calib),
        "calib_seed": args.calib_seed,
        "ga_seed": args.ga_seed,
        "calib_accuracy": round(calib_acc, 4),
        "train_examples": len(train),
        "intents": len(intents),
        "feature_fn": args.feature,
        "ga_seconds": train_seconds,
    }
    if args.eval_test:
        test = attach_intents(load_qa(os.path.join(args.data_dir, "qa_test_2hop.txt")), template2intent)
        correct = 0
        for row in test:
            p = nb.predict_proba(row.text)
            q = retriever.predict_proba(row.text)
            p_final = fuse_proba(p, q, prior, weights)
            correct += int(np.argmax(p_final) == intent2id[row.intent])
        meta["test_intent_accuracy"] = round(correct / len(test), 4)
        meta["test_examples"] = len(test)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    save_models(args.out, nb, retriever, weights, intents, meta=meta)
    print("saved", args.out)
    print("train examples", len(train), "calib", len(calib), "weights", np.round(weights, 4))
    print("calib accuracy", round(calib_acc, 4), "train seconds", train_seconds)
    if args.eval_test:
        print("test intent accuracy", meta["test_intent_accuracy"])


if __name__ == "__main__":
    main()

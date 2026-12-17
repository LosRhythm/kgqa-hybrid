# -*- coding: utf-8 -*-
"""Run the K-shot intent experiments reported in the paper."""
import argparse
import json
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
    fuse_batch,
    ga_calibrate,
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--labels", default="data/labels_2hop.json")
    ap.add_argument("--out", default="artifacts/experiment_results.json")
    ap.add_argument("--seeds", default="1,2,3")
    ap.add_argument("--ga-seeds", default="1,2,3")
    ap.add_argument("--k", default="5,10,20,50,100,0")
    ap.add_argument("--calib-size", type=int, default=500)
    ap.add_argument("--calib-total", type=int, default=1000)
    args = ap.parse_args()

    template2intent, intents, intent2id = load_intent_labels(args.labels)
    train = attach_intents(load_qa(os.path.join(args.data_dir, "qa_train_2hop.txt")), template2intent)
    dev = attach_intents(load_qa(os.path.join(args.data_dir, "qa_dev_2hop.txt")), template2intent)
    test = attach_intents(load_qa(os.path.join(args.data_dir, "qa_test_2hop.txt")), template2intent)
    rng = random.Random(42)
    calib_all = rng.sample(dev, args.calib_total)
    y_test = np.array([intent2id[r.intent] for r in test])
    y_cal_all = np.array([intent2id[r.intent] for r in calib_all])

    results = {"config": {"calib_size": args.calib_size, "calib_total": args.calib_total}, "k": {}}
    for k in [int(x) for x in args.k.split(",")]:
        k_result = {"runs": [], "word_nb": []}
        for seed in [int(x) for x in args.seeds.split(",")]:
            t0 = time.time()
            rows = train if k == 0 else sample_k_per_intent(train, k, seed=seed)
            nb = NaiveBayesIntent(feature_fn="char").fit(rows, intents)
            ret = ContrastiveRetriever(feature_fn="word").fit(rows, intents)
            prior = np.exp(nb.logprior)
            prior = prior / prior.sum()
            p_nb = np.vstack([nb.predict_proba(r.text) for r in test])
            p_ret = np.vstack([ret.predict_proba(r.text) for r in test])
            p_nb_cal = np.vstack([nb.predict_proba(r.text) for r in calib_all[: args.calib_size]])
            p_ret_cal = np.vstack([ret.predict_proba(r.text) for r in calib_all[: args.calib_size]])
            y_cal = y_cal_all[: args.calib_size]
            nb_acc = float(np.mean(np.argmax(p_nb, axis=1) == y_test))
            ret_acc = float(np.mean(np.argmax(p_ret, axis=1) == y_test))
            fixed = fuse_batch(p_nb, p_ret, prior, np.array([1.0, 1.0, 0.0]))
            fixed_acc = float(np.mean(np.argmax(fixed, axis=1) == y_test))
            ga_runs = []
            for ga_seed in [int(x) for x in args.ga_seeds.split(",")]:
                w, cal_acc = ga_calibrate(p_nb_cal, p_ret_cal, prior, y_cal, seed=ga_seed)
                p_full = fuse_batch(p_nb, p_ret, prior, w)
                ga_runs.append(
                    {
                        "ga_seed": ga_seed,
                        "weights": [round(float(x), 4) for x in w],
                        "calib_accuracy": round(cal_acc, 4),
                        "test_accuracy": round(float(np.mean(np.argmax(p_full, axis=1) == y_test)), 4),
                    }
                )
            word_nb = NaiveBayesIntent(feature_fn="word").fit(rows, intents)
            p_word = np.vstack([word_nb.predict_proba(r.text) for r in test])
            word_acc = float(np.mean(np.argmax(p_word, axis=1) == y_test))
            record = {
                "seed": seed,
                "train_examples": len(rows),
                "nb_accuracy": round(nb_acc, 4),
                "retriever_accuracy": round(ret_acc, 4),
                "fixed_fusion_accuracy": round(fixed_acc, 4),
                "ga_runs": ga_runs,
                "word_nb_accuracy": round(word_acc, 4),
                "seconds": round(time.time() - t0, 1),
            }
            k_result["runs"].append(record)
            print(
                "k=%d seed=%d n=%d NB=%.4f RET=%.4f FIX=%.4f FULL=%.4f WORD=%.4f (%.1fs)"
                % (
                    k,
                    seed,
                    len(rows),
                    nb_acc,
                    ret_acc,
                    fixed_acc,
                    float(np.mean([r["test_accuracy"] for r in ga_runs])),
                    word_acc,
                    time.time() - t0,
                ),
                flush=True,
            )
        results["k"][str(k)] = k_result
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=1)

    # Calibration-size sensitivity at k=20, seed=1
    k = 20
    rows = sample_k_per_intent(train, k, seed=1)
    nb = NaiveBayesIntent(feature_fn="char").fit(rows, intents)
    ret = ContrastiveRetriever(feature_fn="word").fit(rows, intents)
    prior = np.exp(nb.logprior)
    prior = prior / prior.sum()
    p_nb = np.vstack([nb.predict_proba(r.text) for r in test])
    p_ret = np.vstack([ret.predict_proba(r.text) for r in test])
    p_nb_cal = np.vstack([nb.predict_proba(r.text) for r in calib_all])
    p_ret_cal = np.vstack([ret.predict_proba(r.text) for r in calib_all])
    sensitivity = {}
    for size in [50, 100, 200, 500, 1000]:
        accs = []
        weights = []
        for ga_seed in [1, 2, 3]:
            w, _ = ga_calibrate(p_nb_cal[:size], p_ret_cal[:size], prior, y_cal_all[:size], seed=ga_seed)
            p_full = fuse_batch(p_nb, p_ret, prior, w)
            accs.append(float(np.mean(np.argmax(p_full, axis=1) == y_test)))
            weights.append([round(float(x), 4) for x in w])
        sensitivity[str(size)] = {
            "accuracy_mean": round(float(np.mean(accs)), 4),
            "accuracy_std": round(float(np.std(accs)), 4),
            "accuracies": [round(x, 4) for x in accs],
            "weights": weights,
        }
        print("calib size", size, sensitivity[str(size)], flush=True)
    results["calibration_sensitivity"] = sensitivity
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print("saved", args.out)


if __name__ == "__main__":
    main()

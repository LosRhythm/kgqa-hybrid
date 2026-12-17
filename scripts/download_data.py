# -*- coding: utf-8 -*-
"""Download the MetaQA KB and 2-hop splits used in the paper."""
import argparse
import os
import urllib.request

BASE = "https://hf-mirror.com/datasets/camazlucas/MetaQA/resolve/main/"
FILES = {
    "kb/kb.txt": "kb.txt",
    "2-hop/vanilla/qa_train.txt": "qa_train_2hop.txt",
    "2-hop/vanilla/qa_dev.txt": "qa_dev_2hop.txt",
    "2-hop/vanilla/qa_test.txt": "qa_test_2hop.txt",
}


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="data")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    for remote, local in FILES.items():
        dest = os.path.join(args.out_dir, local)
        if os.path.exists(dest) and os.path.getsize(dest) > 0 and not args.force:
            print("exists", dest, os.path.getsize(dest))
            continue
        print("download", remote)
        download(BASE + remote, dest)
        print("saved", dest, os.path.getsize(dest))


if __name__ == "__main__":
    main()

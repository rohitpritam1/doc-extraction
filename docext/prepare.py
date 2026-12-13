"""Freeze the evaluation sets. Run once, before any prompt or rule tuning.

test: all 100 documents of the official CORD v2 test split, in dataset order (nothing sampled, nothing dropped).
dev:  30 documents drawn with random.Random(SEED) from the 100-document validation split. Used for prompt and rule tuning.
"""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261213


def main() -> None:
    test = [json.loads(l) for l in open(ROOT / "data" / "cord_test.jsonl", encoding="utf-8")]
    val = [json.loads(l) for l in open(ROOT / "data" / "cord_validation.jsonl", encoding="utf-8")]
    dev = sorted(random.Random(SEED).sample(val, 30), key=lambda r: r["id"])
    sums = []
    for name, rows in (("test", test), ("dev", dev)):
        p = ROOT / "eval" / f"{name}.jsonl"
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        sums.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  eval/{name}.jsonl")
        print(name, len(rows))
    (ROOT / "eval" / "SHA256SUMS").write_bytes(("\n".join(sums) + "\n").encode())


if __name__ == "__main__":
    main()

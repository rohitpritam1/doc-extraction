"""python -m docext.run --backend claude-cli --split dev|test --systems baseline,sonnet,haiku"""
from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import baseline, extract, llm, review
from .norm import gt_record
from .score import field_correct, straight_through, summarise

ROOT = Path(__file__).resolve().parent.parent


def load(split: str) -> list[dict]:
    with open(ROOT / "eval" / f"{split}.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def run_system(system: str, docs: list[dict], workers: int = 2) -> list[dict]:
    def one(d: dict) -> dict:
        gt = gt_record(d["gt_parse"])
        if system == "baseline":
            t0 = time.time()
            rec, valid, cost, err, retried = baseline.extract(d["text"]), True, 0.0, None, False
            lat = time.time() - t0
            raw, used = None, None
        else:
            r = extract.run_doc(d["text"], system)
            rec, valid, cost, lat, err, retried = r["record"], r["valid"], r["cost_usd"], r["latency_s"], r["error"], r["retried"]
            raw, used = r["raw"], r["model_used"]
        auto, reason = review.route(rec, valid, strict=True)
        auto_lenient, _ = review.route(rec, valid, strict=False)
        return {"id": d["id"], "system": system, "valid": valid, "error": err, "retried": retried, "pred": rec, "gt": gt,
                "correct": field_correct(rec, gt), "cost_usd": cost, "latency_s": lat, "auto": auto, "reason": reason,
                "auto_lenient": auto_lenient, "confidence": (rec or {}).get("confidence"),
                "model_used": used, "raw": raw}
    if system == "baseline":
        return [one(d) for d in docs]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(one, docs))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default=os.environ.get("LLM_BACKEND", "api"), choices=["api", "claude-cli"])
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    ap.add_argument("--systems", default="baseline,sonnet,haiku")
    ap.add_argument("--tag", default="")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    llm.set_backend(a.backend)
    docs = load(a.split)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out_dir = ROOT / "results" / f"{stamp}_{a.split}{('_' + a.tag) if a.tag else ''}"
    out_dir.mkdir(parents=True)
    summary: dict = {"split": a.split, "backend": a.backend, "stamp": stamp, "systems": {}}
    for s in a.systems.split(","):
        rows = run_system(s, docs, a.workers)
        with open(out_dir / f"{s}.jsonl", "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        summary["systems"][s] = {**summarise(rows), "review_strict": straight_through(rows),
                                 "models_used": sorted({r["model_used"] for r in rows if r["model_used"]})}
        print(f"{s:9s} all_correct={summary['systems'][s]['all_correct']['rate']:.2f} "
              f"stp={summary['systems'][s]['review_strict']['stp']['rate']:.2f} "
              f"auto_acc={summary['systems'][s]['review_strict']['auto_accuracy']['rate']:.2f} "
              f"cost/1k=${summary['systems'][s]['cost_per_1000_usd']:.2f}")
    summary["spent_total_usd"] = llm.spent_usd()
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    print("wrote", out_dir, "| total spent so far $%.3f" % summary["spent_total_usd"])


if __name__ == "__main__":
    main()

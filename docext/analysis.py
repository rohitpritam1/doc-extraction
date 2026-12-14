"""python -m docext.analysis  -> results/<stamp>_rescore_test_final/analysis.{json,md}

Re-scores the stored test and dev runs (no model calls). Adds what the first report left out:
confidence rows for both models at several thresholds, the dev numbers at each threshold, a paired
comparison of Sonnet and Haiku, and a labelled cost-benefit sketch for the review queue.
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from math import comb
from pathlib import Path

from .score import rate

ROOT = Path(__file__).resolve().parent.parent
def _latest_test() -> Path:
    """Newest test run folder that holds model outputs (skips re-score folders, which have none)."""
    runs = sorted(p for p in (ROOT / "results").glob("*_test*") if (p / "sonnet.jsonl").exists() and (p / "summary.json").exists())
    return runs[-1]


# Usage: python -m docext.analysis [test_run_dir] [dev_run_dir]. The dev default is the only valid LLM dev run.
TEST = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else _latest_test()
DEV = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ROOT / "results" / "20261213-055433_dev_prompt_v3_sysfile"
THRESHOLDS = (70, 80, 85, 90, 95)

# ASSUMPTIONS, not measurements. Change them to your own figures.
ACCURACY_BAR = 0.98          # share of auto-approved documents with all fields right that finance would accept
MINUTES_PER_REVIEW = 1.0     # a person checks one flagged document against the original
MINUTES_PER_MANUAL = 2.0     # a person types one document by hand
RATE_PER_HOUR = 20.0         # fully loaded cost of that person, USD


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def ok(r: dict) -> bool:
    return all(r["correct"].values())


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value from the discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def rule_rows(rows: list[dict], th: int, strict: bool) -> dict:
    sel = [r for r in rows if (r["confidence"] or 0) >= th and (r["auto"] or not strict)]
    wrong_total = sum(not ok(r) for r in rows)
    k = sum(ok(r) for r in sel)
    return {"threshold": th, "with_arithmetic_rule": strict, "approved": len(sel), "approved_correct": k,
            "stp": rate(len(sel), len(rows)), "accuracy": rate(k, len(sel)) if sel else None,
            "wrong_let_through": len(sel) - k, "wrong_held_back": wrong_total - (len(sel) - k), "wrong_total": wrong_total}


def queue_cost(stp: float, n: int = 1000) -> dict:
    """Human minutes and USD to review the documents that are NOT auto-approved, per n documents."""
    reviewed = round((1 - stp) * n)
    minutes = reviewed * MINUTES_PER_REVIEW
    return {"docs_to_review": reviewed, "minutes": minutes, "usd": minutes / 60 * RATE_PER_HOUR}


def models_in_cache() -> dict:
    cache = ROOT / "data" / "cache"
    c: Counter = Counter()
    if cache.exists():
        for p in cache.glob("*.json"):
            c[json.loads(p.read_text(encoding="utf-8")).get("model", "?")] += 1
    return dict(c)


def main() -> None:
    out: dict = {"source_test": TEST.name, "source_dev": DEV.name, "models_in_response_cache": models_in_cache(),
                 "assumptions": {"accuracy_bar": ACCURACY_BAR, "minutes_per_review": MINUTES_PER_REVIEW,
                                 "minutes_per_manual_entry": MINUTES_PER_MANUAL, "usd_per_hour": RATE_PER_HOUR,
                                 "note": "assumptions, not measurements"}}
    test = {s: load(TEST / f"{s}.jsonl") for s in ("sonnet", "haiku")}
    dev = {s: load(DEV / f"{s}.jsonl") for s in ("sonnet", "haiku")}
    out["confidence_rules"] = {split: {s: {"confidence_only": [rule_rows(rows[s], t, False) for t in THRESHOLDS],
                                           "strict_and_confidence": [rule_rows(rows[s], t, True) for t in THRESHOLDS]}
                                       for s in rows} for split, rows in (("test", test), ("dev", dev))}
    sonnet_ok = {r["id"]: ok(r) for r in test["sonnet"]}
    haiku_ok = {r["id"]: ok(r) for r in test["haiku"]}
    both = sum(sonnet_ok[i] and haiku_ok[i] for i in sonnet_ok)
    only_s = sum(sonnet_ok[i] and not haiku_ok[i] for i in sonnet_ok)
    only_h = sum(haiku_ok[i] and not sonnet_ok[i] for i in sonnet_ok)
    neither = len(sonnet_ok) - both - only_s - only_h
    out["paired_sonnet_vs_haiku"] = {"both_right": both, "only_sonnet_right": only_s, "only_haiku_right": only_h,
                                     "neither_right": neither, "mcnemar_exact_p": mcnemar_exact(only_s, only_h)}
    bar = []
    for s in ("sonnet", "haiku"):
        for t in THRESHOLDS + (98, 99, 100):
            r = rule_rows(test[s], t, False)
            bar.append({"model": s, "threshold": t, "stp": r["stp"]["rate"], "approved": r["approved"],
                        "accuracy": r["accuracy"]["rate"] if r["accuracy"] else None,
                        "meets_bar": bool(r["accuracy"] and r["accuracy"]["rate"] >= ACCURACY_BAR and r["approved"] >= 10)})
    out["accuracy_bar_check"] = bar
    cost = []
    per1000 = {k: v["cost_per_1000_usd"] for k, v in json.loads((TEST / "summary.json").read_text(encoding="utf-8"))["systems"].items()}
    for label, s, t, strict in (("Sonnet, arithmetic rule", "sonnet", 0, True), ("Sonnet, confidence >= 90", "sonnet", 90, False),
                                ("Sonnet, confidence >= 95", "sonnet", 95, False), ("Haiku, arithmetic rule", "haiku", 0, True),
                                ("Haiku, confidence >= 90", "haiku", 90, False),
                                ("Haiku, confidence >= 85 (similar approval rate to Sonnet at 90)", "haiku", 85, False),
                                ("Haiku, confidence >= 80", "haiku", 80, False)):
        r = rule_rows(test[s], t, strict)
        q = queue_cost(r["stp"]["rate"])
        cost.append({"rule": label, "model_usd_per_1000": per1000[s], "total_usd_per_1000": per1000[s] + q["usd"], "stp": r["stp"]["rate"], "accuracy": r["accuracy"]["rate"],
                     "wrong_let_through_per_1000": round(1000 * r["wrong_let_through"] / 100),
                     "review_queue_per_1000": q})
    out["review_queue_cost"] = cost
    out["manual_entry_of_all_1000"] = {"minutes": 1000 * MINUTES_PER_MANUAL, "usd": 1000 * MINUTES_PER_MANUAL / 60 * RATE_PER_HOUR}
    stamp = time.strftime("%Y%m%d-%H%M%S")
    d = ROOT / "results" / f"{stamp}_rescore_test_final"
    d.mkdir(parents=True)
    (d / "analysis.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    pc = lambda r: f'{100*r["rate"]:.0f}% ({100*r["lo"]:.0f}-{100*r["hi"]:.0f})' if r else "n/a"  # noqa: E731
    L = [f"Re-score of `{TEST.name}` (test) and `{DEV.name}` (dev). No model calls.", "",
         f"Models in the response cache: {out['models_in_response_cache']}", "",
         "| Split | Model | Rule | Approved | All fields right among approved | Wrong let through | Wrong held back |", "|---|---|---|---|---|---|---|"]
    for split in ("test", "dev"):
        for s in ("sonnet", "haiku"):
            for kind, name in (("confidence_only", "confidence >="), ("strict_and_confidence", "arithmetic and confidence >=")):
                for r in out["confidence_rules"][split][s][kind]:
                    L.append(f"| {split} | {s} | {name} {r['threshold']} | {r['approved']} of {r['stp']['n']} | {r['approved_correct']} of {r['approved']} ({pc(r['accuracy'])}) | {r['wrong_let_through']} | {r['wrong_held_back']} of {r['wrong_total']} |")
    p = out["paired_sonnet_vs_haiku"]
    L += ["", f"Paired Sonnet vs Haiku, all six fields, 100 test documents: both right {p['both_right']}, only Sonnet right {p['only_sonnet_right']}, only Haiku right {p['only_haiku_right']}, neither {p['neither_right']}. Exact McNemar p = {p['mcnemar_exact_p']:.2f}.", "",
          f"Accuracy bar (assumption): {ACCURACY_BAR:.0%} of approved documents fully right, at least 10 approved.", "", "| Model | Confidence >= | Approved | Accuracy | Meets bar |", "|---|---|---|---|---|"]
    for b in bar:
        L.append(f"| {b['model']} | {b['threshold']} | {b['approved']} | {'n/a' if b['accuracy'] is None else format(b['accuracy'], '.0%')} | {b['meets_bar']} |")
    L += ["", f"Review queue cost per 1,000 documents. ASSUMPTIONS: {MINUTES_PER_REVIEW:g} minute to review a flagged document, {MINUTES_PER_MANUAL:g} minutes to type one by hand, ${RATE_PER_HOUR:g} per hour.", "",
          "| Rule | Auto-approved | Accuracy | Wrong docs let through per 1,000 | Docs to review | Review minutes | Review USD | Model USD | Model plus review USD |", "|---|---|---|---|---|---|---|---|---|"]
    for c in cost:
        q = c["review_queue_per_1000"]
        L.append(f"| {c['rule']} | {c['stp']:.0%} | {c['accuracy']:.0%} | {c['wrong_let_through_per_1000']} | {q['docs_to_review']} | {q['minutes']:.0f} | {q['usd']:.2f} | {c['model_usd_per_1000']:.2f} | {c['total_usd_per_1000']:.2f} |")
    m = out["manual_entry_of_all_1000"]
    L.append("\nThe two models report confidence on different scales (Sonnet clusters at 97, Haiku at 85 and 92), so one raw cut-off is not a like-for-like comparison. "
             "The Haiku rows at 85 and 80 give a comparison at a similar approval rate. Review minutes are priced, but errors that reach the books are not, so this table cannot settle the model choice alone.")
    L.append(f"\nTyping all 1,000 by hand: {m['minutes']:.0f} minutes, {m['usd']:.2f} USD.")
    (d / "analysis.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print("wrote", d)


if __name__ == "__main__":
    main()

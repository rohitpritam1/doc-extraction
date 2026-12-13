"""Scoring: per-field correctness, document-level metrics, Wilson intervals, straight-through tables.

`wilson` is copied from ../llm-eval-kit/evalkit/stats.py (small function, copied on purpose; no package dependency).
"""
from __future__ import annotations

import math
from statistics import NormalDist

from .norm import AMOUNT_FIELDS, amounts_equal, items_equal

FIELDS = AMOUNT_FIELDS + ["items"]


def wilson(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Wilson score interval for a proportion (copied from llm-eval-kit evalkit/stats.py)."""
    if n <= 0:
        return (0.0, 1.0)
    z = NormalDist().inv_cdf(1 - (1 - conf) / 2)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def field_correct(pred: dict | None, gt: dict) -> dict[str, bool]:
    """A missing prediction (invalid output) is wrong on every field."""
    if pred is None:
        return {f: False for f in FIELDS}
    out = {f: amounts_equal(pred.get(f), gt.get(f)) for f in AMOUNT_FIELDS}
    out["items"] = items_equal(pred.get("items") or [], gt.get("items") or [])
    return out


def rate(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": k / n if n else 0.0, "lo": lo, "hi": hi}


def summarise(rows: list[dict]) -> dict:
    """rows: [{correct: {field: bool}, valid: bool, cost_usd, latency_s, auto: bool}]"""
    n = len(rows)
    out = {"n": n, "fields": {f: rate(sum(r["correct"][f] for r in rows), n) for f in FIELDS}}
    out["all_correct"] = rate(sum(all(r["correct"].values()) for r in rows), n)
    out["invalid_json"] = rate(sum(not r["valid"] for r in rows), n)
    out["cost_per_1000_usd"] = 1000 * sum(r["cost_usd"] for r in rows) / n if n else 0.0
    out["mean_latency_s"] = sum(r["latency_s"] for r in rows) / n if n else 0.0
    return out


def straight_through(rows: list[dict], auto_key: str = "auto") -> dict:
    """Share auto-approved, and all-correct rate among the auto-approved and among the routed documents."""
    auto = [r for r in rows if r[auto_key]]
    held = [r for r in rows if not r[auto_key]]
    ok = lambda rs: sum(all(r["correct"].values()) for r in rs)  # noqa: E731
    return {"stp": rate(len(auto), len(rows)), "auto_accuracy": rate(ok(auto), len(auto)),
            "routed_accuracy": rate(ok(held), len(held)), "errors_caught": len(held) - ok(held),
            "errors_missed": len(auto) - ok(auto)}

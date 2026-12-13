"""Normalisation of amounts and ground-truth parsing. Pure functions, unit tested."""
from __future__ import annotations

import re

AMOUNT_FIELDS = ["total", "subtotal", "tax", "cash_paid", "change"]
GT_MAP = {"total": ("total", "total_price"), "subtotal": ("sub_total", "subtotal_price"), "tax": ("sub_total", "tax_price"),
          "cash_paid": ("total", "cashprice"), "change": ("total", "changeprice")}


def norm_amount(x) -> float | None:
    """'Rp 11,000' -> 11000.0; '5.455' -> 5455.0; '12.50' -> 12.5; '-60.000' -> -60000.0; junk/None -> None.

    Rule: a trailing separator group of 1 or 2 digits is decimals ('12.50', '1,234.50', '12,50').
    Any other separator group (3 digits) is a thousands separator.
    """
    if x is None or isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return round(float(x), 2)
    s = str(x).strip()
    neg = s.startswith("-") or s.startswith("(") or bool(re.search(r"\d-$", s))
    m = re.search(r"\d[\d.,\s]*\d|\d", s)
    if not m:
        return None
    t = re.sub(r"\s", "", m.group(0))
    dec = re.fullmatch(r"(.*?)[.,](\d{1,2})", t)
    if dec:
        digits = re.sub(r"[.,]", "", dec.group(1))
        val = float(f"{digits or '0'}.{dec.group(2)}")
    else:
        val = float(re.sub(r"[.,]", "", t))
    return round(-val if neg else val, 2)


def amounts_equal(a: float | None, b: float | None) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) < 0.005


def _as_list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def gt_items(gt_parse: dict) -> list[float]:
    """Line prices printed on the receipt, in order. Sub-lines (add-ons) are counted as their own lines."""
    out: list[float] = []
    for it in _as_list(gt_parse.get("menu")):
        if not isinstance(it, dict):
            continue
        p = norm_amount(it.get("price"))
        if p is None:
            p = norm_amount(it.get("itemsubtotal"))
        if p is not None:
            out.append(p)
        for sub in _as_list(it.get("sub")):
            if isinstance(sub, dict):
                sp = norm_amount(sub.get("price"))
                if sp is not None:
                    out.append(sp)
    return out


def gt_record(gt_parse: dict) -> dict:
    rec: dict = {}
    for f, (grp, key) in GT_MAP.items():
        g = gt_parse.get(grp)
        v = g.get(key) if isinstance(g, dict) else None
        if isinstance(v, list):
            v = v[0] if v else None
        rec[f] = norm_amount(v)
    rec["items"] = gt_items(gt_parse)
    return rec


def items_equal(a: list[float], b: list[float]) -> bool:
    return len(a) == len(b) and all(amounts_equal(x, y) for x, y in zip(sorted(a), sorted(b)))

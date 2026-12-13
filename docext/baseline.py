"""Rule-based extractor: what a developer would write in about a day. Keywords + 'last number on the line'."""
from __future__ import annotations

import re

from .norm import norm_amount

NUM = re.compile(r"-?\d[\d.,]*(?!\d|[.,]\d|%)(?!\s*%)")
SUB = re.compile(r"sub\s*-?\s*(total|ttl)", re.I)
TOTAL = re.compile(r"total|jumlah", re.I)
TOTAL_BAD = re.compile(r"disc|item|qty|pcs|\bpoint", re.I)
TAX = re.compile(r"\btax\b|ppn|pb1|vat", re.I)
CASH = re.compile(r"\bcash\b|tunai", re.I)
CHANGE = re.compile(r"change|kembali", re.I)
OTHER = re.compile(r"service|svc|chg|disc|payment|pay\b|card|debit|credit|visa|master|other|qris|e-?money|voucher|round|amount", re.I)


def _last_amount(line: str) -> float | None:
    nums = NUM.findall(line)
    return norm_amount(nums[-1]) if nums else None


def extract(text: str) -> dict:
    rec: dict = {"total": None, "subtotal": None, "tax": None, "cash_paid": None, "change": None, "items": []}
    for line in text.splitlines():
        amt = _last_amount(line)
        if amt is None:
            continue
        if SUB.search(line):
            rec["subtotal"] = amt
        elif TAX.search(line):
            rec["tax"] = amt
        elif CHANGE.search(line):
            rec["change"] = amt
        elif CASH.search(line):
            rec["cash_paid"] = amt
        elif TOTAL.search(line) and not TOTAL_BAD.search(line):
            rec["total"] = amt
        elif OTHER.search(line) or re.search(r"\bitems?\b|^\s*\d+(\.\d+)?\s*x?\s*$", line, re.I):
            continue
        else:
            rec["items"].append(amt)
    return rec

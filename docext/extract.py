"""LLM extraction to a JSON schema through docext.llm.complete."""
from __future__ import annotations

import json
import re

import jsonschema

from . import llm
from .norm import AMOUNT_FIELDS, norm_amount

_AMT = {"type": ["number", "string", "null"]}
SCHEMA = {
    "type": "object",
    "required": ["total", "subtotal", "tax", "cash_paid", "change", "items", "confidence"],
    "additionalProperties": False,
    "properties": {
        **{f: _AMT for f in AMOUNT_FIELDS},
        "items": {"type": "array", "items": {
            "type": "object", "required": ["name", "price"],
            "properties": {"name": {"type": "string"}, "qty": {"type": ["number", "string", "null"]}, "price": _AMT}}},
        "confidence": {"type": "number", "minimum": 0, "maximum": 100},
    },
}

SYSTEM = """You extract fields from the text of a shop receipt. The text is OCR output, one receipt line per row, and may contain noise.
Reply with ONE JSON object and nothing else, with exactly these keys:
{"total": ..., "subtotal": ..., "tax": ..., "cash_paid": ..., "change": ..., "items": [{"name": "...", "qty": ..., "price": ...}], "confidence": ...}
Rules:
- Always include all seven keys, even when the value is null.
- total: the final amount to pay. subtotal: the amount before tax and service charge, only if the receipt prints one. tax: the tax amount (not the rate). cash_paid: cash handed over. change: change returned to the customer.
- Use null for any amount the receipt does not print. Never compute or guess an amount that is not printed.
- Amounts are plain numbers in the currency units shown, with thousands separators removed. Receipts are often in Indonesian rupiah, where "11.000" or "11,000" means 11000.
- items: one entry per purchased line, in order. price is the line amount printed for that line (quantity times unit price, not the unit price). Add-on or topping lines that carry their own price are separate entries. Do not list totals, tax, payment or change lines as items.
- Example for a receipt with only a total and cash: {"total": 23000, "subtotal": null, "tax": null, "cash_paid": 50000, "change": 27000, "items": [{"name": "Kopi Susu", "qty": 1, "price": 23000}], "confidence": 90}
- confidence: your own 0 to 100 estimate that every field above is exactly right."""


def parse_reply(text: str) -> dict | None:
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    for cand in (t, t[t.find("{"): t.rfind("}") + 1] if "{" in t else ""):
        try:
            obj = json.loads(cand)
            return obj if isinstance(obj, dict) else None
        except json.JSONDecodeError:
            continue
    return None


def to_record(obj: dict) -> dict:
    rec = {f: norm_amount(obj.get(f)) for f in AMOUNT_FIELDS}
    rec["items"] = [p for p in (norm_amount(i.get("price")) for i in obj.get("items", [])) if p is not None]
    rec["confidence"] = float(obj["confidence"])
    return rec


def _attempt(prompt: str, model: str) -> tuple[dict | None, str | None, str, float, float, str | None]:
    raw, usage, cost = llm.complete(SYSTEM, prompt, model)
    obj = parse_reply(raw)
    err = None
    if obj is None:
        err = "not json"
    else:
        try:
            jsonschema.validate(obj, SCHEMA)
        except jsonschema.ValidationError as e:
            err = "schema: " + e.message[:120]
    return obj, err, raw, cost, usage.get("latency_s", 0.0), usage.get("model_used")


def run_doc(text: str, model: str) -> dict:
    """Extract one document, retrying once if the reply is not valid. Returns {valid, record, cost_usd, latency_s, error, retried}."""
    prompt = "Receipt text:\n" + text
    obj, err, raw, cost, lat, used = _attempt(prompt, model)
    retried = False
    if err:
        retried = True
        obj, err, raw, c2, l2, used = _attempt(prompt + "\n\nYour previous reply was not valid. Reply with the one JSON object only.", model)
        cost, lat = cost + c2, lat + l2
    return {"valid": err is None, "record": to_record(obj) if err is None else None, "cost_usd": cost,
            "latency_s": lat, "error": err, "retried": retried, "raw": raw, "model_used": used}

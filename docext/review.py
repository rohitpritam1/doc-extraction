"""Human-review rule. Pure functions over an extracted record (see eval/PROTOCOL.md)."""
from __future__ import annotations

TOL = 0.5


def _eq(a: float, b: float) -> bool:
    return abs(a - b) <= TOL


def checks(rec: dict) -> dict[str, bool]:
    """Return {check_name: passed} for every cross-check that can be applied to this record."""
    out: dict[str, bool] = {}
    total, sub, tax = rec.get("total"), rec.get("subtotal"), rec.get("tax")
    cash, change, items = rec.get("cash_paid"), rec.get("change"), rec.get("items") or []
    if total is not None and cash is not None and change is not None:
        out["cash"] = _eq(cash - change, total)
    if sub is not None and tax is not None and total is not None:
        out["totals"] = _eq(sub + tax, total)
    if items and total is not None:
        s = sum(items)
        ok = _eq(s, total) or (sub is not None and _eq(s, sub)) or (tax is not None and _eq(s + tax, total))
        out["items"] = ok
    return out


def route(rec: dict | None, valid: bool, strict: bool = True) -> tuple[bool, str]:
    """Return (auto_approve, reason). strict: at least one cross-check must be applicable and all must pass."""
    if not valid or rec is None:
        return False, "invalid output"
    if rec.get("total") is None:
        return False, "no total"
    c = checks(rec)
    failed = [k for k, v in c.items() if not v]
    if failed:
        return False, "check failed: " + ",".join(failed)
    if strict and not c:
        return False, "nothing to cross-check"
    return True, "ok"

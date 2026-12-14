import json

import pytest

from docext import baseline, extract, llm
from docext.analysis import mcnemar_exact
from docext.fetch import build_text


def _w(text, x, y, row):
    return {"text": text, "row_id": row, "quad": {"x1": x, "y1": y, "x3": x + 10, "y3": y + 10}}


def test_build_text_orders_lines_top_to_bottom_and_words_left_to_right():
    valid_line = [{"words": [_w("20.000", 80, 50, 2), _w("Total", 10, 50, 2)]},
                  {"words": [_w("Kopi", 10, 10, 1), _w("20.000", 80, 10, 1)]}]
    assert build_text(valid_line) == "Kopi 20.000\nTotal 20.000"


def test_baseline_reads_labelled_lines_and_items():
    text = "Nasi Goreng 25.000\nEs Teh 5.000\nSubtotal 30.000\nTax 3.000\nTotal 33.000\nCash 50.000\nChange 17.000"
    rec = baseline.extract(text)
    assert rec["items"] == [25000, 5000]
    assert (rec["subtotal"], rec["tax"], rec["total"], rec["cash_paid"], rec["change"]) == (30000, 3000, 33000, 50000, 17000)


def test_baseline_returns_nulls_when_nothing_matches():
    rec = baseline.extract("Thank you\nSee you")
    assert rec["total"] is None and rec["items"] == []


def test_to_record_normalises_amounts_and_drops_unpriced_items():
    rec = extract.to_record({"total": "11.000", "subtotal": None, "tax": "1,000", "cash_paid": 20000, "change": "9.000",
                             "items": [{"name": "a", "price": "5.455"}, {"name": "b", "price": None}], "confidence": 87})
    assert rec["total"] == 11000 and rec["tax"] == 1000 and rec["subtotal"] is None
    assert rec["items"] == [5455] and rec["confidence"] == 87.0


def test_parse_reply_strips_code_fence_and_rejects_non_objects():
    assert extract.parse_reply('```json\n{"a": 1}\n```') == {"a": 1}
    assert extract.parse_reply("[1, 2]") is None
    assert extract.parse_reply("no json here") is None


def test_mcnemar_exact():
    assert mcnemar_exact(4, 2) == pytest.approx(0.6875)
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(10, 0) < 0.01


def test_complete_caches_and_writes_ledger(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(llm, "LEDGER", tmp_path / "ledger.jsonl")
    calls = []

    def fake(system, prompt, model):
        calls.append(prompt)
        return {"text": "hi", "usage": {}, "model": "claude-test-1", "cost_usd": 0.01}
    monkeypatch.setattr(llm, "_call_api", fake)
    llm.set_backend("api")
    a = llm.complete("s", "p", "sonnet")
    b = llm.complete("s", "p", "sonnet")
    assert a[0] == b[0] == "hi" and len(calls) == 1
    assert a[1]["model_used"] == "claude-test-1"
    ledger = [json.loads(line) for line in open(tmp_path / "ledger.jsonl", encoding="utf-8")]
    assert len(ledger) == 1 and ledger[0]["model_used"] == "claude-test-1"
    assert llm.spent_usd() == pytest.approx(0.01)


def test_spend_cap_blocks_new_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(llm, "LEDGER", tmp_path / "ledger.jsonl")
    (tmp_path / "ledger.jsonl").write_text(json.dumps({"cost_usd": 5.0}) + "\n", encoding="utf-8")
    monkeypatch.setattr(llm, "SPEND_CAP_USD", 4.0)
    llm.set_backend("api")
    with pytest.raises(RuntimeError, match="spend cap"):
        llm.complete("s", "new prompt", "sonnet")

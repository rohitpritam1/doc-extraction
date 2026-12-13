import pytest

from docext.extract import parse_reply
from docext.norm import amounts_equal, gt_record, items_equal, norm_amount
from docext.review import checks, route
from docext.score import field_correct, straight_through, wilson


@pytest.mark.parametrize("raw,want", [
    ("Rp 11,000", 11000), ("5.455", 5455), ("12.50", 12.5), ("1,234.50", 1234.5), ("-60.000", -60000),
    ("60.000", 60000), ("45,5", 45.5), ("1.234.567", 1234567), ("@11000", 11000), (11000, 11000), (None, None),
    ("abc", None), ("(3,000)", -3000), ("IDR 20,000", 20000), ("", None),
])
def test_norm_amount(raw, want):
    assert norm_amount(raw) == want


def test_amounts_equal_handles_none():
    assert amounts_equal(None, None) and not amounts_equal(None, 0.0) and amounts_equal(1.001, 1.0)


def test_items_equal_is_order_free_and_length_sensitive():
    assert items_equal([1, 2, 3], [3, 1, 2]) and not items_equal([1, 2], [1, 2, 2])


def test_gt_record_dict_and_list_menu_with_sub():
    gt = {"menu": [{"nm": "a", "price": "10,000", "sub": {"nm": "x", "price": "2,000"}}, {"nm": "b", "itemsubtotal": "5.000"}],
          "sub_total": {"subtotal_price": "17,000", "tax_price": ["1.700"]}, "total": {"total_price": "18.700"}}
    r = gt_record(gt)
    assert r["items"] == [10000, 2000, 5000] and r["total"] == 18700 and r["tax"] == 1700 and r["change"] is None
    assert gt_record({"menu": {"nm": "a", "price": "3,000"}})["items"] == [3000]


def test_field_correct_null_expected_and_invalid():
    gt = {"total": 10, "subtotal": None, "tax": None, "cash_paid": None, "change": None, "items": [10]}
    ok = field_correct({"total": 10, "subtotal": None, "tax": None, "cash_paid": None, "change": None, "items": [10]}, gt)
    assert all(ok.values())
    bad = field_correct({"total": 10, "subtotal": 10, "tax": None, "cash_paid": None, "change": None, "items": [10]}, gt)
    assert not bad["subtotal"] and bad["total"]
    assert not any(field_correct(None, gt).values())


def test_wilson_known_value():
    lo, hi = wilson(50, 100)
    assert lo == pytest.approx(0.4038, abs=1e-3) and hi == pytest.approx(0.5962, abs=1e-3)
    assert wilson(0, 0) == (0.0, 1.0) and wilson(10, 10)[1] == 1.0


def test_review_rule():
    good = {"total": 110, "subtotal": 100, "tax": 10, "cash_paid": 200, "change": 90, "items": [60, 40]}
    assert route(good, True)[0]
    assert not route(None, False)[0]
    assert route({**good, "total": None}, True) == (False, "no total")
    assert not route({**good, "change": 50}, True)[0]                      # cash check fails
    assert not route({**good, "items": [60, 30]}, True)[0]                 # items do not add up
    only_total = {"total": 5, "subtotal": None, "tax": None, "cash_paid": None, "change": None, "items": []}
    assert not route(only_total, True)[0] and route(only_total, True, strict=False)[0]
    assert checks({**good, "items": [110]})["items"]                        # items = total also accepted


def test_straight_through_counts():
    rows = [{"auto": True, "correct": {"a": True}}, {"auto": True, "correct": {"a": False}}, {"auto": False, "correct": {"a": False}}]
    s = straight_through(rows)
    assert s["stp"]["k"] == 2 and s["auto_accuracy"]["k"] == 1 and s["errors_caught"] == 1 and s["errors_missed"] == 1


def test_parse_reply_variants():
    assert parse_reply('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_reply('Sure: {"a": 1} done') == {"a": 1}
    assert parse_reply("nope") is None

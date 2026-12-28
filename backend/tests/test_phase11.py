from app.phase11 import _parse_receipt


def test_parse_receipt_prefers_grand_total_and_tax():
    parsed = _parse_receipt("""ACME MART\nDate: 24/12/2026\nItem 1 500.00\nCGST 12.50\nGrand Total ₹ 512.50""")
    assert parsed["merchant"] == "ACME MART"
    assert parsed["date"] == "2026-12-24"
    assert parsed["total"] == 512.5
    assert parsed["tax"] == 12.5


def test_parse_receipt_handles_missing_fields():
    parsed = _parse_receipt("Welcome\nThank you")
    assert parsed["total"] is None
    assert parsed["date"] is None
    assert parsed["items"] == []

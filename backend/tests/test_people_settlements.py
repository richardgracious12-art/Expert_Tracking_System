from datetime import date, timedelta
import pytest
from pydantic import ValidationError
from app.people_settlements.router import ItemIn, PaymentIn, _out

def test_item_output_calculates_partial_and_completed_settlements():
    row = {"id":"item-1","person_name":"Rahul","person_contact":None,"kind":"lent","amount_minor":500000,"currency":"INR","transaction_date":"2026-12-01","due_date":(date.today()+timedelta(days=30)).isoformat(),"purpose":"Temporary loan"}
    payments = [{"id":"p-1","amount_minor":200000,"payment_date":"2026-12-10","note":"Part payment"}]
    result = _out(row, payments)
    assert result["paid"] == 2000
    assert result["remaining"] == 3000
    assert result["status"] == "partially_paid"
    assert len(result["payments"]) == 1

def test_item_output_marks_fully_settled():
    row = {"id":"item-2","person_name":"Asha","kind":"borrowed","amount_minor":120000,"currency":"INR","transaction_date":"2026-12-01","due_date":None,"purpose":""}
    result = _out(row, [{"id":"p-2","amount_minor":120000,"payment_date":"2026-12-20","note":""}])
    assert result["remaining"] == 0
    assert result["status"] == "settled"

def test_item_output_marks_overdue():
    row = {"id":"item-3","person_name":"Sam","kind":"entrusted","amount_minor":10000,"currency":"INR","transaction_date":"2026-12-01","due_date":(date.today()-timedelta(days=1)).isoformat(),"purpose":""}
    assert _out(row, [])["status"] == "overdue"

def test_item_schema_rejects_invalid_kind_and_amount():
    with pytest.raises(ValidationError):
        ItemIn(person_name="Rahul",kind="gift",amount=10,transaction_date=date.today())
    with pytest.raises(ValidationError):
        ItemIn(person_name="Rahul",kind="lent",amount=0,transaction_date=date.today())

def test_payment_schema_requires_positive_amount():
    with pytest.raises(ValidationError):
        PaymentIn(amount=0,payment_date=date.today())

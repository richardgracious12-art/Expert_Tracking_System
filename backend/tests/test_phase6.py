from types import SimpleNamespace
from fastapi.testclient import TestClient
from app.main import app
from app.integrations.supabase import get_supabase_context

class FakeClient:
    def __init__(self):
        self.tables = {
            "transactions": [
                {"id":"t1","date":"2026-12-02","type":"income","amount_minor":100000,"currency":"INR","account_id":"a1","category_id":None,"description":"Salary"},
                {"id":"t2","date":"2026-12-03","type":"expense","amount_minor":25000,"currency":"INR","account_id":"a1","category_id":"c1","description":"Food"},
                {"id":"t3","date":"2026-12-04","type":"refund","amount_minor":5000,"currency":"INR","account_id":"a1","category_id":"c1","description":"Refund"},
            ],
            "accounts":[{"id":"a1"}],
            "categories":[{"id":"c1"}],
        }
    def select(self, table, params):
        rows=list(self.tables.get(table, []))
        uid=params.get("user_id")
        if uid and uid != "eq.user-1": return []
        if table=="transactions" and "date" in params:
            low=params["date"].replace("gte.","")
            rows=[r for r in rows if r["date"]>=low]
        return rows
    def insert(self, table, value):
        self.tables.setdefault(table,[]).append(value)
        return [value]

fake=FakeClient()
def override_context():
    return SimpleNamespace(id="user-1"), fake
def test_phase6_report_refunds_offset_expenses():
    app.dependency_overrides[get_supabase_context]=override_context
    try:
        with TestClient(app) as client:
            response=client.get("/phase6/reports/summary",params={"start_date":"2026-12-01","end_date":"2026-12-31"})
    finally:
        app.dependency_overrides.pop(get_supabase_context, None)
    assert response.status_code==200
    body=response.json()
    assert body["income"]==1000
    assert body["expenses"]==200
    assert body["net_cash_flow"]==800

def test_phase6_csv_import_skips_duplicate_and_checks_ownership():
    csv_data=("date,type,amount,account_id,description\\n"
              "2026-12-02,income,1000,a1,Salary\\n"
              "2026-12-05,expense,20,foreign,Nope\\n").replace("\\n","\n")
    app.dependency_overrides[get_supabase_context]=override_context
    try:
        with TestClient(app) as client:
            response=client.post("/phase6/transactions/import",files={"file":("transactions.csv",csv_data,"text/csv")})
    finally:
        app.dependency_overrides.pop(get_supabase_context, None)
    assert response.status_code==200
    body=response.json()
    assert body["duplicates_skipped"]==1
    assert body["imported"]==0
    assert len(body["errors"])==1

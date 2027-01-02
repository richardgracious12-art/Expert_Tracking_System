from copy import deepcopy
from uuid import UUID
from fastapi.testclient import TestClient
from app.main import app
from app.integrations.supabase import SupabaseUser, get_supabase_context

USER_A = "11111111-1111-4111-8111-111111111111"
USER_B = "22222222-2222-4222-8222-222222222222"

class DraftStore:
    def __init__(self):
        self.rows = {}
    def insert(self, table, values):
        assert table == "transaction_drafts"
        row = deepcopy(values)
        self.rows[row["id"]] = row
        return [deepcopy(row)]
    def select(self, table, params):
        assert table == "transaction_drafts"
        owner = params.get("user_id", "").removeprefix("eq.")
        rows = [r for r in self.rows.values() if r["user_id"] == owner]
        draft_id = params.get("id")
        if draft_id:
            rows = [r for r in rows if r["id"] == draft_id.removeprefix("eq.")]
        return deepcopy(rows[:1] if params.get("limit") == "1" else rows)
    def update(self, table, params, values):
        matches = self.select(table, params)
        if not matches:
            return []
        self.rows[matches[0]["id"]].update(deepcopy(values))
        return [deepcopy(self.rows[matches[0]["id"]])]
    def delete(self, table, params):
        matches = self.select(table, params)
        for row in matches:
            self.rows.pop(row["id"], None)
        return matches

def test_owner_can_edit_and_second_user_is_denied_without_mutation():
    store = DraftStore()
    active_user = {"id": USER_A}
    def fake_context():
        return SupabaseUser(id=active_user["id"], email=None, access_token="synthetic"), store
    app.dependency_overrides[get_supabase_context] = fake_context
    try:
        with TestClient(app) as client:
            created = client.post("/drafts/", json={"title":"Lunch","draft_type":"expense","data":{"amount":"120.00"}})
            assert created.status_code == 201
            draft_id = created.json()["id"]
            assert UUID(draft_id) and created.json()["user_id"] == USER_A
            owner_edit = client.patch(f"/drafts/{draft_id}", json={"data":{"amount":"150.00","merchant":"Cafe"}})
            assert owner_edit.status_code == 200
            assert owner_edit.json()["data"]["amount"] == "150.00"
            stored_before = deepcopy(store.rows[draft_id])
            active_user["id"] = USER_B
            denied = client.patch(f"/drafts/{draft_id}", json={"title":"Hijacked","data":{"amount":"1.00"}})
            assert denied.status_code == 404
            assert store.rows[draft_id] == stored_before
            assert client.get(f"/drafts/{draft_id}").status_code == 404
            assert store.rows[draft_id] == stored_before
    finally:
        app.dependency_overrides.pop(get_supabase_context, None)

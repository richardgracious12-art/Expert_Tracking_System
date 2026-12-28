from fastapi.testclient import TestClient
from app.main import app
from app.integrations.supabase import get_supabase_context, SupabaseUser


class FakeSupabase:
    def __init__(self):
        self.feedback = []
        self.categories = [
            {"id": "food", "name": "Food", "type": "expense"},
            {"id": "transport", "name": "Transportation", "type": "expense"},
        ]

    def select(self, table, params):
        if table == "categories":
            if params.get("id") == "eq.food":
                return [self.categories[0]]
            return self.categories
        if table == "transactions":
            return []
        if table == "transaction_category_feedback":
            return self.feedback
        return []

    def insert(self, table, values):
        assert table == "transaction_category_feedback"
        row = {"id": "feedback-1", **values}
        self.feedback.append(row)
        return [row]


def test_predict_and_save_feedback_routes():
    fake = FakeSupabase()
    user = SupabaseUser(id="00000000-0000-0000-0000-000000000001", email="test@example.com", access_token="test")
    app.dependency_overrides[get_supabase_context] = lambda: (user, fake)
    try:
        with TestClient(app) as client:
            response = client.post("/ai/categorization/predict", json={"description": "Swiggy dinner order", "transaction_type": "expense"})
            assert response.status_code == 200
            prediction = response.json()
            assert prediction["category_id"] == "food"
            feedback = client.post("/ai/categorization/feedback", json={
                "description": "Swiggy dinner order", "transaction_type": "expense",
                "predicted_category_id": "transport", "corrected_category_id": "food", "amount": 450,
            })
            assert feedback.status_code == 201
            assert feedback.json()["id"] == "feedback-1"
    finally:
        app.dependency_overrides.pop(get_supabase_context, None)

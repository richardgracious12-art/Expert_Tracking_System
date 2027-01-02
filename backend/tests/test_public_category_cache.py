from types import SimpleNamespace

from fastapi import Request
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.integrations.supabase import get_supabase_context
import app.categories.router as categories


class PublicCatalogClient:
    calls = 0

    def __init__(self, token):
        pass

    def select(self, table, params):
        type(self).calls += 1
        return [{
            "id": "system-food",
            "name": "Food",
            "type": "expense",
            "parent_id": None,
            "is_system": True,
            "icon": "food",
            "color": "#123456",
        }]


class PrivateCategoryClient:
    def __init__(self, user_id):
        self.user_id = user_id

    def select(self, table, params):
        return [{
            "id": f"private-{self.user_id}",
            "name": f"Private {self.user_id}",
            "type": "expense",
            "parent_id": None,
            "is_system": False,
            "icon": None,
            "color": None,
        }]


def test_public_category_cache_hit_and_edit_invalidation(monkeypatch):
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_ANON_KEY", "public-test-key")
    monkeypatch.setattr(categories, "SupabaseREST", PublicCatalogClient)
    PublicCatalogClient.calls = 0
    categories.invalidate_public_category_cache()

    with TestClient(app) as client:
        first = client.get("/categories/public")
        second = client.get("/categories/public")

    assert first.status_code == second.status_code == 200
    assert first.headers["x-smartspend-cache"] == "MISS"
    assert second.headers["x-smartspend-cache"] == "HIT"
    assert first.json() == second.json()
    assert PublicCatalogClient.calls == 1

    categories.invalidate_public_category_cache()
    with TestClient(app) as client:
        refreshed = client.get("/categories/public")
    assert refreshed.status_code == 200
    assert refreshed.headers["x-smartspend-cache"] == "MISS"
    assert PublicCatalogClient.calls == 2


def test_authenticated_category_lists_are_private_and_separate():
    def context_for_request(request: Request):
        user_id = request.headers["authorization"].removeprefix("Bearer ")
        return SimpleNamespace(id=user_id), PrivateCategoryClient(user_id)

    app.dependency_overrides[get_supabase_context] = context_for_request
    try:
        with TestClient(app) as client:
            first = client.get("/categories/", headers={"Authorization": "Bearer user-a"})
            second = client.get("/categories/", headers={"Authorization": "Bearer user-b"})
    finally:
        app.dependency_overrides.pop(get_supabase_context, None)

    assert first.status_code == second.status_code == 200
    assert first.headers["cache-control"] == "private, no-store"
    assert second.headers["cache-control"] == "private, no-store"
    assert first.json()["categories"][0]["id"] == "private-user-a"
    assert second.json()["categories"][0]["id"] == "private-user-b"


class EditablePrivateCategoryClient(PrivateCategoryClient):
    def update(self, table, params, changes):
        return [{
            "id": "private-user-a",
            "name": changes.get("name", "Private user-a"),
            "type": "expense",
            "parent_id": None,
            "is_system": False,
            "icon": None,
            "color": None,
        }]


def test_category_edit_invalidates_public_cache(monkeypatch):
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_ANON_KEY", "public-test-key")
    monkeypatch.setattr(categories, "SupabaseREST", PublicCatalogClient)
    PublicCatalogClient.calls = 0
    categories.invalidate_public_category_cache()

    def context_for_request(request: Request):
        return SimpleNamespace(id="user-a"), EditablePrivateCategoryClient("user-a")

    app.dependency_overrides[get_supabase_context] = context_for_request
    try:
        with TestClient(app) as client:
            first = client.get("/categories/public")
            cached = client.get("/categories/public")
            edited = client.patch("/categories/private-user-a", json={"name": "Updated"}, headers={"Authorization": "Bearer user-a"})
            refreshed = client.get("/categories/public")
    finally:
        app.dependency_overrides.pop(get_supabase_context, None)

    assert first.headers["x-smartspend-cache"] == "MISS"
    assert cached.headers["x-smartspend-cache"] == "HIT"
    assert edited.status_code == 200
    assert refreshed.headers["x-smartspend-cache"] == "MISS"
    assert PublicCatalogClient.calls == 2

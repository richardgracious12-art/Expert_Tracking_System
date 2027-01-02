"""Request-scoped Supabase Data API client. All user data requests carry the caller JWT so RLS remains authoritative."""
from dataclasses import dataclass
from typing import Any
from uuid import UUID
import base64
import json
import httpx
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.config import settings

_bearer = HTTPBearer(auto_error=True)


def _validate_public_api_key() -> None:
    """Fail fast if a placeholder or privileged Supabase key is misconfigured."""
    key = (settings.SUPABASE_ANON_KEY or "").strip()
    if not key or any(marker in key.lower() for marker in ("your_", "placeholder", "replace_me")):
        raise HTTPException(503, "Set SUPABASE_ANON_KEY to your Supabase publishable or legacy anon key")
    if key.startswith("sb_secret_"):
        raise HTTPException(503, "SUPABASE_ANON_KEY must not contain a Supabase secret key")
    # Legacy anon/service_role keys are JWTs. Inspect the role claim to prevent
    # accidentally placing a privileged service_role key in this setting.
    if key.startswith("eyJ"):
        try:
            payload_part = key.split(".")[1]
            payload_part += "=" * (-len(payload_part) % 4)
            claims = json.loads(base64.urlsafe_b64decode(payload_part.encode("ascii")))
            if claims.get("role") == "service_role":
                raise HTTPException(503, "SUPABASE_ANON_KEY must not contain a service_role key")
        except HTTPException:
            raise
        except (ValueError, UnicodeError, IndexError, json.JSONDecodeError):
            # Let Supabase Auth return the authoritative invalid-key response.
            pass


@dataclass(frozen=True)
class SupabaseUser:
    id: str
    email: str | None
    access_token: str

class SupabaseREST:
    def __init__(self, access_token: str):
        if not settings.SUPABASE_URL:
            raise RuntimeError("SUPABASE_URL must be configured")
        _validate_public_api_key()
        self.base = settings.SUPABASE_URL.rstrip("/") + "/rest/v1"
        self.headers = {
            "apikey": settings.SUPABASE_ANON_KEY,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def request(self, method: str, table: str, *, params: dict | None = None, json: Any = None, prefer: str | None = None):
        headers = dict(self.headers)
        if prefer:
            headers["Prefer"] = prefer
        try:
            response = httpx.request(method, f"{self.base}/{table}", headers=headers, params=params, json=json, timeout=15)
        except httpx.HTTPError as exc:
            raise HTTPException(502, "Supabase Data API is unavailable") from exc
        if response.status_code >= 400:
            try:
                body = response.json()
                detail = body.get("message") or body.get("details") or body.get("hint") or "Supabase request failed"
            except ValueError:
                detail = "Supabase request failed"
            status = 404 if response.status_code == 406 else response.status_code
            raise HTTPException(status, detail)
        if response.status_code == 204 or not response.content:
            return []
        try:
            return response.json()
        except ValueError:
            return []

    def select(self, table: str, params: dict):
        return self.request("GET", table, params=params)

    def select_page(self, table: str, params: dict, *, offset: int, limit: int) -> tuple[list, int]:
        """Fetch one RLS-scoped PostgREST page and its exact total count."""
        headers = dict(self.headers)
        headers["Prefer"] = "count=exact"
        headers["Range-Unit"] = "items"
        headers["Range"] = f"{offset}-{offset + limit - 1}"
        try:
            response = httpx.request(
                "GET",
                f"{self.base}/{table}",
                headers=headers,
                params=params,
                timeout=15,
            )
        except httpx.HTTPError as exc:
            raise HTTPException(502, "Supabase Data API is unavailable") from exc
        if response.status_code >= 400:
            try:
                body = response.json()
                detail = body.get("message") or body.get("details") or body.get("hint") or "Supabase request failed"
            except ValueError:
                detail = "Supabase request failed"
            status = 404 if response.status_code == 406 else response.status_code
            raise HTTPException(status, detail)
        try:
            rows = response.json() if response.content else []
        except ValueError:
            rows = []
        content_range = response.headers.get("content-range", "")
        total_text = content_range.rsplit("/", 1)[-1] if "/" in content_range else ""
        try:
            total = int(total_text)
        except (TypeError, ValueError):
            raise HTTPException(502, "Supabase did not return the exact transaction count")
        return rows, total

    def insert(self, table: str, values: dict | list[dict]):
        return self.request("POST", table, json=values, prefer="return=representation")

    def update(self, table: str, params: dict, values: dict):
        return self.request("PATCH", table, params=params, json=values, prefer="return=representation")

    def delete(self, table: str, params: dict):
        return self.request("DELETE", table, params=params, prefer="return=representation")

    def rpc(self, function_name: str, payload: dict):
        """Invoke a Postgres function through PostgREST using the caller JWT/RLS context."""
        if not function_name.replace("_", "").isalnum():
            raise ValueError("Invalid RPC function name")
        return self.request("POST", f"rpc/{function_name}", json=payload)


def get_supabase_context(credentials: HTTPAuthorizationCredentials = Depends(_bearer)):
    token = credentials.credentials
    if not settings.SUPABASE_URL:
        raise HTTPException(503, "SUPABASE_URL is not configured on the API")
    _validate_public_api_key()
    try:
        response = httpx.get(
            settings.SUPABASE_URL.rstrip("/") + "/auth/v1/user",
            headers={"apikey": settings.SUPABASE_ANON_KEY, "Authorization": f"Bearer {token}"},
            timeout=10,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Supabase Auth is unavailable") from exc
    if response.status_code != 200:
        raise HTTPException(401, "Invalid or expired Supabase session")
    payload = response.json()
    try:
        user_id = str(UUID(payload["id"]))
    except (KeyError, ValueError, TypeError) as exc:
        raise HTTPException(401, "Supabase returned an invalid user identity") from exc
    return SupabaseUser(id=user_id, email=payload.get("email"), access_token=token), SupabaseREST(token)


def money_to_minor(value):
    from decimal import Decimal, ROUND_HALF_UP
    amount = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(amount * 100)


def minor_to_money(value):
    from decimal import Decimal
    return Decimal(int(value)) / Decimal(100)

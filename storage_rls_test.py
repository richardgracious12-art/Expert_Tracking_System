"""Live Supabase Storage RLS verification.

Required environment variables (set locally; never commit them):
  SUPABASE_URL, SUPABASE_ANON_KEY
  SMARTSPEND_TEST_USER_A_EMAIL, SMARTSPEND_TEST_USER_A_PASSWORD
  SMARTSPEND_TEST_USER_B_EMAIL, SMARTSPEND_TEST_USER_B_PASSWORD
Optional:
  SUPABASE_SERVICE_ROLE_KEY (only used to inspect bucket metadata)

This script creates a temporary object under User A's UUID folder and attempts
cross-user access with User B. It removes the object in a finally block.
"""
import os
import sys
import uuid
import httpx

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
USER_A_EMAIL = os.getenv("SMARTSPEND_TEST_USER_A_EMAIL", "")
USER_A_PASSWORD = os.getenv("SMARTSPEND_TEST_USER_A_PASSWORD", "")
USER_B_EMAIL = os.getenv("SMARTSPEND_TEST_USER_B_EMAIL", "")
USER_B_PASSWORD = os.getenv("SMARTSPEND_TEST_USER_B_PASSWORD", "")
SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
STORAGE = f"{SUPABASE_URL}/storage/v1"

missing = [name for name, value in {
    "SUPABASE_URL": SUPABASE_URL,
    "SUPABASE_ANON_KEY": ANON_KEY,
    "SMARTSPEND_TEST_USER_A_EMAIL": USER_A_EMAIL,
    "SMARTSPEND_TEST_USER_A_PASSWORD": USER_A_PASSWORD,
    "SMARTSPEND_TEST_USER_B_EMAIL": USER_B_EMAIL,
    "SMARTSPEND_TEST_USER_B_PASSWORD": USER_B_PASSWORD,
}.items() if not value]
if missing:
    print("Missing required environment variables: " + ", ".join(missing))
    sys.exit(2)

def record(results, name, passed, detail=""):
    results.append(bool(passed))
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))

def sign_in(email, password):
    response = httpx.post(
        f"{SUPABASE_URL}/auth/v1/token?grant_type=password",
        json={"email": email, "password": password},
        headers={"apikey": ANON_KEY}, timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    return payload["access_token"], payload["user"]["id"]

def headers(token, extra=None):
    result = {"apikey": ANON_KEY, "Authorization": f"Bearer {token}"}
    if extra:
        result.update(extra)
    return result

token_a, user_a_id = sign_in(USER_A_EMAIL, USER_A_PASSWORD)
token_b, _user_b_id = sign_in(USER_B_EMAIL, USER_B_PASSWORD)
object_path = f"{user_a_id}/smartspend-rls-{uuid.uuid4().hex}.jpg"
file_content = b"SMARTSPEND_RLS_TEST_OBJECT"
results = []
uploaded = False

print("Live Supabase Storage RLS verification")
try:
    if SERVICE_KEY:
        response = httpx.get(
            f"{STORAGE}/bucket/receipts",
            headers={"apikey": SERVICE_KEY, "Authorization": f"Bearer {SERVICE_KEY}"},
            timeout=20,
        )
        bucket = response.json() if response.status_code == 200 else {}
        record(results, "Receipts bucket exists", response.status_code == 200, f"HTTP {response.status_code}")
        if response.status_code == 200:
            record(results, "Bucket is private", bucket.get("public") is False)
            record(results, "10 MB file size limit", bucket.get("file_size_limit") == 10 * 1024 * 1024)
            record(results, "Allowed MIME types", set(bucket.get("allowed_mime_types") or []) == {"image/jpeg", "image/png", "image/webp", "application/pdf"})
    else:
        print("  [SKIP] Bucket metadata checks (set SUPABASE_SERVICE_ROLE_KEY locally to enable)")

    upload = httpx.post(
        f"{STORAGE}/object/receipts/{object_path}",
        content=file_content,
        headers=headers(token_a, {"Content-Type": "image/jpeg", "x-upsert": "false"}),
        timeout=20,
    )
    uploaded = upload.status_code in (200, 201)
    record(results, "User A can upload own receipt", uploaded, f"HTTP {upload.status_code}")

    if uploaded:
        response = httpx.get(f"{STORAGE}/object/receipts/{object_path}", headers=headers(token_b), timeout=20)
        record(results, "User B cannot download User A receipt", response.status_code in (400, 401, 403, 404), f"HTTP {response.status_code}")

        response = httpx.post(
            f"{STORAGE}/object/sign/receipts/{object_path}",
            json={"expiresIn": 60}, headers=headers(token_b), timeout=20,
        )
        record(results, "User B cannot sign User A receipt", response.status_code in (400, 401, 403, 404), f"HTTP {response.status_code}")

        response = httpx.post(
            f"{STORAGE}/object/list/receipts",
            json={"prefix": user_a_id, "limit": 100},
            headers=headers(token_b), timeout=20,
        )
        rows = response.json() if response.status_code == 200 and isinstance(response.json(), list) else []
        record(results, "User B cannot list User A receipt objects", response.status_code in (400, 401, 403, 404) or not rows, f"HTTP {response.status_code}; rows={len(rows)}")

        response = httpx.get(f"{STORAGE}/object/receipts/{object_path}", headers=headers(token_a), timeout=20)
        record(results, "User A can download own receipt", response.status_code == 200 and response.content == file_content, f"HTTP {response.status_code}")

        response = httpx.delete(f"{STORAGE}/object/receipts/{object_path}", headers=headers(token_b), timeout=20)
        record(results, "User B cannot delete User A receipt", response.status_code in (400, 401, 403, 404), f"HTTP {response.status_code}")

        response = httpx.get(f"{STORAGE}/object/receipts/{object_path}", headers=headers(token_a), timeout=20)
        record(results, "Receipt remains after User B delete attempt", response.status_code == 200, f"HTTP {response.status_code}")

        response = httpx.delete(f"{STORAGE}/object/receipts/{object_path}", headers=headers(token_a), timeout=20)
        record(results, "User A can delete own receipt", response.status_code in (200, 204), f"HTTP {response.status_code}")
        uploaded = False
        response = httpx.get(f"{STORAGE}/object/receipts/{object_path}", headers=headers(token_a), timeout=20)
        record(results, "Receipt is absent after User A deletion", response.status_code in (400, 404), f"HTTP {response.status_code}")
finally:
    if uploaded:
        try:
            httpx.delete(f"{STORAGE}/object/receipts/{object_path}", headers=headers(token_a), timeout=20)
        except httpx.HTTPError:
            print("WARNING: temporary test object cleanup failed; remove it manually from the private bucket.")

if results:
    passed = sum(results)
    print(f"\nResult: {passed}/{len(results)} checks passed")
    sys.exit(0 if passed == len(results) else 1)

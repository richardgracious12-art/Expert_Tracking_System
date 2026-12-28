"""Create/update the private receipts bucket using a local service-role key.

Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in the environment. Do not pass
the key on the command line or store it in source control.
"""
import os
import sys
import httpx

def main() -> int:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if not url or not key:
        print("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY locally before running.")
        return 2

    headers = {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    payload = {
        "id": "receipts",
        "name": "receipts",
        "public": False,
        "file_size_limit": 10 * 1024 * 1024,
        "allowed_mime_types": ["image/jpeg", "image/png", "image/webp", "application/pdf"],
    }
    response = httpx.post(f"{url}/storage/v1/bucket", headers=headers, json=payload, timeout=30)
    if response.status_code in (200, 201):
        print("Private receipts bucket created.")
    elif "already exists" in response.text.lower():
        response = httpx.put(f"{url}/storage/v1/bucket/receipts", headers=headers, json={k: v for k, v in payload.items() if k != "id"}, timeout=30)
        if response.status_code in (200, 201):
            print("Private receipts bucket updated.")
        else:
            print(f"Bucket update failed: HTTP {response.status_code}")
            return 1
    else:
        print(f"Bucket creation failed: HTTP {response.status_code}")
        return 1

    print("Apply supabase/migrations/20261221140000_receipts_private_storage.sql in Supabase SQL Editor to install Storage RLS policies.")
    return 0

if __name__ == "__main__":
    sys.exit(main())

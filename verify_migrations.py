"""Read-only checks for the SmartSpend Supabase REST schema and Storage bucket.

Set SUPABASE_URL and SUPABASE_ANON_KEY in the local environment. No keys are
embedded in this source file. For bucket metadata, set SUPABASE_SERVICE_ROLE_KEY
locally; it is never required by the application itself.
"""
import os
import sys
import httpx

base = os.getenv("SUPABASE_URL", "").rstrip("/")
anon = os.getenv("SUPABASE_ANON_KEY", "")
service = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
if not base or not anon:
    print("Set SUPABASE_URL and SUPABASE_ANON_KEY before running this check.")
    sys.exit(2)

headers = {"apikey": anon, "Authorization": f"Bearer {anon}"}
checks = [
    ("profiles table", "/rest/v1/profiles?limit=0"),
    ("accounts table", "/rest/v1/accounts?limit=0"),
    ("categories table", "/rest/v1/categories?limit=0"),
    ("transactions table", "/rest/v1/transactions?limit=0"),
    ("budgets table", "/rest/v1/budgets?limit=0"),
    ("goals table", "/rest/v1/goals?limit=0"),
    ("recurring_payments table", "/rest/v1/recurring_payments?limit=0"),
    ("receipts table", "/rest/v1/receipts?limit=0"),
    ("notifications table", "/rest/v1/notifications?limit=0"),
]
print("Read-only Supabase schema verification")
all_ok = True
for label, path in checks:
    try:
        response = httpx.get(base + path, headers=headers, timeout=20)
        ok = response.status_code in (200, 206)
        print(f"  [{'OK' if ok else '!!'}] {label}: HTTP {response.status_code}")
        all_ok = all_ok and ok
    except httpx.HTTPError as exc:
        print(f"  [!!] {label}: {type(exc).__name__}")
        all_ok = False

if service:
    admin_headers = {"apikey": service, "Authorization": f"Bearer {service}"}
    try:
        response = httpx.get(base + "/storage/v1/bucket/receipts", headers=admin_headers, timeout=20)
        ok = response.status_code == 200
        print(f"  [{'OK' if ok else '!!'}] receipts Storage bucket: HTTP {response.status_code}")
        all_ok = all_ok and ok
    except httpx.HTTPError as exc:
        print(f"  [!!] receipts Storage bucket: {type(exc).__name__}")
        all_ok = False
else:
    print("  [SKIP] Storage bucket metadata (set SUPABASE_SERVICE_ROLE_KEY locally)")
sys.exit(0 if all_ok else 1)

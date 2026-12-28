"""Restore a PostgreSQL custom-format backup to a disposable staging DB only."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> int:
    backup = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else None
    url = os.getenv("RESTORE_DATABASE_URL", "")
    if not backup or not backup.is_file():
        print("Usage: python scripts/restore_database.py <backup.dump[.enc]>", file=sys.stderr)
        return 2
    if not url.startswith(("postgres://", "postgresql://")):
        print("Set RESTORE_DATABASE_URL to a PostgreSQL staging database.", file=sys.stderr)
        return 2
    if os.getenv("RESTORE_TARGET_ENV", "").lower() != "staging":
        print("Set RESTORE_TARGET_ENV=staging. Production restores are intentionally blocked.", file=sys.stderr)
        return 2
    if os.getenv("CONFIRM_DESTRUCTIVE_RESTORE") != "I_UNDERSTAND":
        print("Restore is destructive. Set CONFIRM_DESTRUCTIVE_RESTORE=I_UNDERSTAND after verifying the target.", file=sys.stderr)
        return 2
    pg_restore = shutil.which("pg_restore")
    if not pg_restore:
        print("pg_restore was not found. Install PostgreSQL client tools.", file=sys.stderr)
        return 2

    temp_path = None
    try:
        source = backup
        if backup.suffix == ".enc":
            passphrase = os.getenv("BACKUP_ENCRYPTION_PASSPHRASE", "")
            openssl = shutil.which("openssl")
            if not passphrase or not openssl:
                raise RuntimeError("Encrypted backup requires openssl and BACKUP_ENCRYPTION_PASSPHRASE")
            handle = tempfile.NamedTemporaryFile(prefix="smartspend-restore-", suffix=".dump", delete=False)
            temp_path = Path(handle.name)
            handle.close()
            temp_path.chmod(0o600)
            subprocess.run([openssl, "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-in", str(backup),
                            "-out", str(temp_path), "-pass", "env:BACKUP_ENCRYPTION_PASSPHRASE"],
                           check=True, stdin=subprocess.DEVNULL)
            source = temp_path
        subprocess.run([pg_restore, "--list", str(source)], check=True,
                       stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        subprocess.run([pg_restore, "--clean", "--if-exists", "--no-owner", "--no-acl",
                        "--exit-on-error", "--dbname", url, str(source)], check=True,
                       stdin=subprocess.DEVNULL)
        print("Restore command completed. Run schema, row-count, auth and application smoke checks.")
        return 0
    except Exception as exc:
        print(f"Restore failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        if temp_path:
            temp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())

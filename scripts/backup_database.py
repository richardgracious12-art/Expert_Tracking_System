"""Create and verify PostgreSQL backups; optionally encrypt and upload to S3.

Required: DATABASE_URL and pg_dump/pg_restore on PATH.
For production/offsite use also set BACKUP_ENCRYPTION_PASSPHRASE,
BACKUP_S3_URI (s3://bucket/prefix), and configure AWS credentials/CLI.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def run(command: list[str]) -> None:
    subprocess.run(command, check=True, stdin=subprocess.DEVNULL)


def main() -> int:
    url = os.getenv("DATABASE_URL", "")
    if not url.startswith(("postgres://", "postgresql://")):
        print("DATABASE_URL must be a PostgreSQL connection URL; SQLite is not supported.", file=sys.stderr)
        return 2
    pg_dump, pg_restore = shutil.which("pg_dump"), shutil.which("pg_restore")
    if not pg_dump or not pg_restore:
        print("pg_dump and pg_restore must be installed.", file=sys.stderr)
        return 2

    directory = Path(os.getenv("BACKUP_DIR", "backups")).expanduser()
    directory.mkdir(parents=True, exist_ok=True)
    try:
        directory.chmod(0o700)
    except OSError:
        pass
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_file = directory / f"smartspend-{stamp}.dump"
    passphrase = os.getenv("BACKUP_ENCRYPTION_PASSPHRASE", "")
    encrypted = bool(passphrase)
    target = directory / (raw_file.name + ".enc" if encrypted else raw_file.name)
    try:
        run([pg_dump, "--format=custom", "--no-owner", "--no-acl", "--file", str(raw_file), url])
        # A successful dump is not accepted until pg_restore can read its TOC.
        subprocess.run([pg_restore, "--list", str(raw_file)], check=True,
                       stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        try:
            raw_file.chmod(0o600)
        except OSError:
            pass
        if encrypted:
            openssl = shutil.which("openssl")
            if not openssl:
                raise RuntimeError("openssl is required when BACKUP_ENCRYPTION_PASSPHRASE is set")
            run([openssl, "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", str(raw_file),
                 "-out", str(target), "-pass", "env:BACKUP_ENCRYPTION_PASSPHRASE"])
            raw_file.unlink()
            target.chmod(0o600)
        s3_uri = os.getenv("BACKUP_S3_URI", "").strip()
        if s3_uri:
            aws = shutil.which("aws")
            if not aws or not s3_uri.startswith("s3://"):
                raise RuntimeError("BACKUP_S3_URI must be s3://... and AWS CLI must be installed")
            run([aws, "s3", "cp", str(target), s3_uri, "--only-show-errors", "--sse", "AES256"])
        retention_days = max(1, int(os.getenv("BACKUP_RETENTION_DAYS", "14")))
        cutoff = datetime.now(timezone.utc).timestamp() - retention_days * 86400
        for old in directory.glob("smartspend-*.dump*"):
            if old != target and old.stat().st_mtime < cutoff:
                old.unlink()
        print(f"Backup verified: {target} ({target.stat().st_size} bytes); encrypted={encrypted}; offsite={bool(s3_uri)}")
        if not encrypted:
            print("WARNING: backup is not encrypted; do not use this mode for production/offsite storage.", file=sys.stderr)
        if not s3_uri:
            print("WARNING: no BACKUP_S3_URI configured; this backup is local only.", file=sys.stderr)
        return 0
    except Exception as exc:
        raw_file.unlink(missing_ok=True)
        target.unlink(missing_ok=True)
        print(f"Backup failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

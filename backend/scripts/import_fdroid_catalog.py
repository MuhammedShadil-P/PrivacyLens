"""Import a trimmed F-Droid catalog (exact per-version permissions) into PostgreSQL.

Usage (Windows PowerShell):
  cd backend
  .\\.venv\\Scripts\\python.exe scripts\\import_fdroid_catalog.py --file path\\to\\index-v2.json --limit 250
  # OR fetch directly offline (never run inside the Render free web service!):
  .\\.venv\\Scripts\\python.exe scripts\\import_fdroid_catalog.py --url https://f-droid.org/repo/index-v2.json --limit 250
"""

import argparse
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import sys
import urllib.request

# Ensure backend/ is importable when run as a script
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models import Application, VersionHistory
from app.providers.fdroid import parse_trimmed_fdroid_index


def upsert_fdroid_apps(db: Session, apps: list[dict]) -> dict[str, int]:
    created = 0
    updated = 0
    versions_added = 0
    now = datetime.now(timezone.utc)

    for item in apps:
        existing = db.scalar(
            select(Application).where(Application.package_name == item["package_name"])
        )
        raw_perms_json = json.dumps(item.get("permissions") or [])
        if existing:
            if existing.is_demo:
                continue
            existing.name = item["name"]
            existing.developer_name = item["developer_name"]
            existing.category = item["category"]
            existing.description = item["description"]
            existing.latest_version_name = item["latest_version_name"]
            existing.latest_version_code = item["latest_version_code"]
            existing.data_origin = "PUBLIC_CATALOG"
            existing.source_provider = "fdroid"
            existing.evidence_level = "fdroid_metadata"
            existing.permissions_status = item["permissions_status"]
            existing.raw_permissions_json = raw_perms_json
            existing.last_fetched_at = now
            app_row = existing
            updated += 1
        else:
            app_row = Application(
                package_name=item["package_name"],
                name=item["name"],
                developer_name=item["developer_name"],
                category=item["category"],
                description=item["description"],
                play_store_url=None,
                icon_accent="emerald",
                latest_version_name=item["latest_version_name"],
                latest_version_code=item["latest_version_code"],
                is_demo=False,
                data_origin="PUBLIC_CATALOG",
                source_provider="fdroid",
                evidence_level="fdroid_metadata",
                permissions_status=item["permissions_status"],
                raw_permissions_json=raw_perms_json,
                last_fetched_at=now,
            )
            db.add(app_row)
            db.flush()
            created += 1

        existing_ver_codes = {
            v.version_code
            for v in db.scalars(
                select(VersionHistory).where(VersionHistory.application_id == app_row.id)
            ).all()
        }
        for ver in item.get("versions") or []:
            if ver["version_code"] in existing_ver_codes:
                continue
            db.add(
                VersionHistory(
                    application_id=app_row.id,
                    version_name=ver["version_name"],
                    version_code=ver["version_code"],
                    released_note="Imported from official F-Droid repository metadata",
                    permissions_count=len(ver["permissions"]),
                    permissions_json=json.dumps(ver["permissions"]),
                    source_provider="fdroid",
                    is_demo=False,
                )
            )
            versions_added += 1

    db.commit()
    return {"created": created, "updated": updated, "versions_added": versions_added}


def main() -> int:
    parser = argparse.ArgumentParser(description="Import trimmed F-Droid catalog into PrivacyLens.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", type=Path, help="Local path to F-Droid index-v2.json")
    group.add_argument("--url", type=str, help="URL to F-Droid index-v2.json")
    parser.add_argument("--limit", type=int, default=250, help="Maximum number of apps to import")
    parser.add_argument("--max-versions", type=int, default=5, help="Max versions per app")
    args = parser.parse_args()

    if args.file:
        index_data = json.loads(args.file.read_text(encoding="utf-8"))
    else:
        req = urllib.request.Request(args.url, headers={"Accept-Encoding": "gzip"})
        with urllib.request.urlopen(req, timeout=240) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                raw = gzip.decompress(raw)
        index_data = json.loads(raw.decode("utf-8"))

    apps = parse_trimmed_fdroid_index(index_data, limit=args.limit, max_versions=args.max_versions)
    with SessionLocal() as db:
        stats = upsert_fdroid_apps(db, apps)
    print(f"F-Droid trimmed catalog import complete: {stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

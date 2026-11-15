"""Import UID-linked, sourced introduction text without editing master fruit fields."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit
from app.config import Settings, ROOT
from app.db import initialize


def import_descriptions(manifest: Path, database: Path, apply=False):
    rows = json.loads(manifest.read_text(encoding='utf8'))['records']
    seen, values = set(), []
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as db:
        for row in rows:
            uid = row['record_uid']
            if uid in seen:
                raise ValueError('Duplicate description UID')
            seen.add(uid)
            actual = db.execute('SELECT product_name FROM fruit_records WHERE record_uid=?', (uid,)).fetchone()
            if actual is None or actual[0] != row['expected_product_name']:
                raise ValueError('UID/product name mismatch: ' + uid)
            url = urlsplit(row['source_url'])
            if url.scheme not in ('https', 'http') or not url.hostname:
                raise ValueError('Description requires an HTTP(S) source')
            if not row['description'].strip() or not row['source_name'].strip() or not row.get('checked_at') or not row.get('scope'):
                raise ValueError('Missing description, provenance, scope or checked date')
            values.append((uid, row['description'], row['source_name'], row['source_url'], row['scope'], row['checked_at']))
    backup = None
    if apply:
        folder = ROOT / 'data/backups/descriptions'
        folder.mkdir(parents=True, exist_ok=True)
        backup = folder / (datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.db')
        with sqlite3.connect(database) as source, sqlite3.connect(backup) as target:
            source.backup(target)
        initialize(database)
        with sqlite3.connect(database) as db:
            db.execute('PRAGMA foreign_keys=ON')
            db.executemany('INSERT INTO fruit_descriptions VALUES (?,?,?,?,?,?) ON CONFLICT(record_uid) DO UPDATE SET description=excluded.description,source_name=excluded.source_name,source_url=excluded.source_url,scope=excluded.scope,checked_at=excluded.checked_at', values)
    return dict(records=len(values), applied=apply, backup=str(backup) if backup else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--apply', action='store_true', help='Back up database and apply; omitted means validation only')
    args = parser.parse_args()
    print(json.dumps(import_descriptions(args.manifest, Settings().db_path, args.apply), ensure_ascii=False))


if __name__ == '__main__':
    main()

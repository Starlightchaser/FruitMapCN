"""Build a separate trial database from the reviewed public sample, never overwrite a DB."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.db import connect
from app.months import parse_months

SAMPLE = ROOT / 'data' / 'sample' / 'fruits.sample.json'


def load_sample(output: Path, source: Path = SAMPLE) -> int:
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f'Refusing to overwrite existing database: {output}')
    payload = json.loads(source.read_text(encoding='utf-8'))
    if payload.get('format_version') != 1 or payload.get('dataset_kind') != 'reviewed_public_sample':
        raise ValueError('Unsupported sample format')
    rows = payload['records']
    if not rows or len({r['record_uid'] for r in rows}) != len(rows):
        raise ValueError('Sample must contain unique, nonempty record identities')
    for row in rows:
        if sorted(set(row['months'])) != parse_months(row['month_range_label']):
            raise ValueError('Month label and derived months disagree')
    output.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix='.sample-', suffix='.db', dir=output.parent)
    os.close(handle)
    temporary = Path(temporary)
    try:
        with connect(temporary) as db:
            db.executescript((ROOT / 'backend/app/schema.sql').read_text(encoding='utf-8'))
            for row in rows:
                record = {k: row[k] for k in (
                    'record_uid', 'category', 'product_name', 'name_type', 'full_origin',
                    'province', 'city', 'county', 'month_range_label', 'month_status',
                    'month_note', 'origin_source_name', 'origin_source_url',
                    'month_source_name', 'month_source_url', 'updated_at')}
                record['display_status'] = 'visible'
                record['content_hash'] = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()
                keys = ','.join(record)
                cursor = db.execute(f'INSERT INTO fruit_records ({keys}) VALUES ({",".join("?" for _ in record)})', list(record.values()))
                db.executemany('INSERT INTO fruit_record_months VALUES (?,?)', [(cursor.lastrowid, m) for m in row['months']])
                if row.get('variety_name'):
                    db.execute('''INSERT INTO fruit_curation
                        (record_uid,origin_display,province_display,county_display,variety_name,variety_scope,variety_source_name,variety_source_url)
                        VALUES (?,?,?,?,?,?,?,?)''', (row['record_uid'], row['full_origin'], row['province'], row['county'], row['variety_name'], row['variety_scope'], row['variety_source_name'], row['variety_source_url']))
                if row.get('description'):
                    d = row['description']
                    db.execute('INSERT INTO fruit_descriptions VALUES (?,?,?,?,?,?)', (row['record_uid'], d['description'], d['source_name'], d['source_url'], d['scope'], d['checked_at']))
        # Atomic publication with no replacement, including if another process created output meanwhile.
        os.link(temporary, output)
    finally:
        for path in (temporary, Path(str(temporary) + '-wal'), Path(str(temporary) + '-shm')):
            path.unlink(missing_ok=True)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'backend/data/sample.db')
    args = parser.parse_args()
    try:
        count = load_sample(args.output)
    except (FileExistsError, ValueError) as exc:
        parser.exit(1, str(exc) + '\n')
    print(f'Loaded {count} sample records into {args.output.resolve()}')
    print('To use this sample, set DATABASE_URL=sqlite:///backend/data/sample.db in your local .env.')


if __name__ == '__main__':
    main()

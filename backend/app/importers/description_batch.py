"""Export a small, read-only batch of records that still need sourced descriptions."""
import argparse
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys

from app.config import ROOT, Settings


def export_batch(database: Path, output: Path, limit: int = 10, offset: int = 0, batch_id: str = '', revisit_exported: bool = False) -> dict:
    if limit < 1 or offset < 0:
        raise ValueError('limit must be positive and offset must be non-negative')
    database = database.resolve()
    if not database.is_file():
        raise FileNotFoundError(database)
    output = output if output.is_absolute() else ROOT / output
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f'Batch input already exists: {output}')
    exported_uids = set()
    if not revisit_exported:
        for prior in output.parent.glob('input-*.json'):
            try:
                prior_data = json.loads(prior.read_text(encoding='utf-8'))
            except (OSError, json.JSONDecodeError):
                continue
            for item in prior_data.get('items', []):
                exported_uids.update(record.get('record_uid') for record in item.get('records', []))
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute('''
            SELECT r.record_uid, r.product_name, r.category, r.full_origin,
                   r.variety_name AS master_variety,
                   r.variety_source_name AS master_variety_source_name,
                   r.variety_source_url AS master_variety_source_url,
                   r.origin_source_name, r.origin_source_url,
                   r.month_source_name, r.month_source_url,
                   c.variety_name AS curated_variety,
                   c.variety_scope, c.variety_source_name AS curated_variety_source_name,
                   c.variety_source_url AS curated_variety_source_url,
                   d.record_uid AS described_uid
            FROM fruit_records r
            LEFT JOIN fruit_curation c ON c.record_uid=r.record_uid
            LEFT JOIN fruit_descriptions d ON d.record_uid=r.record_uid
            WHERE d.record_uid IS NULL
              AND r.record_uid IN (SELECT record_uid FROM fruit_catalog)
            ORDER BY r.id
        ''').fetchall()

    groups = {}
    for row in rows:
        item = dict(row)
        if item['record_uid'] in exported_uids:
            continue
        variety = item['curated_variety'] or item['master_variety'] or ''
        # Only explicitly recorded varieties are grouped; generic/local names stay UID-specific.
        key = ('variety', variety.strip()) if variety.strip() else ('uid', item['record_uid'])
        group = groups.setdefault(key, {
            'item_key': f'{key[0]}:{key[1]}',
            'category': item['category'],
            'variety_name': variety,
            'product_names': [],
            'records': [],
        })
        if item['product_name'] not in group['product_names']:
            group['product_names'].append(item['product_name'])
        sources = []
        for name_key, url_key in (
            ('origin_source_name', 'origin_source_url'),
            ('master_variety_source_name', 'master_variety_source_url'),
            ('curated_variety_source_name', 'curated_variety_source_url'),
            ('month_source_name', 'month_source_url'),
        ):
            if item[name_key] or item[url_key]:
                source = {'source_name': item[name_key], 'source_url': item[url_key]}
                if source not in sources:
                    sources.append(source)
        group['records'].append({
            'record_uid': item['record_uid'],
            'expected_product_name': item['product_name'],
            'full_origin': item['full_origin'],
            'variety_name': variety,
            'variety_scope': item['variety_scope'] or '',
            'existing_sources': sources,
        })

    selected = list(groups.values())[offset:offset + limit]
    payload = {
        'batch_id': batch_id or date.today().strftime('%Y%m%d'),
        'input_type': 'missing-description-records',
        'items_requested': limit,
        'offset': offset,
        'items': selected,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {'output': str(output), 'items': len(selected), 'records': sum(len(x['records']) for x in selected)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, default=10, help='distinct product/variety groups; default 10')
    parser.add_argument('--offset', type=int, default=0, help='skip this many distinct groups')
    parser.add_argument('--batch-id', default='')
    parser.add_argument('--revisit-exported', action='store_true', help='allow records from earlier input batches to be exported again')
    parser.add_argument('--output', type=Path, help='defaults to data/curation/description-batches/input-<batch-id>.json')
    args = parser.parse_args()
    batch_id = args.batch_id or date.today().strftime('%Y%m%d')
    output = args.output or Path('data/curation/description-batches') / f'input-{batch_id}.json'
    try:
        result = export_batch(Settings().db_path, output, args.limit, args.offset, batch_id, args.revisit_exported)
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()

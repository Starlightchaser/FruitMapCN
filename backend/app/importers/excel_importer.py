"""Only the final workbook's 水果产地主库 is imported; no HTML/JSON fallback."""
import argparse
import hashlib
import json
import re
import sqlite3
import unicodedata
from functools import lru_cache
from datetime import datetime, timezone
from pathlib import Path
from openpyxl import load_workbook
from app.config import Settings
from app.db import initialize, connect
from app.months import parse_months, month_status, normalize_month_label
from app.curation import curate
from app.normalization import classify_product

SHEET = '水果产地主库'
REQUIRED = ('水果类目', '品种/地方产品名', '产地完整名称', '上市月份区间', '月份依据类型')
DISPLAY = {'显示':'visible','待规范':'pending','不显示':'hidden','visible':'visible','pending':'pending','hidden':'hidden'}
NAME_TYPES = {'品种':'cultivar','地方产品名':'local_product','普通水果名':'generic','商品俗称':'trade_name','待确认':'pending',
              'cultivar':'cultivar','local_product':'local_product','generic':'generic','trade_name':'trade_name','pending':'pending'}


@lru_cache(maxsize=1)
def province_names():
    boundary=json.loads((Path(__file__).parents[2]/'assets/maps/datav-china.geojson').read_text('utf8'))
    return {f['properties']['name'] for f in boundary['features']}


def text(value) -> str:
    return str(value).strip() if value is not None else ''


def normalized(value: str) -> str:
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', value))


def normalize_row(row: dict) -> dict:
    category, product, origin = (text(row.get(k)) for k in REQUIRED[:3])
    if not all((category, product, origin)):
        raise ValueError('水果类目、产品名、完整产地不能为空')
    label, basis = text(row.get('上市月份区间')), text(row.get('月份依据类型'))
    months = parse_months(label)
    cold = '含冷藏' if '冷藏' in label else '含储藏' if '储藏' in label else ''
    status = month_status(basis + cold, months)
    if months and not basis:
        raise ValueError('月份已有值，但缺少月份依据类型')
    if '待补' in basis and months:
        raise ValueError('月份依据标为待补，但月份已有值，请人工核对')
    # Do not mislabel an origin-only official source as evidence for estimated months.
    source_name = text(row.get('产地-品种来源'))
    source_url = text(row.get('来源URL'))
    uid = text(row.get('记录UID')) or hashlib.sha256((normalized(product) + '\0' + normalized(origin)).encode()).hexdigest()[:32]
    display = DISPLAY.get(text(row.get('展示状态')) or '显示')
    name_type = NAME_TYPES.get(text(row.get('名称类型')) or '待确认')
    if display is None or name_type is None:
        raise ValueError('展示状态或名称类型不在允许值中')
    if product in ('水果','果蔬','瓜果') or category in ('水果（未细分）','果蔬（待确认）','待细分'):
        display = 'hidden'
    expected_category,known_category=classify_product(product,category)
    if display=='visible' and (not known_category or expected_category!=category):
        if text(row.get('展示状态')):
            raise ValueError('类目尚未规范，不能标为显示；请纠正类目或设为待规范')
        display='pending'
    if '展示状态' in row and display=='visible':
        # The reviewed workbook must hold one province per row, never a multi-region string.
        if text(row.get('省份')) not in province_names():
            raise ValueError('显示记录的省份必须为单个规范省名；多地先拆行')
    if '展示状态' in row and not text(row.get('记录UID')):
        raise ValueError('规范主表必须固定记录UID；新记录先用 app.maintenance new-uid 分配')
    notes = text(row.get('备注'))
    known_columns=set(REQUIRED)|{'记录UID','省份','市/州','县/区/旗（初步解析）','乡镇/村（原文）','月份数字（筛选用）',
        '月份说明','月份来源名称','月份来源URL','产地-品种来源','来源URL','记录状态','备注','展示状态','名称类型','具体品种','品种来源名称','品种来源URL'}
    extra={k:v for k,v in row.items() if k not in known_columns and text(v)}
    if extra:
        extra_note='额外信息：'+json.dumps(extra,ensure_ascii=False,sort_keys=True,default=str)
        if extra_note not in notes:
            notes='\n'.join(filter(None,(notes,extra_note)))
    if cold and cold not in notes:
        notes = '\n'.join(filter(None,(notes,cold)))
    record = dict(record_uid=uid, category=category, product_name=product, full_origin=origin,
        display_status=display,name_type=name_type,variety_name=text(row.get('具体品种')),
        variety_source_name=text(row.get('品种来源名称')),variety_source_url=text(row.get('品种来源URL')),
        province=text(row.get('省份')), city=text(row.get('市/州')), county=text(row.get('县/区/旗（初步解析）')),
        township_village=text(row.get('乡镇/村（原文）')), month_range_label=normalize_month_label(label), month_status=status,
        month_note=text(row.get('月份说明')) or basis or ('缺少可用月份，等待补充。' if status == 'pending' else '沿用来源记录，尚待进一步核验。'),
        origin_source_name=source_name, origin_source_url=source_url,
        month_source_name=text(row.get('月份来源名称')),
        month_source_url=text(row.get('月份来源URL')),
        source_status=text(row.get('记录状态')), source_note=notes, months=months)
    record['content_hash'] = hashlib.sha256(json.dumps(record, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return record


def import_workbook(path: Path, db_path: Path, dry_run: bool = False) -> dict:
    report = dict(total=0, valid=0, insert=0, update=0, unchanged=0, warning=0, error=0, warnings=[], errors=[], committed=False)
    records, seen = [], set()
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        if SHEET not in book.sheetnames:
            raise ValueError(f'缺少工作表：{SHEET}')
        values = iter(book[SHEET].values)
        headers = [text(x) for x in next(values)]
        if len(headers) != len(set(headers)) or not set(REQUIRED).issubset(headers):
            raise ValueError('列名重复或缺少必要列：' + ', '.join(set(REQUIRED) - set(headers)))
        for index, cells in enumerate(values, start=2):
            if not any(x is not None for x in cells):
                continue
            report['total'] += 1
            try:
                record = normalize_row(dict(zip(headers, cells)))
                if record['record_uid'] in seen:
                    raise ValueError('同一产品与产地重复，或记录UID重复；请合并来源后重新导入')
                seen.add(record['record_uid'])
                records.append(record)
                report['valid'] += 1
                if record['month_status'] == 'estimated':
                    report['warnings'].append({'row': index, 'code': 'estimated_month', 'message': '月份为估算，未升级核验状态'})
            except ValueError as exc:
                report['errors'].append({'row': index, 'message': str(exc)})
    finally:
        book.close()
    # An in-memory copy makes dry-run genuinely read-only, including no WAL side effects.
    memory = sqlite3.connect(':memory:')
    memory.row_factory = sqlite3.Row
    if db_path.exists():
        with sqlite3.connect(db_path.as_uri() + '?mode=ro', uri=True) as original:
            original.backup(memory)
    else:
        memory.executescript(Path(__file__).parents[1].joinpath('schema.sql').read_text(encoding='utf-8'))
    for record in records:
        old = memory.execute('SELECT content_hash FROM fruit_records WHERE record_uid=?', (record['record_uid'],)).fetchone()
        report['insert' if old is None else 'unchanged' if old['content_hash'] == record['content_hash'] else 'update'] += 1
    report['warning'], report['error'] = len(report['warnings']), len(report['errors'])
    memory.close()
    if dry_run or report['error']:
        return report
    initialize(db_path)
    with connect(db_path) as db:
        db.execute('BEGIN IMMEDIATE')
        now = datetime.now(timezone.utc).isoformat()
        for record in records:
            old = db.execute('SELECT id,content_hash FROM fruit_records WHERE record_uid=?', (record['record_uid'],)).fetchone()
            if old and old['content_hash'] == record['content_hash']:
                continue
            values = {k: v for k, v in record.items() if k != 'months'}
            values['updated_at'] = now
            columns = ','.join(values)
            update = ','.join(f'{k}=excluded.{k}' for k in values if k != 'record_uid')
            db.execute(f'INSERT INTO fruit_records ({columns}) VALUES ({",".join("?" for _ in values)}) ON CONFLICT(record_uid) DO UPDATE SET {update}', tuple(values.values()))
            record_id = db.execute('SELECT id FROM fruit_records WHERE record_uid=?', (record['record_uid'],)).fetchone()['id']
            db.execute('DELETE FROM fruit_record_months WHERE record_id=?', (record_id,))
            db.executemany('INSERT INTO fruit_record_months VALUES (?,?)', [(record_id, m) for m in record['months']])
        # Refresh trusted exact matches. An absent or ambiguous county stays unresolved.
        db.execute("UPDATE fruit_records SET county_code=NULL,longitude=NULL,latitude=NULL,coordinate_system=NULL,geo_status='unresolved'")
        db.execute('''UPDATE fruit_records SET
            county_code=c.county_code, longitude=c.longitude, latitude=c.latitude,
            coordinate_system=c.coordinate_system,geo_status='resolved'
            FROM county_locations c WHERE fruit_records.province=c.province AND fruit_records.county=c.county
            AND instr(fruit_records.full_origin,c.province)>0 AND instr(fruit_records.full_origin,c.county)>0''')
        report['curation'] = curate(db)
    report['committed'] = True
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--database', type=Path, default=Settings().db_path)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = import_workbook(args.file.resolve(), args.database.resolve(), args.dry_run)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('warnings','errors')} | {'errors': report['errors']}, ensure_ascii=False, indent=2))
    raise SystemExit(1 if report['error'] else 0)


if __name__ == '__main__':
    main()

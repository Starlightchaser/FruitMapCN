import json
import sqlite3
from app.queries import Filters, administrative_points, records
from app import queries
from app.importers.description_batch import export_batch
from app.importers.description_importer import import_descriptions


def test_descriptions_remain_empty_until_sourced_and_discovery_interleaves(database):
    with sqlite3.connect(database) as db:
        db.row_factory = sqlite3.Row
        first = db.execute('SELECT * FROM fruit_records ORDER BY id LIMIT 1').fetchone()
        db.execute('INSERT INTO fruit_descriptions VALUES (?,?,?,?,?,?)', (first['record_uid'], '测试简介', '正式资料', 'https://example.org/description', '品种一般特征', '2026-11-15'))
        result = records(db, Filters(), 1, 30, 'discovery')['items']
        assert next(row for row in result if row['id'] == first['id'])['description'] == '测试简介'
        assert all(row['description'] == '' for row in result if row['id'] != first['id'])
        assert records(db, Filters(), 1, 30, 'discovery')['items'] == result


def test_reference_centers_require_exact_unique_names_and_preserve_unresolved(database, monkeypatch):
    monkeypatch.setattr(queries, '_administrative_centers', lambda stamp: [
        dict(province='测试省', city='测试市', name='甲县', level='district', code='999999', center=[100, 30]),
    ])
    with sqlite3.connect(database) as db:
        db.row_factory = sqlite3.Row
        points, missing = administrative_points(db, *Filters().sql())
        assert len(points) == 1 and points[0]['record_count'] == 2 and missing == 1
        assert points[0]['categories'] == 2
        assert points[0]['coordinate_system'] == 'DATAV_SOURCE'
        assert db.execute("SELECT COUNT(*) FROM fruit_records WHERE geo_status='unresolved'").fetchone()[0] == 3
        points, missing = administrative_points(db, *Filters(month=10).sql())
        assert points[0]['record_count'] == 2 and missing == 0


def test_description_import_previews_without_writing_and_rejects_name_mismatch(database, tmp_path):
    import pytest
    with sqlite3.connect(database) as db:
        uid, name = db.execute('SELECT record_uid,product_name FROM fruit_records LIMIT 1').fetchone()
    row = dict(record_uid=uid, expected_product_name=name, description='示例简介', source_name='来源', source_url='https://example.org', scope='品种资料', checked_at='2026-11-15')
    path = tmp_path / 'descriptions.json'
    path.write_text(json.dumps(dict(records=[row])), encoding='utf8')
    before = database.read_bytes()
    assert import_descriptions(path, database)['applied'] is False
    assert database.read_bytes() == before
    row['expected_product_name'] = '错误名称'
    path.write_text(json.dumps(dict(records=[row])), encoding='utf8')
    with pytest.raises(ValueError, match='mismatch'):
        import_descriptions(path, database, True)
    assert database.read_bytes() == before


def test_description_batch_exports_only_missing_records(database, tmp_path):
    with sqlite3.connect(database) as db:
        uid, = db.execute('SELECT record_uid FROM fruit_records ORDER BY id LIMIT 1').fetchone()
        db.execute('INSERT INTO fruit_descriptions VALUES (?,?,?,?,?,?)', (uid, '已有简介', '来源', 'https://example.org', '品种资料', '2026-11-15'))
    output = tmp_path / 'input-test.json'
    result = export_batch(database, output, limit=10, batch_id='test')
    payload = json.loads(output.read_text(encoding='utf-8'))
    exported_uids = [record['record_uid'] for item in payload['items'] for record in item['records']]
    assert result['items'] == 2
    assert result['records'] == 2
    assert uid not in exported_uids
    assert payload['batch_id'] == 'test'
    next_result = export_batch(database, tmp_path / 'input-next.json', limit=10, batch_id='next')
    assert next_result['items'] == 0

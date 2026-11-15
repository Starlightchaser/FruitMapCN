import sqlite3
import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from app.months import parse_months,normalize_month_label
from app.normalization import classify_product,build_vocabulary,split_regions
from app.importers.excel_importer import import_workbook,normalize_row
from app.db import initialize,connect
from app.config import Settings
from app.main import create_app


@pytest.mark.parametrize('label,canonical,months',[
    ('11月—次年2月','11-2月',[1,2,11,12]),
    ('12月至翌年3月','12-3月',[1,2,3,12]),
    ('1-6月、8-12月','1-6月、8-12月',[1,2,3,4,5,6,8,9,10,11,12]),
    ('全年（含冷藏）','1-12月',list(range(1,13))),
])
def test_canonical_months_keep_wrapping_and_gaps(label,canonical,months):
    assert normalize_month_label(label)==canonical
    assert parse_months(label)==months


def test_derived_months_ignore_stale_spreadsheet_numbers(source,database):
    book=load_workbook(source);book.active['H2']='11月—次年2月';book.active['I2']='stale';book.save(source)
    assert import_workbook(source,database)['error']==0
    with connect(database,True) as db:
        assert [r[0] for r in db.execute('SELECT month FROM fruit_record_months WHERE record_id=1 ORDER BY month')]==[1,2,11,12]
    assert import_workbook(source,database)['unchanged']==3


def test_cold_storage_keeps_months_without_claiming_verified():
    r=normalize_row({'水果类目':'苹果','品种/地方产品名':'苹果','产地完整名称':'山东省',
                     '上市月份区间':'11月—次年2月（含冷藏）','月份依据类型':'已有来源'})
    assert r['months']==[1,2,11,12] and r['month_status']=='estimated'
    assert '含冷藏' in r['source_note'] and r['month_range_label']=='11-2月'


@pytest.mark.parametrize('name,old,expected',[
    ('猕猴桃','桃','猕猴桃'),('樱桃','桃','樱桃'),('桃形李','桃','李'),
    ('油柑','油柑','余甘子'),('青梅','梅/橄榄类','梅'),('橄榄','梅/橄榄类','橄榄'),
    ('白梨瓜','瓜类水果','甜瓜'),('红颜/奶油草莓','草莓','草莓'),
])
def test_specific_names_precede_ambiguous_suffixes(name,old,expected):
    assert classify_product(name,old)[0]==expected


def test_two_levels_of_city_and_same_province_splitting():
    row=dict(full_origin='甘肃省酒泉市玉门市清泉乡跃进村',province='甘肃省',city='酒泉市玉门市',county='')
    region=split_regions(row,['甘肃省'],build_vocabulary([row]))[0]
    assert (region['province'],region['city'],region['county'],region['township_village'])==('甘肃省','酒泉市','玉门市','清泉乡跃进村')
    row=dict(full_origin='浙江慈溪、余姚',province='浙江慈溪、余姚',city='',county='慈溪市 / 余姚市')
    regions=split_regions(row,['浙江省'],({'宁波市'},{'慈溪市','余姚市'}))
    assert [r['county'] for r in regions]==['慈溪市','余姚市']
    assert all(r['city']=='' for r in regions)  # Do not invent the absent prefecture.


def test_city_names_with_town_characters_and_dirty_county_vocabulary():
    rows=[dict(full_origin='江苏省镇江市句容市白兔镇唐庄村',province='江苏省',city='镇江市句容市',county=''),
          dict(full_origin='江苏省南京市溧水区东屏街道长乐社区',province='江苏省',city='南京市',county='溧水区东屏街道长乐社区')]
    vocabulary=build_vocabulary(rows)
    a=split_regions(rows[0],['江苏省'],vocabulary)[0]
    b=split_regions(rows[1],['江苏省'],vocabulary)[0]
    assert (a['city'],a['county'])==('镇江市','句容市')
    assert (b['county'],b['township_village'])==('溧水区','东屏街道长乐社区')


def test_short_prefecture_does_not_override_a_longer_attested_spelling():
    rows=[dict(full_origin='江西省抚州市南丰县市山镇',province='江西省',city='抚州',county='南丰县')]
    p=split_regions(rows[0],['江西省'],build_vocabulary(rows))[0]
    assert (p['city'],p['county'])==('抚州市','南丰县')


def test_town_containing_city_character_is_not_a_second_city():
    row=dict(full_origin='四川省自贡市富顺县狮市镇',province='四川省',city='自贡市',county='富顺县')
    p=split_regions(row,['四川省'],build_vocabulary([row]))[0]
    assert (p['city'],p['county'],p['township_village'])==('自贡市','富顺县','狮市镇')


def test_hidden_and_pending_are_absent_from_all_public_queries(source,database,tmp_path):
    with connect(database,True) as db:
        uids=[r[0] for r in db.execute('SELECT record_uid FROM fruit_records ORDER BY id')]
    book=load_workbook(source);book.active['O1']='展示状态';book.active['O2']='不显示';book.active['O3']='待规范';book.active['O4']='显示';book.active['D4']='广东省'
    book.active['P1']='记录UID'
    for index,uid in enumerate(uids,2):book.active.cell(index,16,uid)
    book.save(source)
    assert import_workbook(source,database)['error']==0
    config=Settings(database_url='sqlite:///'+str(database),frontend_dist=tmp_path/'dist',rate_limit=1000)
    with TestClient(create_app(config)) as client:
        assert client.get('/api/records').json()['total']==1
        assert client.get('/api/summary').json()['total']==1
        assert client.get('/api/map-points').json()['total_count']==1
        assert client.get('/api/records/1').status_code==404
        assert client.get('/api/records/2').status_code==404
        assert client.get('/api/filters').json()['categories']==['柑橘']
    with connect(database,True) as db:
        assert db.execute('SELECT COUNT(*) FROM fruit_records').fetchone()[0]==3


def test_v2_migration_keeps_ids_and_existing_values(tmp_path):
    database=tmp_path/'old.db'
    with sqlite3.connect(database) as db:
        # Actual old schema with no new columns, independent of the new schema file.
        db.executescript('''CREATE TABLE fruit_records(id INTEGER PRIMARY KEY,record_uid TEXT UNIQUE,content_hash TEXT,
            category TEXT,product_name TEXT,full_origin TEXT,province TEXT,city TEXT,county TEXT,township_village TEXT,
            county_code TEXT,longitude REAL,latitude REAL,coordinate_system TEXT,geo_status TEXT,
            month_range_label TEXT,month_status TEXT,month_note TEXT,origin_source_name TEXT,origin_source_url TEXT,
            month_source_name TEXT,month_source_url TEXT,source_status TEXT,source_note TEXT,updated_at TEXT);
            INSERT INTO fruit_records(id,record_uid,product_name) VALUES(7,'stable','old name'); PRAGMA user_version=2;''')
    initialize(database)
    with connect(database,True) as db:
        row=db.execute('SELECT id,record_uid,product_name,display_status FROM fruit_records').fetchone()
        assert tuple(row)==(7,'stable','old name','pending')
        assert db.execute('PRAGMA user_version').fetchone()[0]==3


def test_unreviewed_classification_cannot_be_declared_visible():
    with pytest.raises(ValueError,match='类目尚未规范'):
        normalize_row({'水果类目':'桃','品种/地方产品名':'猕猴桃','产地完整名称':'四川省','省份':'四川省',
                       '上市月份区间':'待补','月份依据类型':'待补','展示状态':'显示'})


def test_unexpected_columns_are_retained_as_named_information():
    r=normalize_row({'水果类目':'苹果','品种/地方产品名':'苹果','产地完整名称':'山东省',
                     '上市月份区间':'待补','月份依据类型':'待补','海拔原文':'海拔约500米'})
    assert '海拔原文' in r['source_note'] and '海拔约500米' in r['source_note']


def test_reviewed_master_does_not_generate_a_name_dependent_uid():
    with pytest.raises(ValueError,match='固定记录UID'):
        normalize_row({'水果类目':'苹果','品种/地方产品名':'苹果','产地完整名称':'山东省','省份':'山东省',
                       '上市月份区间':'待补','月份依据类型':'待补','展示状态':'显示'})


def test_merged_detail_preserves_distinct_source_urls(source,database,tmp_path):
    book=load_workbook(source);cells=[c.value for c in book.active[2]]
    cells[2]='测试省测试市甲县三村';cells[6]='三村';cells[11]='https://example.org/second-origin'
    book.active.append(cells);book.save(source)
    assert import_workbook(source,database)['curation']['merged_duplicates']==1
    with TestClient(create_app(Settings(database_url='sqlite:///'+str(database),frontend_dist=tmp_path/'dist'))) as client:
        data=client.get('/api/records/1').json()
        urls={s['url'] for s in data['sources'] if s['attribute']=='产地'}
        assert urls=={'https://example.org/origin','https://example.org/second-origin'}

import math
import sqlite3
import json
from pathlib import Path
from functools import lru_cache
from typing import Optional
from dataclasses import dataclass


@dataclass(frozen=True)
class Filters:
    month: Optional[int] = None
    category: str = ''
    province: str = ''
    county: str = ''
    county_code: str = ''
    month_status: str = ''
    q: str = ''
    taste: str = ''

    def sql(self) -> tuple[str, list]:
        clauses, args = ['1=1'], []
        for key in ('category', 'province', 'county', 'county_code', 'month_status'):
            value = getattr(self, key)
            if value:
                clauses.append(f'r.{key}=?')
                args.append(value)
        if self.month is not None:
            clauses.append('EXISTS (SELECT 1 FROM fruit_record_months m WHERE m.record_id=r.id AND m.month=?)')
            args.append(self.month)
        if self.taste == 'documented':
            clauses.append("r.taste_profile!=''")
        elif self.taste:
            clauses.append('r.taste_tags LIKE ?')
            args.append('%|' + self.taste + '|%')
        if self.q.strip():
            pattern = '%' + self.q.strip().replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
            clauses.append("(r.product_name LIKE ? ESCAPE '\\' OR r.full_origin LIKE ? ESCAPE '\\' OR r.category LIKE ? ESCAPE '\\' OR r.variety_name LIKE ? ESCAPE '\\' OR r.taste_profile LIKE ? ESCAPE '\\')")
            args.extend([pattern] * 5)
        return ' AND '.join(clauses), args


CARD_FIELDS = '''id,category,product_name,full_origin,province,city,county,month_range_label,month_status,month_note,origin_source_name,geo_status,variety_name,variety_scope,taste_profile,taste_tags,taste_scope,merged_count,
 COALESCE((SELECT description FROM fruit_descriptions d WHERE d.record_uid=r.record_uid),'') description,
 COALESCE((SELECT source_name FROM fruit_descriptions d WHERE d.record_uid=r.record_uid),'') description_source_name,
 COALESCE((SELECT source_url FROM fruit_descriptions d WHERE d.record_uid=r.record_uid),'') description_source_url'''
DETAIL_FIELDS = CARD_FIELDS + ',record_uid,display_status,name_type,county_code,township_village,source_status,source_note,origin_source_url,month_source_name,month_source_url,updated_at,variety_source_name,variety_source_url,taste_source_name,taste_source_url,checked_at'


def records(db: sqlite3.Connection, filters: Filters, page: int, page_size: int, sort: str) -> dict:
    where, args = filters.sql()
    total = db.execute('SELECT COUNT(*) FROM fruit_catalog r WHERE ' + where, args).fetchone()[0]
    order = {'discovery': "ROW_NUMBER() OVER (PARTITION BY COALESCE(NULLIF(r.variety_name,''),r.product_name) ORDER BY r.id),CASE WHEN EXISTS(SELECT 1 FROM fruit_descriptions d WHERE d.record_uid=r.record_uid) THEN 0 WHEN r.taste_profile!='' THEN 1 ELSE 2 END,((r.id*1103515245+12345)%2147483647),r.id", 'default': 'r.category,r.product_name,r.id', 'name': 'r.product_name,r.id', 'updated': 'r.updated_at DESC,r.id', 'status': "CASE r.month_status WHEN 'verified' THEN 0 WHEN 'sourced' THEN 1 WHEN 'estimated' THEN 2 ELSE 3 END,r.id"}[sort]
    items = db.execute(f'SELECT {CARD_FIELDS} FROM fruit_catalog r WHERE {where} ORDER BY {order} LIMIT ? OFFSET ?', [*args, page_size, (page - 1) * page_size]).fetchall()
    return dict(items=[dict(x) for x in items], total=total, page=page, page_size=page_size, total_pages=math.ceil(total / page_size))


def summary(db: sqlite3.Connection, filters: Filters) -> dict:
    where, args = filters.sql()
    result = dict(db.execute(f'''SELECT COUNT(*) total,COUNT(DISTINCT category) categories,
        COUNT(DISTINCT CASE WHEN county!='' THEN province||char(31)||county END) counties,
        COALESCE(SUM(month_status='estimated'),0) estimated,
        COALESCE(SUM(month_status='sourced'),0) sourced,COALESCE(SUM(month_status='verified'),0) verified,
        COALESCE(SUM(month_status='pending'),0) pending,
        COALESCE(SUM(geo_status='unresolved'),0) unresolved,
        COALESCE(SUM(geo_status='resolved'),0) resolved,
        COALESCE(SUM(taste_profile!=''),0) taste_records,
        COALESCE(SUM(variety_name!=''),0) variety_records FROM fruit_catalog r WHERE {where}''', args).fetchone())
    result['distribution'] = [dict(x) for x in db.execute(f'SELECT category,COUNT(*) count FROM fruit_catalog r WHERE {where} GROUP BY category ORDER BY count DESC,category', args)]
    return result


def map_points(db: sqlite3.Connection, filters: Filters) -> dict:
    where, args = filters.sql()
    points = db.execute(f'''SELECT county_code,county,province,longitude,latitude,coordinate_system,
      COUNT(*) record_count,SUM(month_status='estimated') estimated_count,
      SUM(month_status='sourced') sourced_count,SUM(month_status='verified') verified_count,
      SUM(month_status='pending') pending_count FROM fruit_catalog r
      WHERE {where} AND geo_status='resolved' GROUP BY county_code ORDER BY county_code''', args).fetchall()
    unresolved = db.execute(f"SELECT COUNT(*) FROM fruit_catalog r WHERE {where} AND geo_status='unresolved'", args).fetchone()[0]
    provinces = [dict(row) for row in db.execute(f'''SELECT province,COUNT(*) record_count,
      SUM(month_status='estimated') estimated_count,SUM(month_status='sourced') sourced_count,
      SUM(month_status='verified') verified_count,SUM(month_status='pending') pending_count
      FROM fruit_catalog r WHERE {where} GROUP BY province ORDER BY record_count DESC,province''', args)]
    for row in provinces:
        row['distribution'] = [dict(x) for x in db.execute(f'SELECT category,COUNT(*) count FROM fruit_catalog r WHERE {where} AND province=? GROUP BY category ORDER BY count DESC,category', [*args, row['province']])]
        row['categories'] = len(row['distribution'])
    reference_points, reference_unmatched = administrative_points(db, where, args)
    return dict(points=[dict(x) for x in points], unresolved_count=unresolved,
                administrative_points=reference_points, administrative_unmatched_count=reference_unmatched,
                province_aggregates=provinces, total_count=sum(row['record_count'] for row in provinces))


@lru_cache(maxsize=1)
def _administrative_centers(stamp):
    path = Path(__file__).resolve().parents[1] / 'assets/maps/datav-localities.json'
    return json.loads(path.read_text('utf8'))['centers']


def administrative_points(db, where, args):
    """Exact administrative name matching, separate from verified orchard/record coordinates."""
    path = Path(__file__).resolve().parents[1] / 'assets/maps/datav-localities.json'
    if not path.exists():
        count = db.execute(f'SELECT COUNT(*) FROM fruit_catalog r WHERE {where}', args).fetchone()[0]
        return [], count
    index = {}
    for center in _administrative_centers(path.stat().st_mtime_ns):
        index.setdefault((center['province'], center['name']), []).append(center)
    groups, unmatched = {}, 0
    rows = db.execute(f'SELECT province,city,county,category,month_status FROM fruit_catalog r WHERE {where}', args)
    for row in rows:
        names = [row['county']] if row['county'] else [row['city']]
        candidates = index.get((row['province'], names[0]), [])
        if row['city'] and len(candidates) > 1:
            candidates = [c for c in candidates if c['city'] == row['city']]
        if len(candidates) != 1:
            unmatched += 1
            continue
        center = candidates[0]
        code = center['code']
        if code not in groups:
            groups[code] = dict(county_code=code, county=center['name'], city=center['city'], province=center['province'], longitude=center['center'][0], latitude=center['center'][1], coordinate_system='DATAV_SOURCE', level='city' if center['level'] == 'city' else 'county', location_basis='行政区中心', record_count=0, estimated_count=0, sourced_count=0, verified_count=0, pending_count=0, distribution={})
        point = groups[code]
        point['record_count'] += 1
        point[row['month_status'] + '_count'] += 1
        point['distribution'][row['category']] = point['distribution'].get(row['category'], 0) + 1
    for point in groups.values():
        point['distribution'] = [dict(category=k, count=v) for k, v in sorted(point['distribution'].items(), key=lambda item: (-item[1], item[0]))]
        point['categories'] = len(point['distribution'])
    return sorted(groups.values(), key=lambda p: p['county_code']), unmatched

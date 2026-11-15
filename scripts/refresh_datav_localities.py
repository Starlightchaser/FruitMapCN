"""Cache DataV administrative centers separately from verified fruit locations."""
import concurrent.futures
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://geo.datav.aliyun.com/areas_v3/bound/'
CACHE = ROOT / '.runtime' / 'datav-localities'


def fetch(code):
    url = BASE + str(code) + '_full.json'
    cache = CACHE / (str(code) + '.json')
    if cache.exists():
        raw = cache.read_bytes()
    else:
        req = urllib.request.Request(url, headers={'User-Agent': 'FruitMap/0.1', 'Referer': 'https://datav.aliyun.com/'})
        with urllib.request.urlopen(req, timeout=35) as response:
            raw = response.read(12_000_001)
        if len(raw) > 12_000_000:
            raise ValueError('Unexpected response size')
        cache.write_bytes(raw)
    data = json.loads(raw)
    if data.get('type') != 'FeatureCollection':
        raise ValueError('Invalid FeatureCollection')
    return data['features'], dict(url=url, sha256=hashlib.sha256(raw).hexdigest())


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    national = json.loads((ROOT / 'backend/assets/maps/datav-china.geojson').read_text('utf8'))
    provinces = [f['properties'] for f in national['features'] if f['properties'].get('name')]
    centers, sources, errors = [], [], []

    def process(province):
        name = province['name']
        features, source = fetch(province['adcode'])
        local, provenance, failed = [], [source], []
        for feature in features:
            city = feature['properties']
            center = city.get('center') or city.get('centroid')
            if center:
                local.append(dict(province=name, city=city['name'] if city.get('level') == 'city' else '', name=city['name'], level=city.get('level', 'district'), code=str(city['adcode']), center=center))
            if city.get('level') == 'city':
                try:
                    children, child_source = fetch(city['adcode'])
                    provenance.append(child_source)
                    for child in children:
                        p = child['properties']
                        point = p.get('center') or p.get('centroid')
                        if point:
                            local.append(dict(province=name, city=city['name'], name=p['name'], level=p.get('level', 'district'), code=str(p['adcode']), center=point))
                except Exception as exc:
                    failed.append(dict(code=city['adcode'], error=str(exc)))
        return local, provenance, failed

    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        tasks = {pool.submit(process, p): p for p in provinces}
        for task in concurrent.futures.as_completed(tasks):
            try:
                local, provenance, failed = task.result()
                centers.extend(local); sources.extend(provenance); errors.extend(failed)
            except Exception as exc:
                errors.append(dict(code=tasks[task]['adcode'], error=str(exc)))
    centers.sort(key=lambda x: x['code'])
    result = dict(source=BASE, retrieved_at=datetime.now(timezone.utc).isoformat(), purpose='Administrative reference centers; not orchard locations or verified fruit coordinates', coordinate_reference='DataV source coordinates; datum not asserted', centers=centers, sources=sources, errors=errors)
    if not centers:
        raise RuntimeError('No centers retrieved; existing asset preserved')
    target = ROOT / 'backend/assets/maps/datav-localities.json'
    target.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')), encoding='utf8')
    print(json.dumps(dict(centers=len(centers), sources=len(sources), errors=errors), ensure_ascii=True))


if __name__ == '__main__':
    main()

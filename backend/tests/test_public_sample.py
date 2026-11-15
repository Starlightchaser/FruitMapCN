"""The public trial must exercise real queries without modifying an existing database."""
import importlib.util
from pathlib import Path
import sqlite3
import pytest
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('sample_loader', ROOT / 'scripts/load_sample.py')
loader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loader)


def test_public_sample_queries_and_refuses_overwrite(tmp_path):
    path = tmp_path / 'sample.db'
    assert loader.load_sample(path) == 24
    before = path.read_bytes()
    with pytest.raises(FileExistsError):
        loader.load_sample(path)
    assert path.read_bytes() == before
    config = Settings(database_url='sqlite:///' + str(path), private_mode=False, env='development', map_provider='datav', rate_limit=1000)
    with TestClient(create_app(config)) as client:
        assert client.get('/api/summary').json()['total'] == 24
        listing = client.get('/api/records?month=11&sort=discovery&page_size=6').json()
        assert listing['items'] and len(listing['items']) <= 6
        detail = client.get(f"/api/records/{listing['items'][0]['id']}").json()
        assert detail['sources']
        points = client.get('/api/map-points?province=陕西省&month=11').json()
        assert points['administrative_points'][0]['record_count'] == 2
        assert client.get('/data/sample/fruits.sample.json').status_code == 404
    with sqlite3.connect(path) as db:
        assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        assert not db.execute('PRAGMA foreign_key_check').fetchall()


def test_release_allows_only_explicit_sample_paths():
    spec = importlib.util.spec_from_file_location('release_audit', ROOT / 'scripts/check_release.py')
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    assert audit.allowed('data/sample/fruits.sample.json')
    assert audit.allowed('data/sample/README.md')
    for path in ('data/sample/fruit.db', 'data/sample/full.json', 'data/imports/master.xlsx',
                 'backend/data/sample.db', '.env', 'FruitMap.exe', 'docs/DATA-MANAGEMENT.md'):
        assert not audit.allowed(path)

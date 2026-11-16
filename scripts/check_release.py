"""Audit the staged Git tree or source ZIP; only the reviewed sample may contain records."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = {
    '.editorconfig', '.env.example', '.gitignore', '.gitattributes', 'AGENTS.md',
    'README.md', 'CMD-GUIDE.md', 'CHANGELOG.md', 'Start-FruitMap.cmd', 'Start-FruitMap.ps1',
}
DOCS = {'USER-GUIDE.md', 'DATA-ENGINEERING.md', 'PRODUCT-ANALYSIS.md', 'REFERENCE-CASES.md', 'DEVELOPMENT.md', 'MAP-NOTES.md'}
DIAGRAMS = {'data-architecture.json', 'data-architecture.svg', 'data-architecture.png',
            'source-to-record.json', 'source-to-record.svg', 'source-to-record.png', 'render.py',
            'product-reasoning.json', 'product-reasoning.svg', 'product-reasoning.png',
            'consumer-journey.json', 'consumer-journey.svg', 'consumer-journey.png'}
SHOTS = {'01-overview.jpg', '02-season.jpg', '03-detail.jpg', '04-national.jpg',
         '05-overview-20261115.jpg', '06-region-20261115.jpg',
         '07-filters-20261115.jpg', '08-detail-20261115.jpg',
         'demo-01-map-zoom.gif', 'demo-02-zhejiang-november.gif',
         'demo-03-linhai-detail.gif'}
SAMPLE_PATH = 'data/sample/fruits.sample.json'


def allowed(path):
    parts = PurePosixPath(path).parts
    if not parts or '..' in parts or path.startswith('/') or '\\' in path:
        return False
    if re.search(r'\.(db(?:-\w+)?|sqlite\w*|xlsx?|docx?|csv|zip)$', path, re.I):
        return path == 'data/county-locations.example.csv'
    if any(p in {'.git', '.venv', 'node_modules', 'dist', '__pycache__', '.pytest_cache'}
           or p.endswith('.egg-info') for p in parts):
        return False
    if path in ROOT_FILES:
        return True
    if path in {SAMPLE_PATH, 'data/sample/README.md', 'data/imports/.gitkeep', 'data/curation/evidence.example.json',
                'data/county-locations.example.csv'}:
        return True
    if len(parts) == 2 and parts[0] == 'docs':
        return parts[1] in DOCS
    if len(parts) == 3 and parts[:2] == ('docs', 'screenshots'):
        return parts[2] in SHOTS
    if len(parts) == 3 and parts[:2] == ('docs', 'diagrams'):
        return parts[2] in DIAGRAMS
    if path in {'backend/pyproject.toml', 'backend/requirements.lock.txt',
                'backend/assets/maps/datav-china.geojson', 'backend/assets/maps/datav-china.source.json',
                'backend/assets/maps/datav-localities.json'}:
        return True
    if parts[0] == 'backend' and len(parts) > 2 and parts[1] in {'app', 'tests'}:
        return path.endswith(('.py', '.sql'))
    if parts[0] == 'frontend':
        if len(parts) == 5 and parts[:4] == ('frontend', 'src', 'assets', 'fruit-icons'):
            return bool(re.fullmatch(r'[a-z-]+\.svg', parts[4])) or parts[4] in {'provenance.json', 'LICENSE-GRAPHICS.txt'}
        if len(parts) > 2 and parts[1] == 'src':
            return path.endswith(('.ts', '.tsx', '.mjs', '.css'))
        return len(parts) == 2 and parts[1] in {
            'index.html', 'package.json', 'pnpm-lock.yaml', 'pnpm-workspace.yaml',
            '.npmrc', '.prettierrc.json', 'tsconfig.json', 'vite.config.ts',
        }
    return (len(parts) == 2 and parts[0] == 'scripts' and path.endswith('.py')) or path in {
        'scripts/FruitMapLauncher.cs', 'scripts/Build-Launcher.ps1'}


def inspect(entries):
    errors = []
    for path, content in entries:
        if not allowed(path):
            errors.append('Disallowed release path: ' + path)
            continue
        if path == 'data/curation/evidence.example.json':
            if json.loads(content) != {'records': [], 'profiles': [], 'name_extractions': {}}:
                errors.append('Evidence example must stay empty')
        if path == SAMPLE_PATH:
            data = json.loads(content)
            rows = data.get('records', [])
            keys = {'record_uid','category','product_name','name_type','full_origin','province','city','county',
                    'month_range_label','month_status','month_note','origin_source_name','origin_source_url',
                    'month_source_name','month_source_url','updated_at','variety_name','variety_scope',
                    'variety_source_name','variety_source_url','months','description'}
            if data.get('dataset_kind') != 'reviewed_public_sample' or len(rows) != 24 or len({r.get('record_uid') for r in rows}) != 24:
                errors.append('Public sample must be the reviewed 24-record snapshot')
            for row in rows:
                if set(row) - keys:
                    errors.append('Unreviewed field in public sample')
                if row.get('description') and set(row['description']) != {'description','source_name','source_url','scope','checked_at'}:
                    errors.append('Unreviewed description fields in public sample')
        if path.endswith('.gif'):
            if not content.startswith((b'GIF87a', b'GIF89a')):
                errors.append('Invalid GIF signature in: ' + path)
            continue
        if path.endswith(('.png', '.jpg', '.geojson')):
            continue
        value = content.decode('utf-8-sig')
        if path.endswith('.svg') and re.search(r'<script\b|<foreignObject\b|\bon\w+\s*=|(?:href|src)\s*=\s*[\"\'](?:https?:|//|data:)', value, re.I):
            errors.append('Active or remote SVG content in: ' + path)
        if re.search(r'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)', value):
            errors.append('Potential credential in: ' + path)
        if re.search(r'[A-Za-z]:[\\/]Users[\\/]', value):
            errors.append('Personal workstation path in: ' + path)
        if path == '.env.example':
            for line in value.splitlines():
                if '=' in line and not line.lstrip().startswith('#'):
                    key, setting = line.split('=', 1)
                    if (key.endswith('_KEY') or key in {'SESSION_SECRET', 'PASSWORD_HASH', 'AMAP_SECURITY_CODE'}) and setting.strip():
                        errors.append('Secret value in environment example: ' + key)
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Release audit passed: {len(entries)} files; only explicitly reviewed sample data; no detected credentials.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    if args.archive:
        with zipfile.ZipFile(args.archive) as archive:
            names = [i.filename for i in archive.infolist() if not i.is_dir()]
            roots = {name.split('/')[0] for name in names}
            prefix = next(iter(roots)) + '/' if len(roots) == 1 and next(iter(roots)).startswith('FruitMapCN-') else ''
            entries = [(name[len(prefix):] if name.startswith(prefix) else name, archive.read(name)) for name in names]
    else:
        paths = subprocess.check_output(['git', 'ls-files', '--cached', '-z'], cwd=ROOT).decode().split('\0')
        entries = [(p, subprocess.check_output(['git', 'show', ':' + p], cwd=ROOT)) for p in paths if p]
    if not entries:
        raise SystemExit('Nothing to publish')
    inspect(entries)


if __name__ == '__main__':
    main()

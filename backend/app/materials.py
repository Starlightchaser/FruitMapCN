"""Retain local source files and small candidate facts, independently of the product master."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import uuid
from app.config import ROOT


def register_material(path: Path, source_url: str = '', title: str = '', root: Path = ROOT) -> dict:
    path=path.resolve(strict=True)
    if not path.is_file():
        raise ValueError('资料必须为文件')
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    registry=root/'data/curation/materials.jsonl'
    registry.parent.mkdir(parents=True,exist_ok=True)
    if registry.exists():
        for line in registry.read_text('utf8').splitlines():
            item=json.loads(line)
            if item['sha256']==digest and item['source_url']==source_url:
                return item
    source_id='src_'+uuid.uuid4().hex
    folder=root/'data/reference'/source_id
    folder.mkdir(parents=True,exist_ok=False)
    destination=folder/('original'+path.suffix.lower())
    shutil.copy2(path,destination)
    if hashlib.sha256(destination.read_bytes()).hexdigest()!=digest:
        raise ValueError('复制期间原文件发生变化，请重新登记该版本')
    item=dict(source_id=source_id,title=title or path.name,source_url=source_url,
              local_path=destination.relative_to(root).as_posix(),sha256=digest,
              acquired_at=datetime.now(timezone.utc).isoformat(),content_review='pending')
    with registry.open('a',encoding='utf8') as handle:
        handle.write(json.dumps(item,ensure_ascii=False)+'\n')
    return item


def add_candidate(source_id: str, attribute: str, raw_text: str, location: dict, subject: str = '', root: Path = ROOT) -> dict:
    registry=root/'data/curation/materials.jsonl'
    sources={json.loads(line)['source_id'] for line in registry.read_text('utf8').splitlines()}
    if source_id not in sources or not attribute.strip() or not raw_text.strip() or not location:
        raise ValueError('候选信息必须具有关联资料、信息名称、原文和位置')
    item=dict(fact_id='fact_'+uuid.uuid4().hex,source_id=source_id,attribute_name=attribute,
              raw_text=raw_text,source_locator=location,subject_raw=subject,
              candidate_record_uid=None,review_status='pending',created_at=datetime.now(timezone.utc).isoformat())
    with (root/'data/curation/candidates.jsonl').open('a',encoding='utf8') as handle:
        handle.write(json.dumps(item,ensure_ascii=False)+'\n')
    return item


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file',type=Path)
    parser.add_argument('--url',default='')
    parser.add_argument('--title',default='')
    args=parser.parse_args()
    print(json.dumps(register_material(args.file,args.url,args.title),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()

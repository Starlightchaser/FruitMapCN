from pathlib import Path
import json
import pytest
from app.materials import register_material,add_candidate


def test_original_retention_dedup_versions_and_candidates(tmp_path):
    source=tmp_path/'received.csv';source.write_text('name,extra\nfruit,local fact','utf8')
    root=tmp_path/'project';root.mkdir()
    first=register_material(source,root=root)
    assert (root/first['local_path']).read_bytes()==source.read_bytes()
    assert register_material(source,root=root)['source_id']==first['source_id']
    fact=add_candidate(first['source_id'],'额外信息','local fact',{'type':'csv','record_number':2},'new fruit',root)
    assert fact['review_status']=='pending' and fact['candidate_record_uid'] is None
    source.write_text('changed','utf8')
    second=register_material(source,root=root)
    assert second['source_id']!=first['source_id']
    assert (root/first['local_path']).read_text('utf8').startswith('name,extra')
    with pytest.raises(ValueError):
        add_candidate('missing','x','text',{'row':1},root=root)

"""판정 종료 후 메타데이터만 검사한다. 판정 내용은 생성·수정하지 않는다."""
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def audit():
    rows=[]
    for events_path in sorted((HERE/'execution').glob('*.events.jsonl')):
        if '.retry' in events_path.name:
            continue
        rid=events_path.name.removesuffix('.events.jsonl')
        events=[json.loads(line) for line in events_path.read_text(encoding='utf-8').splitlines() if line.strip()]
        thread=next(e['thread_id'] for e in events if e['type']=='thread.started')
        files=list((Path.home()/'.codex/sessions').rglob('*'+thread+'*'))
        assert len(files)==1
        meta=[json.loads(line) for line in files[0].read_text(encoding='utf-8').splitlines()]
        turns=[e['payload'] for e in meta if e.get('type')=='turn_context']
        assert all(e['model']=='gpt-6.1-sol' and e['effort']=='medium' for e in turns)
        tools=[e for e in events if e.get('item',{}).get('type') not in (None,'agent_message','reasoning')]
        assert not tools
        root=Path(turns[0]['cwd'])
        prompt=(root/'prompt.md').read_bytes()
        raw=(HERE/f'{rid}.json').read_bytes()
        assert raw==(root/'answer.json').read_bytes()
        rows.append(dict(run_id=rid,thread_id=thread,model=turns[0]['model'],reasoning_effort=turns[0]['effort'],turn_count=len(turns),tool_items=len(tools),image_count=len(list((root/'images').rglob('*.png'))),prompt_sha256=hashlib.sha256(prompt).hexdigest(),answer_sha256=hashlib.sha256(raw).hexdigest()))
    assert len(rows)==12 and len({r['thread_id'] for r in rows})==12
    with (HERE/'execution_audit.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print('12개 고유 세션·실제 모델/추론·도구 미호출·원본 동일성 확인')

if __name__=='__main__': audit()

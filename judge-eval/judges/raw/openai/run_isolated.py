"""건마다 패킷만 복사한 새 폴더에서 새 Codex CLI 세션을 시작한다."""
import csv
import datetime
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKET = HERE.parents[2] / 'packets/codex'
CLI = Path('C:/Users/82109/AppData/Local/OpenAI/Codex/bin/05cc0fd428644ef6/codex.exe')
MODEL = 'gpt-6.1-sol'
sys.path.insert(0, str(HERE.parents[1]))
from schema import parse, validate

def run(row):
    rid = row['run_id']
    root = Path(tempfile.mkdtemp(prefix='blind-judge-'))
    prompt = (PACKET / row['prompt_file']).read_text(encoding='utf-8')
    (root / 'prompt.md').write_text(prompt, encoding='utf-8')
    images = list(dict.fromkeys(re.findall(r'images/[XY]/[^\s\]]+\.png', prompt)))
    assert len(images) == int(row['image_count'])
    args = [str(CLI), 'exec', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check',
            '-m', MODEL, '-c', 'model_reasoning_effort="medium"', '-c', 'project_doc_max_bytes=0',
            '--sandbox', 'read-only', '--json', '-C', str(root), '-o', str(root / 'answer.json')]
    for image in images:
        target = root / image
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PACKET / image, target)
        args += ['-i', str(target)]
    args.append('-')
    result = subprocess.run(args, input=prompt, text=True, encoding='utf-8', capture_output=True)
    evidence = HERE / 'execution'
    evidence.mkdir(exist_ok=True)
    (evidence / f'{rid}.events.jsonl').write_text(result.stdout, encoding='utf-8')
    (evidence / f'{rid}.stderr.txt').write_text(result.stderr, encoding='utf-8')
    if result.returncode or not (root / 'answer.json').exists():
        print(f'{rid}: CLI 실패 exit={result.returncode}; stderr: {result.stderr[:1600]}', flush=True)
        return False
    retries = 0
    events = [json.loads(s) for s in result.stdout.splitlines() if s.strip()]
    thread = next(e['thread_id'] for e in events if e.get('type') == 'thread.started')
    (evidence / f'{rid}.invocation.txt').write_text(json.dumps(dict(model=MODEL, reasoning_effort='medium', isolated_directory=str(root), thread_id=thread, images=images, fresh_session=True, inherited_conversation=False), ensure_ascii=False, indent=2), encoding='utf-8')
    def errors():
        try:
            return validate(json.loads((root / 'answer.json').read_text(encoding='utf-8')), row['mode'])
        except Exception as e:
            return [type(e).__name__]
    while errors() and retries < 2:
        shutil.copyfile(root / 'answer.json', evidence / f'{rid}.attempt{retries}.txt')
        retries += 1
        retry_args = [str(CLI), 'exec', 'resume', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check', '-m', MODEL, '-c', 'model_reasoning_effort="medium"', '--json', '-o', str(root/'answer.json'), thread, '출력 형식을 어겼습니다. 지정한 JSON 하나만, 다른 글자 없이 다시 출력하세요.']
        retried = subprocess.run(retry_args, cwd=root, text=True, encoding='utf-8', capture_output=True)
        (evidence/f'{rid}.retry{retries}.events.jsonl').write_text(retried.stdout, encoding='utf-8')
        (evidence/f'{rid}.retry{retries}.stderr.txt').write_text(retried.stderr, encoding='utf-8')
        if retried.returncode:
            print(f'{rid}: 재요청 CLI 실패', flush=True)
            return False
    shutil.copyfile(root / 'answer.json', HERE / f'{rid}.json')
    log = HERE / 'log.csv'
    exists = log.exists()
    with log.open('a', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(['run_id', '시각', '모델 이름', '재요청 횟수'])
        writer.writerow([rid, datetime.datetime.now(datetime.timezone.utc).isoformat(), MODEL, retries])
    print(f'{rid}: 응답 원본 저장; 스키마 오류 {len(errors())}; 재요청 {retries}', flush=True)
    return True

if __name__ == '__main__':
    rows = list(csv.DictReader((PACKET / 'runs.csv').open(encoding='utf-8')))
    wanted = set(sys.argv[1:])
    for row in rows:
        if wanted and row['run_id'] not in wanted:
            continue
        if (HERE / f"{row['run_id']}.json").exists():
            continue
        if not run(row):
            sys.exit(1)

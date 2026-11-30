"""독립 기대값과 앱의 순수 계산 함수를 비교한다. LLM/네트워크 호출 없음."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def run(app):
    if app == 'A':
        sys.path.insert(0, str(ROOT / 'POKE_RAG(한턴복기)'))
        from prep import calculator as calc
        db = calc.connect()
    else:
        sys.path.insert(0, str(ROOT / 'Poke-Agent-claude/backend'))
        from app.domain import stats, damage
    rows = []
    for c in json.loads((HERE / 'cases.yaml').read_text(encoding='utf-8'))['cases']:
        a = c['attacker']
        actual, note, verdict = None, '순수 계산 함수 직접 호출; LLM 0회', '정확'
        def ab(b):
            return dict(form_key=b['name'].lower(), sp=b['sp'], nature=b['nature'].lower(),
                        item=b['item'].lower().replace(' ', '-') or None, ability=None)
        try:
            if c['kind'] == 'speed':
                if a['stage'] or (app == 'B' and a['item']):
                    verdict, note = '기능없음', '스피드 랭크 보정 함수 없음' if a['stage'] else '구애스카프 스피드 계산 함수 없음'
                elif app == 'A':
                    actual = calc.speed(db, ab(a))
                else:
                    actual = stats.calc_stat('spe', a['base']['spe'], a['sp'].get('spe', 0), a['nature'], 'sp')
            else:
                if app == 'B' and a['item']:
                    verdict, note = '기능없음', 'B 데미지 모듈 문서에 도구 미지원 명시'
                elif app == 'A':
                    actual = sorted(calc.damage_rolls(db, ab(a), ab(c['defender']), c['move']['key'])['rolls'])
                else:
                    d, m = c['defender'], c['move']
                    sa = stats.full_stats(a['base'], a['sp'], a['nature'], 'sp')
                    sd = stats.full_stats(d['base'], d['sp'], d['nature'], 'sp')
                    physical = m['category'] == 'Physical'
                    actual = sorted(damage.damage_rolls(m['power'], sa['atk' if physical else 'spa'], sd['def' if physical else 'spd'], m['type'] in a['types'], m['effectiveness']))
            if verdict != '기능없음' and actual != c['expected']:
                verdict = '오답'
        except Exception as e:
            verdict, note = '오답', f'계산 호출 실패: {type(e).__name__}: {e}'
        rows.append(dict(case_id=c['id'], app=app, expected=json.dumps(c['expected']), actual=json.dumps(actual), verdict=verdict, note=note))
    with (HERE / f'results_{app}.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
    if app == 'A': db.close()
    parts = [HERE / f'results_{x}.csv' for x in ('A', 'B')]
    if all(p.exists() for p in parts):
        combined = [r for p in parts for r in csv.DictReader(p.open(encoding='utf-8'))]
        with (HERE / 'results.csv').open('w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=rows[0]); w.writeheader(); w.writerows(combined)
    from collections import Counter
    print(app, dict(Counter(r['verdict'] for r in rows)))

if __name__ == '__main__':
    run(sys.argv[1])

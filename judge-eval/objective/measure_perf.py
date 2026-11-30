"""serve.py를 그대로 사용하되 비밀 설정은 메인 체크아웃 경로에서 읽는다."""
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / '.deps'))
sys.path.insert(0, str(HERE.parent / 'scripts'))
import serve

CONFIG = Path('C:/Users/82109/OneDrive/Desktop/POKE-AGENT-EXAM/judge-eval/.env')
def external_env():
    result = {}
    for line in CONFIG.read_text(encoding='utf-8-sig').splitlines():
        if line.strip() and not line.lstrip().startswith('#') and '=' in line:
            k, v = line.split('=', 1)
            result[k.strip()] = v.strip()
    for app in ('A', 'B'):
        result[f'VENV_{app}'] = f'C:/Users/82109/AppData/Local/POKE-AGENT-EXAM/venvs/{app}'
    return result
serve.load_env = external_env
# 다른 워커의 기본 포트 서버와 충돌하지 않도록 이 측정만 별도 포트를 쓴다.
serve.PORT_A, serve.PORT_B = 18101, 18102

def recover_reports():
    """CLI 종료가 지연돼도 완성된 보고서의 점수는 별도로 보존한다."""
    path = HERE / 'perf.csv'
    if not path.exists():
        return
    rows = list(csv.DictReader(path.open(encoding='utf-8')))
    for app in ('A', 'B'):
        raw = HERE / f'lighthouse_{app}.json'
        if not raw.exists():
            continue
        report = json.loads(raw.read_text(encoding='utf-8'))
        if report.get('runtimeError') or report.get('lighthouseVersion') != '12.8.2':
            continue
        for k, v in report.get('categories', {}).items():
            if not any(r['app']==app and r['metric']=='lighthouse_'+k for r in rows):
                rows.append(dict(app=app, trial=1, metric='lighthouse_'+k, value='' if v['score'] is None else v['score']*100, note='Lighthouse 12.8.2; 기본 mobile simulated throttling; 완성된 보고서 회수; CLI 종료 지연은 별도 행 참고'))
        raw.unlink()
    with path.open('w', encoding='utf-8', newline='') as f:
        w=csv.DictWriter(f, fieldnames=['app','trial','metric','value','note']);w.writeheader();w.writerows(rows)

def main():
    from playwright.sync_api import sync_playwright
    rows=[]
    with serve.servers(HERE / 'logs') as urls, sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True)
        for app in ('A', 'B'):
            for trial in range(1, 4):
                context=browser.new_context(viewport={'width':1440,'height':900})
                page=context.new_page()
                if app=='A':
                    context.request.get(urls['A_login'])
                response=page.goto(urls[app]+'/',wait_until='load')
                page.wait_for_timeout(500)
                nav=page.evaluate('JSON.parse(JSON.stringify(performance.getEntriesByType("navigation")[0]))')
                paints=page.evaluate('Object.fromEntries(performance.getEntriesByType("paint").map(x=>[x.name,x.startTime]))')
                rows.append(dict(app=app,trial=trial,metric='navigation_load_ms',value=nav['loadEventEnd']-nav['startTime'],note=f'HTTP {response.status}; 새 브라우저 context; 서버 준비 후; 1440x900; {browser.version}'))
                rows.append(dict(app=app,trial=trial,metric='first_contentful_paint_ms',value=paints.get('first-contentful-paint',''),note='Performance Paint Timing; 첫 화면; LLM 호출 없음'))
                context.close()
            # A의 인증 쿠키를 Lighthouse에 전달하되 비밀 URL/값은 파일·콘솔에 출력하지 않는다.
            cmd=['npx.cmd','--yes','lighthouse@12.8.2',urls[app]+'/', '--quiet','--chrome-flags=--headless --no-sandbox','--output=json',f'--output-path={HERE / ("lighthouse_"+app+".json")}']
            if app=='A':
                import urllib.parse
                op=serve.a_opener(urls)
                cookie='; '.join(f'{c.name}={c.value}' for h in op.handlers if hasattr(h,'cookiejar') for c in h.cookiejar)
                cmd.append('--extra-headers='+json.dumps({'Cookie':cookie}))
            try:
                result=subprocess.run(cmd,capture_output=True,timeout=150,env={**os.environ,'CHROME_PATH':'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'})
                path=HERE / f'lighthouse_{app}.json'
                if result.returncode or not path.exists():
                    rows.append(dict(app=app,trial=1,metric='lighthouse',value='',note=f'실행 실패 exit={result.returncode}; 비밀 포함 가능성이 있어 원문 로그 미보관'))
                else:
                    report=json.loads(path.read_text(encoding='utf-8'))
                    # raw report는 인증 요청 정보를 포함할 수 있어 보관하지 않는다.
                    for k,v in report['categories'].items():
                        rows.append(dict(app=app,trial=1,metric='lighthouse_'+k,value='' if v['score'] is None else v['score']*100,note='Lighthouse 12.8.2; 기본 mobile simulated throttling; 서버 준비 후; 1회'))
                    path.unlink()
            except subprocess.TimeoutExpired:
                rows.append(dict(app=app,trial=1,metric='lighthouse',value='',note='150초 시간 제한 초과'))
            with (HERE/'perf.csv').open('w',encoding='utf-8',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['app','trial','metric','value','note']);w.writeheader();w.writerows(rows)
        browser.close()
    print('첫 화면 측정 완료 (LLM 0회)')
if __name__=='__main__':
    try:
        main()
        recover_reports()
    except Exception as e:
        # Playwright의 원문 예외에는 인증 URL이 들어갈 수 있다.
        print(f'측정 실패: {type(e).__name__}; 비밀 정보 보호를 위해 원문 생략', file=sys.stderr)
        sys.exit(1)

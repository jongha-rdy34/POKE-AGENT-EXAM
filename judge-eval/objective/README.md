# Phase 3 객관 지표

작성일: 2026-11-30. 수행 모델: GPT-6 (Codex, 시스템에 공개된 모델 이름); 추론 강도: medium. 세부 배포 모델 ID는 이 세션에 공개되지 않아 추정하지 않았다. OpenAI 판정 12건은 시작하지 않았다.

## 기준과 재현

18개 케이스(스피드 8, 데미지 10)의 기대값은 앱 모듈을 import하지 않는 `generate_expected.cjs`에서 **@smogon/calc 0.12.0**으로 계산했다. 앱 소스는 호출 규약과 지원 범위 확인에 사용했고 기대값 산출에는 사용하지 않았다. `cases.yaml`은 JSON 문법으로 작성한 유효한 YAML 1.2다. 케이스마다 입력·기대값·출처·버전을 담았다.

능력치는 [Pokémon Showdown Champions statModify](https://raw.githubusercontent.com/smogon/pokemon-showdown/master/data/mods/champions/scripts.ts)의 2026-11-30 조회 공식을 사용한다. HP=base+SP+75, 나머지=floor((base+SP+20)×성격). 계산기의 Gen9 입력에는 레벨 50·IV31·SP0→EV0, 양수 SP→EV(8×SP−4)를 넣었다. 따라서 능력치가 정확히 일치한다. 이 작업은 계산기에 Champions 전용 세대 API가 있다고 가정하지 않는다. 외부 계산기의 종족값·기술 위력·타입·상성도 케이스에 저장한다.

난수 85~100의 16개 데미지를 오름차순으로 모두 비교한다. 면역은 0을 16개로 정규화한다. 싱글, 특성 없음, 날씨·필드·급소·화상·테라스탈 없음이며 배분 합계는 모두 66 이하다. 도구가 있는 케이스만 해당 도구를 적용한다. 스피드 랭크는 기준 능력치에 정수 랭크 배율을 적용한다. [데미지 공식 설명](https://bulbapedia.bulbagarden.net/wiki/Damage)도 확인했으나 기대값은 외부 계산기 실행 결과로 고정했다.

정수 능력치와 16개 정수 데미지는 정확히 같아야 한다. 허용 오차는 0이며 `허용오차내` 판정은 발생하지 않는다. 기능없음은 점수 분모에서 제외한다. B에는 외부 기준으로 얻은 종족값·위력·상성을 넘기므로 B의 데이터 조회·상성표 정확도를 검증한 결과는 아니다. A는 자체 SQLite를 조회한다. UI·LLM·기술 습득 가능 여부를 검증하는 테스트도 아니다.

```powershell
npm.cmd install --prefix judge-eval/objective --no-save --package-lock=false @smogon/calc@0.12.0
node judge-eval/objective/generate_expected.cjs
& C:/Users/82109/AppData/Local/POKE-AGENT-EXAM/venvs/A/Scripts/python.exe judge-eval/objective/run_objective.py A
& C:/Users/82109/AppData/Local/POKE-AGENT-EXAM/venvs/B/Scripts/python.exe judge-eval/objective/run_objective.py B
```

## 측정 결과

`results.csv` 36행: A 정확 16·허용오차내 0·오답 0·기능없음 2, B 정확 13·허용오차내 0·오답 0·기능없음 5. A의 스피드 랭크 ±1, B의 스피드 랭크 ±1·구애스카프와 데미지 구애머리띠·생명의구슬은 계산 진입점에서 지원하지 않는다. 기능없음은 LLM 의존을 뜻하지 않는다. 모든 계산은 로컬 함수로 실행했으며 LLM 호출은 0회다.

해석: 지원하는 이 케이스들에서는 외부 계산기와 일치했다. 지원 범위·케이스 구성이 다르므로 이 수치로 앱 전체 우열이나 일반 정확도를 결론 내리지 않는다. 다단히트·잘못된 SP·알 수 없는 기술의 경계 검사는 이번 18개에 포함하지 않았다.

## 첫 화면 성능 측정 방식

상태: **측정 완료**. 처음에는 A 가상환경의 fastapi 미설치로 기동이 실패했고, 설치 완료 통보 후에는 기본 포트의 다른 서버와 충돌했다. 다른 소유 파일을 변경하지 않고 serve 모듈의 포트를 메모리에서 18101·18102로 설정해 두 앱의 HTTP 200 첫 화면을 측정했다. 실패한 시도의 값은 성공 측정에 섞지 않았다.

| 측정 항목 | A | B |
|---|---:|---:|
| loadEventEnd 3회 (ms) | 3122.3 / 1681.3 / 2357.1 | 2863.5 / 266.0 / 219.1 |
| loadEventEnd 중앙값 (ms) | 2357.1 | 266.0 |
| FCP 3회 (ms) | 2032 / 344 / 1952 | 2832 / 268 / 212 |
| FCP 중앙값 (ms) | 1952 | 268 |
| Lighthouse 성능 | 76 | 99 |
| Lighthouse 접근성 | 100 | 96 |
| Lighthouse 권장사항 | 96 | 96 |
| Lighthouse SEO | 90 | 90 |

측정일 2026-11-30, Windows, Edge 158.0.4370.45. 수치는 `perf.csv` 원자료에서 산출했고 표만 반올림했다. A Lighthouse CLI는 150초 종료 제한에 걸렸으나 이후 완성된 JSON 보고서(version 12.8.2, runtimeError 없음)를 확인해 점수를 회수했다. 지연 경고와 회수한 점수 모두 CSV에 남겼다. B는 정상 종료했다. 회수 작업까지 마친 후 원본 Lighthouse 보고서는 삭제했다.

해석: 같은 로컬 호스트에서 순차 측정한 소수 표본이다. 첫 회와 후속 회의 차이가 크고 다른 작업의 자원 사용을 통제하지 않았으므로 일반적인 사용자 로딩 속도나 앱 전체 우열로 확대하지 않는다. 서버 기동 시간과 LLM 결과 대기 시간은 측정하지 않았다(첫 화면 범위·LLM 호출 금지 지시).

`measure_perf.py`는 `scripts/serve.py`의 서버 컨텍스트를 사용한다. 소스 수정 없이 로더만 메모리에서 연결하여 메인 체크아웃의 `.env`를 경로로 읽고 복사·출력하지 않는다. 가상환경은 지정된 AppData 경로를 사용한다. 결과는 `perf.csv`이며 서버 준비 후 새 브라우저 context 3회, 데스크톱 1440×900의 Navigation Timing loadEventEnd 및 FCP를 잰다. 서버 기동 시간·LLM 결과 대기 시간·실사용 전체 지연을 뜻하지 않는다. 동일 OS 디스크 캐시·서버 캐시는 유지되므로 완전한 cold start도 아니다.

Lighthouse는 버전 12.8.2, 기본 mobile simulated throttling, 앱당 1회다. 데스크톱 로딩 측정과 측정 조건이 달라 서로 직접 비교하지 않는다. 인증 요청 정보를 포함할 수 있는 raw report는 커밋하지 않고 카테고리 점수만 보관한다. 앱의 문장 읽기와 `/api/chat`은 호출하지 않는다.

재현 시 `python -m pip install --target judge-eval/objective/.deps playwright==1.56.0` 후 eval 가상환경의 Python으로 `judge-eval/objective/measure_perf.py`를 실행한다. Edge 설치가 필요하다. 비밀 설정과 앱 소스·다른 소유 파일은 변경하지 않았다.

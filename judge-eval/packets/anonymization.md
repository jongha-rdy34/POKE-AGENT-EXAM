# 익명화 기록 (판정 입력 아님)

만든 시각 2026-11-30T08:15:19+00:00. 앱 글자 A/B로 적는다. X/Y 배정은 `mapping.secret.json`.

## 규칙 (`scripts/anonymize.py`)
| 규칙 | 패턴 | 바꾼 값 | 이유 |
|---|---|---|---|
| service_name | `한 ?턴 복기(?: 코치)?\|Poke-?Agent\|POKE_RAG\|Poke-Agent-claude` | `[service]` | 서비스·저장소 이름 |
| repo_folder | `한턴복기` | `[service]` | 저장소 폴더 이름 |
| agent_docs | `(?<![A-Za-z0-9_])(?:CLAUDE\|DESIGN\|AGENTS?\|TODOS\|agent)\.md(?![A-Za-z0-9_])\|skills-lock\.json\|\.agents/` | `[doc]` | 에이전트·skill 작업 문서 이름(제작 방식 흔적) |
| skill_names | `(?<![A-Za-z0-9_])(?:gstack\|ponytail\|taste-skill\|agent-skills\|superpowers\|office-hours\|plan-(?:ceo\|eng\|design)-review)(?![A-Za-z0-9_])` | `[tool]` | skill·플러그인 이름 |
| review_refs | `eng ?#\d+(?: ?[A-Z]+\d+(?:[·,] ?[A-Z]*\d+)*)?\|CEO[- ]?[A-Z]*\d+(?:-\d+)?\|C-O\d+` | `[ref]` | 설계 리뷰 절차 번호(제작 절차 흔적) |
| course_org | `SSAFY` | `[org]` | 교육 과정 이름 |
| course_llm_gateway | `(?<![A-Za-z0-9])GMS(?![A-Za-z0-9])\|GMS(?=_)` | `LLM` | 교육 과정 LLM 게이트웨이 이름(변수명은 GMS_X → LLM_X) |
| requirement_ids | `(?<![A-Za-z0-9])N?F\d{4}(?![0-9])` | `[ref]` | 과정 요구사항 번호 |
| decision_ids | `(?<=[(\s·,/])(?:DR\|D\|R\|U\|W\|S\|T\|O\|C)\d{1,2}(?:-\d+)?(?=[)\s·,:/.]\|$)` | `[ref]` | 설계 결정·리뷰 항목 번호 |

## 패킷에서 지우거나 빼는 것
- 앱 이름·저장소 이름·폴더 이름 → 규칙으로 치환(위 표). 화면 속 서비스 이름 → 캡처 직전 DOM 글자를 `○○○`로 바꿈(`scripts/capture.py`)
- skill·작업 문서(`.agents/`, `.claude/`, `skills-lock.json`, `CLAUDE.md`, `DESIGN.md`, `agent.md`, `TODOS.md`) → 패킷 입력으로 쓰지 않음. 최종 누출 검사로 확인
- 제작 시간·제작 순서·제작 도구 → 패킷에 쓰지 않음(meta.json에도 없음)
- 설계 리뷰·결정 번호, 과정 이름·요구사항 번호 → 규칙으로 지움(표시 없이)

## 화면에서 가린 글자 수(데스크톱 첫 장면 기준 합계)
- A: 5곳
- B: 2곳

## 코드 발췌에서 지운 항목 (`packets/_internal/excerpt_report.json`)

| 앱 | 파일 | 정의 | 규칙 | 원문 |
|---|---|---|---|---|
| A | prep/calculator.py | check_sp | decision_ids | `S1` |
| A | prep/calculator.py | hp_stat | decision_ids | `S1` |
| A | prep/calculator.py | hp_stat | decision_ids | `S2` |
| A | prep/calculator.py | hp_stat | decision_ids | `S4` |
| A | prep/calculator.py | poke_round | decision_ids | `S3` |
| A | prep/calculator.py | damage_rolls | decision_ids | `D14` |
| A | prep/calculator.py | damage_rolls | decision_ids | `D17` |
| A | prep/calculator.py | damage_rolls | decision_ids | `U3` |
| A | server/app.py | review_route | requirement_ids | `NF2004` |
| A | prep/review.py | review | service_name | `한 턴 복기` |
| A | prep/review.py | review | decision_ids | `D32` |
| A | prep/review.py | review | decision_ids | `D16` |
| A | prep/review.py | review | decision_ids | `S1` |
| B | app/agent/llm.py | classify_llm_error | course_llm_gateway | `GMS` |
| B | app/agent/llm.py | classify_llm_error | course_llm_gateway | `GMS` |
| B | app/agent/llm.py | classify_llm_error | requirement_ids | `NF3002` |

## 패킷 본문(목적·기능·시나리오·객관 지표)에서 지운 항목

| 앱 | 위치 | 규칙 | 원문 |
|---|---|---|---|
| - | - | - | 없음 |

## 최종 누출 검사: 0건

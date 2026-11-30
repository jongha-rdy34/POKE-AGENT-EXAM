# OpenAI 판정 실행 기록

판정 입력: `jongha-rdy34/capture-packets`의 커밋 `241b822`을 로컬 병합한 `packets/codex/`. 실행일: 2026-11-30. 모델: **gpt-6.1-sol**, 추론 강도 **medium**, temperature는 지정하지 않았다. Codex CLI의 새 세션으로 실행했으며 별도 OpenAI API 호출 스크립트나 ChatGPT 앱을 사용하지 않았다.

`run_isolated.py`는 `runs.csv` 순서대로 실행한다. 각 건마다 새 임시 디렉터리를 만들고 해당 건의 프롬프트 원문과 그 안에 명시된 이미지(절대 판정 20장, 쌍비교 40장)만 복사한다. 프롬프트는 수정 없이 표준입력으로 전송하고 이미지 파일은 CLI의 `-i`로 첨부한다. 이전 대화를 resume/fork하지 않고 새 `codex exec`를 시작한다. 사용자 설정과 rules 파일은 로드하지 않으며 프로젝트 문서 자동 로딩 크기는 0으로 설정한다. 각 세션의 작업 디렉터리는 해당 임시 디렉터리이고 샌드박스는 read-only다.

실제 판정 모델에는 이 작업 대화, 이전 판정 응답, 앱 폴더, 인계장, 매핑 파일, 객관 지표 원자료, 다른 판정 프롬프트가 전달되지 않는다. 이 실행 관리자는 입력 복사·원본 저장·형식 검사만 담당하며 판정 내용을 생성하거나 수정하지 않는다. 패킷 밖 코드인 `schema.py`와 importer는 응답 검증에만 사용하고 판정 모델에는 주지 않는다.

`{run_id}.json`은 CLI가 생성한 마지막 응답 파일을 바이트 그대로 복사했다. 코드블록을 벗기거나 JSON을 다시 직렬화하지 않았다. `log.csv` 시각은 UTC 완료 시각이고, 모델 이름과 재요청 횟수를 담았다. 형식 위반 시에만 같은 세션에서 최대 두 번 지정 문구로 재요청하도록 구현했으며 실패 시도도 execution 아래에 보존한다.

`execution/`에는 CLI 이벤트·stderr와 실행 인자를 요약한 기록을 보존한다. `execution_audit.csv`는 판정이 끝난 뒤 세션 메타데이터에서 모델·추론 강도·고유 thread ID를 확인하고, 입력 프롬프트와 원본 응답의 SHA-256 및 이미지 개수, 도구 이벤트 수를 기록한다. 이 사후 검사는 판정 모델의 입력이 아니다. 첫 시험 실행은 invocation 요약 파일을 만들기 전에 이루어졌지만 동일하게 새 세션·격리 디렉터리·첨부 방식으로 실행했으며 같은 감사 CSV에 포함했다.

검증 및 가져오기:

```powershell
python judge-eval/judges/raw/openai/audit_execution.py
python judge-eval/judges/import_manual.py judge-eval/judges/raw/openai
```

최종 결과: **성공 12건, 실패 0건, 재요청 0회**. importer에서 12건 모두 `ok`로 통과했고 `judges/raw/openai.jsonl`을 생성했다. 감사 결과 12개 thread ID가 서로 다르고, 모두 실제 설정이 gpt-6.1-sol·medium이며, 판정 중 도구 이벤트가 없고, 저장한 원본 응답의 바이트가 CLI 출력 파일과 동일했다. 응답 JSON과 실행 증거는 모두 커밋하고 push·PR은 하지 않는다.

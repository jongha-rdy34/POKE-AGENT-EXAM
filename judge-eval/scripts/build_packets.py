"""Phase 4 판정 패킷(익명화). LLM 불필요.

  python scripts/build_packets.py                    # captures/ + meta.json + 발췌 + 객관 지표 → packets/
  python scripts/build_packets.py --allow-missing    # 캡처가 빠진 시나리오가 있어도 만든다(흐름 점검용. 판정용으로 쓰지 않는다)
  python scripts/build_packets.py --reassign         # X/Y 배정을 새로 뽑는다(기본: mapping.secret.json이 있으면 그대로 쓴다)

출력 (STATUS-2026-11-27.md 5절 계약, judges/judge.py가 읽는다)
  packets/X/packet.md, packets/Y/packet.md   목적 → 기능 목록 → 시나리오별 설명과 캡처([[img:파일명]]) → 코드 발췌 → 객관 지표
  packets/X/images/, packets/Y/images/       캡처 PNG. 파일명은 시나리오·순번·화면 크기만(앱 이름 없음)
  packets/mapping.secret.json                {"X": "A|B", "Y": "B|A", "seed": 정수} (gitignore, 판정 입력에 넣지 않음)
  packets/codex/                             Codex(OpenAI) 수동 판정용: 건마다 프롬프트 {run_id}.md, images/{X,Y}/, runs.csv, README.md
  packets/anonymization.md                   익명화 규칙과 지운 항목 목록(판정 입력 아님. 앱 글자 A/B로 적는다)
  packets/build_report.json                  입력 파일 해시, 장수, 누출 검사 결과

판정 모델에게 가는 텍스트는 모두 anonymize.redact()를 거친다. 다 만든 뒤 판정 입력 전체를 다시 검사해
서비스 이름·skill 흔적(.agents/, .claude/, skills-lock.json 등)이 남아 있으면 실패로 멈춘다.
"""
import argparse
import csv
import hashlib
import json
import os
import random
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EVAL / "judges"))
from anonymize import RULES, build_rules_doc, redact  # noqa: E402
from capture import SCEN_KEY, UNIT_ORDER  # noqa: E402

VIEW_TXT = {"desktop": "데스크톱 1440×900", "mobile": "모바일 390×844"}
# 판정 입력에 있으면 안 되는 흔적(익명화 뒤 최종 검사). 제작 방식(skill)·서비스 이름·내부 파일
LEAK_RX = re.compile(
    r"\.agents[/\\]|\.claude[/\\]|skills-lock|SKILL\.md|CLAUDE\.md|AGENTS?\.md|DESIGN\.md|TODOS\.md|"
    r"gstack|ponytail|taste-skill|mapping\.secret|HANDOFF|STATUS-20|apps_cache|_internal|"
    r"한 ?턴 ?복기|복기 코치|Poke-?Agent|POKE_RAG|SSAFY", re.I)
SKILL_PATH_RX = re.compile(r"(^|[/\\])(\.agents|\.claude)([/\\]|$)|skills-lock\.json$")


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Redactor:
    """redact()를 부르고, 어디서 무엇을 지웠는지 앱 글자(A/B)로 모은다."""
    def __init__(self):
        self.hits = []

    def __call__(self, app, where, text):
        out, hits = redact(text)
        self.hits += [{"app": app, "where": where, "rule": r, "text": t} for r, t in hits]
        return out


def scenario_lines(app, unit, scen, results, red):
    """시나리오 설명(같은 형식). 입력 문장·진행 단계는 앱마다 다르다(각 앱의 주 기능)."""
    base = unit.split(".")[0]
    s = scen["scenarios"][SCEN_KEY[base]]
    lines = []
    if "." in unit:
        case = next(c for c in s["cases"] if c["id"] == unit.split(".", 1)[1])
        lines.append(f"- 경우: `{case['id']}`")
        lines.append(f"- 입력: {case[app]}")
    else:
        spec = s.get(app) or []
        if isinstance(spec, list):
            lines.append("- 진행: " + " → ".join(map(str, spec)))
        else:
            if spec.get("text") or spec.get("message"):
                lines.append(f"- 입력 문장: \"{spec.get('text') or spec.get('message')}\"")
            if spec.get("steps"):
                steps = [str(x).replace("my_team", "내 팀").replace("opp_team", "상대 팀") for x in spec["steps"]]
                lines.append("- 진행: " + " → ".join(steps))
    res = [r for r in results if r["unit"] == unit]
    sent = res and (res[-1].get("notes") or {}).get("message")
    if sent:   # 화면에 실제로 보낸 문장(capture.py가 시나리오 문장을 화면 형식으로 옮긴 경우)
        lines.append(f"- 실제 보낸 문장: \"{sent}\"")
    ps = res and (res[-1].get("notes") or {}).get("picker_search_after_result")
    if isinstance(ps, dict) and ps.get("closed_by"):   # 캡처 전 화면 조작을 숨기지 않고 적는다
        lines.append(f"- 캡처 전 조작: 결과가 나온 뒤에도 입력 검색 목록이 열려 결과를 가려서 {ps['closed_by']}으로 닫았다"
                     f"(먼저 시도해 닫히지 않은 것: {', '.join(t['action'] for t in ps['tried'] if not t['closed']) or '없음'})")
    if res and res[-1]["status"] != "ok":
        lines.append(f"- 실행 기록: 이 단계는 끝까지 진행되지 않았다({res[-1]['status']}: {res[-1].get('error', '')})")
    # "S2 대화에 이어"의 S2는 결정 번호 규칙(decision_ids)에 걸려 지워진다. 시나리오 번호는 "S2의"로 붙여 살린다
    text = re.sub(r"\b(S[1-5]) (?=\S)", r"\1의 ", "\n".join(lines))
    return red(app, f"시나리오 {unit}", text)


def pick_images(manifest, app):
    """manifest에서 app의 캡처를 단위·장면·쪽·화면 순서로. 실패 순간 화면(shot=error)은 넣지 않는다."""
    vorder = {"desktop": 0, "mobile": 1}
    files = [f for f in manifest.get("files", {}).values() if f["app"] == app and f.get("shot") != "error"]
    files.sort(key=lambda f: (UNIT_ORDER.index(f["unit"]) if f["unit"] in UNIT_ORDER else 99,
                              f.get("shot_index", 1), f.get("page", 1), vorder.get(f["viewport"], 9)))
    by = {}
    for f in files:
        by.setdefault(f["unit"], []).append(f)
    return by


def latest_results(manifest, app):
    """단위마다 가장 최근 실행의 결과."""
    last = {}
    for run in manifest.get("runs", []):
        for r in run.get("results", []):
            if r.get("app") == app:
                last[r["unit"]] = r
    return list(last.values())


def case_text(c):
    """objective/cases.yaml(JSON 형식) 케이스 → 한 줄 설명. 두 앱 패킷에 같은 문장이 들어간다."""
    def side(p):
        sp = " ".join(f"{k.upper()}{v}" for k, v in (p.get("sp") or {}).items())
        extra = [x for x in (p.get("nature"), f"SP {sp}" if sp else "", p.get("item") and f"도구 {p['item']}",
                             p.get("stage") and f"랭크 {p['stage']:+d}", p.get("ability") and f"특성 {p['ability']}") if x]
        return f"{p.get('name', '?')}({', '.join(extra)})" if extra else p.get("name", "?")
    if c.get("kind") == "speed":
        return f"스피드 실수치: {side(c['attacker'])}"
    if c.get("kind") == "damage":
        m = c.get("move") or {}
        return f"데미지 16난수: {side(c['attacker'])} → {m.get('name', '?')}({m.get('type', '')}·{m.get('power', '')}) → {side(c['defender'])}"
    return c.get("kind", "")


def objective_section(app, path, red):
    if not path or not Path(path).exists():
        return "객관 지표: 아직 없음."
    with open(path, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("app") == app]
    if not rows:
        return "객관 지표: 아직 없음."
    cases_p = Path(path).with_name("cases.yaml")
    cases = {}
    if cases_p.exists():
        try:
            cases = {c["id"]: c for c in json.loads(cases_p.read_text(encoding="utf-8"))["cases"]}
        except (ValueError, KeyError):
            import yaml
            cases = {c["id"]: c for c in yaml.safe_load(cases_p.read_text(encoding="utf-8"))["cases"]}
    lines = ["스피드·데미지 계산 시험 케이스와 결과. 기대값은 앱과 독립된 계산기(공개 공식) 기준이고, 앱의 계산 함수를 직접 호출해 비교했다. "
             "'기능없음'은 해당 계산 기능이 없어 비교하지 않은 경우다(점수 계산에서 제외).", "",
             "| 케이스 | 내용 | 기대값 | 결과 | 판정 | 비고 |", "|---|---|---|---|---|---|"]
    for r in rows:
        # 비고에 내부 앱 글자(A·B)가 있으면 지운다(예: "B 데미지 모듈 문서에 …"). X/Y와 섞이면 정체가 드러난다
        note = re.sub(r"(?<![A-Za-z0-9_])[AB](?![A-Za-z0-9_])\s*(?:의\s*)?", "", r.get("note", "") or "")
        # 케이스 ID(S01·D08)는 익명화의 결정 번호 규칙(decision_ids)에 걸려 지워지므로 #을 붙인다
        cells = ["#" + r.get("case_id", ""), case_text(cases[r["case_id"]]) if r.get("case_id") in cases else "",
                 r.get("expected", ""), r.get("actual", ""), r.get("verdict", ""), note]
        lines.append("| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in cells) + " |")
    return red(app, "객관 지표", "\n".join(lines))


def build_packet(app, label, meta, scen, manifest, caps_dir, excerpt, objective, out, red, allow_missing):
    d = out / label
    img_dir = d / "images"
    if d.exists():
        shutil.rmtree(d)
    img_dir.mkdir(parents=True)
    m = meta[app]
    shared = scen["shared_situation"]
    parts = [f"# 서비스 {label}", "",
             "## 서비스 목적", red(app, "목적", m["purpose"]), "",
             "## 기능 목록", red(app, "기능 목록", "\n".join(f"- {x}" for x in m["features"])), "",
             "## 시나리오별 화면",
             f"두 서비스에 같은 대전 상황을 썼다. 내 팀: {', '.join(shared['my_team'])} / 상대 팀: {', '.join(shared['opp_team'])}. "
             f"규칙: 포켓몬 챔피언스 싱글, 6마리 중 3마리 선출.", ""]
    images = pick_images(manifest, app)
    results = latest_results(manifest, app)
    copied, missing = [], []
    for unit in UNIT_ORDER:
        base = unit.split(".")[0]
        if "." not in unit or unit.endswith(".unknown_name"):
            parts.append(f"### {base}. {scen['scenarios'][SCEN_KEY[base]]['goal']}")
        parts.append(scenario_lines(app, unit, scen, results, red))
        files = images.get(unit, [])
        if not files:
            missing.append(unit)
            parts += ["- 캡처: 없음", ""]
            continue
        seq = {}
        for f in files:
            key = (f.get("shot_index", 1), f.get("page", 1))
            seq.setdefault(key, len(seq) + 1)
            name = f"{unit.replace('.', '-')}_{seq[key]}_{f['viewport']}.png"
            src = caps_dir / f["file"]
            if not src.exists():
                raise SystemExit(f"manifest에 있는 캡처 파일이 없습니다: {src}")
            if f.get("sha256") and sha256(src) != f["sha256"]:
                raise SystemExit(f"캡처 파일 해시가 manifest와 다릅니다(바뀐 파일): {src}")
            shutil.copyfile(src, img_dir / name)
            copied.append({"packet": f"{label}/images/{name}", "source": f["file"], "sha256": sha256(src)})
            page_txt = f", {f['page']}번째 화면" if f.get("page", 1) > 1 else ""
            parts.append(f"{VIEW_TXT.get(f['viewport'], f['viewport'])}{page_txt}:\n[[img:{name}]]")
        parts.append("")
    if missing and not allow_missing:
        raise SystemExit(f"{app}: 캡처가 없는 시나리오 {missing}. 캡처를 마저 받거나(--scenario) 흐름 점검이면 --allow-missing")
    parts += ["## 코드 발췌", "같은 세 역할(계산 핵심 / 요청 처리 흐름 / 입력 검증·오류 처리), 최상위 함수 단위 원문, 300줄 상한.", "",
              red(app, "코드 발췌", excerpt), "",
              "## 객관 지표", objective_section(app, objective, red), ""]
    text = "\n".join(parts)
    (d / "packet.md").write_text(text, encoding="utf-8")
    return {"label": label, "images": len(copied), "chars": len(text), "missing_units": missing, "copied": copied}


def leak_scan(paths):
    """판정 입력(텍스트·파일 이름) 전체에서 흔적을 찾는다. [(파일, 찾은 글자)]"""
    found = []
    for p in paths:
        p = Path(p)
        if SKILL_PATH_RX.search(p.as_posix()) or LEAK_RX.search(p.name):
            found.append((str(p), p.name))
        if p.suffix in (".md", ".csv", ".txt", ".json"):
            for m in LEAK_RX.finditer(p.read_text(encoding="utf-8")):
                found.append((str(p), m.group(0)))
            if p.suffix == ".md":
                # 코드 블록 밖에 단독 A·B(내부 앱 글자)가 남았는지. 코드 안의 변수는 보지 않는다
                prose_lines, in_code = [], False
                for line in p.read_text(encoding="utf-8").splitlines():
                    if line.lstrip().startswith("```"):   # 줄 머리의 ```만 블록 경계(문장 속 "(```)"는 아님)
                        in_code = not in_code
                        continue
                    if not in_code:
                        prose_lines.append(re.sub(r"`[^`\n]*`", "", line))
                prose = "\n".join(prose_lines)
                for m in re.finditer(r"(?<![A-Za-z0-9_\[/])[AB](?![A-Za-z0-9_\]])", prose):
                    found.append((str(p), f"단독 앱 글자 '{m.group(0)}': …{prose[max(0, m.start() - 15):m.end() + 15]}…"))
                _, hits = redact(p.read_text(encoding="utf-8"))
                found += [(str(p), f"{r}:{t}") for r, t in hits if r not in ("decision_ids",)]
    return found


def build_codex(out, judge_label="openai-codex"):
    """Codex 수동 판정 묶음: 건마다 시스템 프롬프트 + 본문, 이미지 자리는 상대 경로. judge.render와 같은 글자."""
    import judge as jg
    jg.PACKETS = out
    cdir = out / "codex"
    if cdir.exists():
        shutil.rmtree(cdir)
    (cdir / "images").mkdir(parents=True)
    for label in ("X", "Y"):
        shutil.copytree(out / label / "images", cdir / "images" / label)
    rows = []
    for job in jg.plan():
        system, parts = jg.render(job, judge_label)
        lines, n = [system, ""], 0
        for kind, val in parts:
            if kind == "text":
                lines.append(val)
            else:
                rel = f"images/{Path(val).parent.parent.name}/{Path(val).name}"
                lines.append(f"\n[이미지: {rel} 를 열어 볼 것]\n")
                n += 1
        name = f"{job['run_id']}.md"
        (cdir / name).write_text("\n".join(lines), encoding="utf-8")
        rows.append({"run_id": job["run_id"], "mode": job["mode"], "app": job["app"] or "", "order": job["order"] or "",
                     "run": job["run"], "prompt_file": name, "image_count": n,
                     "save_answer_to": f"judges/raw/openai/{job['run_id']}.json"})
    with open(cdir / "runs.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (cdir / "README.md").write_text(
        "# 판정 작업 묶음\n\n"
        "- 이 폴더만 사용한다. 다른 파일은 열지 않는다.\n"
        "- `runs.csv`의 건마다 **새 대화**를 시작해 `prompt_file` 내용을 그대로 보내고, 안에 적힌 이미지 파일을 함께 본다.\n"
        "- 응답 JSON은 고치지 않고 `save_answer_to` 경로에 저장한다. 기록: `judges/raw/openai/log.csv` "
        "(`run_id,시각,모델 이름,재요청 횟수`).\n"
        "- 형식이 틀리면 같은 대화에서 최대 2회 \"출력 형식을 어겼습니다. 지정한 JSON 하나만, 다른 글자 없이 다시 출력하세요.\"를 보낸다.\n"
        "- 판정 중 파일 읽기 외의 도구(웹 검색 등)는 쓰지 않는다.\n", encoding="utf-8")
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--captures", default=EVAL / "captures", type=Path)
    ap.add_argument("--out", default=EVAL / "packets", type=Path)
    ap.add_argument("--objective", default=EVAL / "objective" / "results.csv", type=Path)
    ap.add_argument("--allow-missing", action="store_true")
    ap.add_argument("--reassign", action="store_true")
    ap.add_argument("--seed", type=int)
    a = ap.parse_args(argv)
    out, caps = a.out, a.captures
    import yaml
    scen = yaml.safe_load((EVAL / "scenarios" / "scenarios.yaml").read_text(encoding="utf-8"))
    meta_p, spec_p = EVAL / "packets" / "meta.json", EVAL / "packets" / "excerpt_spec.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    man_p = caps / "manifest.json"
    manifest = json.loads(man_p.read_text(encoding="utf-8")) if man_p.exists() else {"runs": [], "files": {}}
    if not manifest["files"] and not a.allow_missing:
        raise SystemExit(f"캡처가 없습니다({man_p}). python scripts/capture.py 를 먼저 실행")
    excerpts = {}
    for app in ("A", "B"):
        p = EVAL / "packets" / "_internal" / f"excerpt_{app}.md"
        if not p.exists():
            raise SystemExit(f"발췌가 없습니다: {p} (python scripts/excerpts.py)")
        excerpts[app] = p
    # 입력에 skill 파일이 섞이지 않았는지: 발췌 대상 파일 경로 검사
    spec = json.loads(spec_p.read_text(encoding="utf-8"))
    bad_src = [f"{app}:{rel}" for app in ("A", "B") for files in spec[app]["roles"].values() for rel in files
               if SKILL_PATH_RX.search(rel) or Path(rel).name in ("CLAUDE.md", "DESIGN.md", "agent.md", "TODOS.md")]
    if bad_src:
        raise SystemExit(f"발췌 대상에 skill·작업 문서가 있습니다: {bad_src}")

    # 캡처가 빠졌으면 아무것도 쓰기 전에 멈춘다(배정표·패킷 일부가 남지 않게)
    gaps = {app: [u for u in UNIT_ORDER if u not in pick_images(manifest, app)] for app in ("A", "B")}
    if any(gaps.values()) and not a.allow_missing:
        raise SystemExit("캡처가 없는 시나리오: " + ", ".join(f"{k} {v}" for k, v in gaps.items() if v)
                         + ". 캡처를 마저 받거나(capture.py --scenario) 흐름 점검이면 --allow-missing")
    out.mkdir(parents=True, exist_ok=True)
    map_p = out / "mapping.secret.json"
    if map_p.exists() and not a.reassign and a.seed is None:
        mapping = json.loads(map_p.read_text(encoding="utf-8"))
    else:
        seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1, 2**31)
        first = random.Random(seed).choice(["A", "B"])
        mapping = {"X": first, "Y": "B" if first == "A" else "A", "seed": seed}
        map_p.write_text(json.dumps(mapping) + "\n", encoding="utf-8")
    red = Redactor()
    info = {}
    for label in ("X", "Y"):
        app = mapping[label]
        info[label] = build_packet(app, label, meta, scen, manifest, caps,
                                   excerpts[app].read_text(encoding="utf-8"), a.objective, out, red, a.allow_missing)
    rows = build_codex(out)

    judge_inputs = [p for label in ("X", "Y") for p in (out / label).rglob("*") if p.is_file()]
    judge_inputs += [p for p in (out / "codex").rglob("*") if p.is_file()]
    judge_inputs += [EVAL / "judges" / "prompts" / n for n in ("system.md", "absolute.md", "pairwise.md")]
    leaks = leak_scan(judge_inputs)

    # 익명화 목록(판정 입력 아님): 규칙 + 이번에 지운 항목(패킷 본문) + 발췌 단계에서 지운 항목 + 화면 가림
    ex_rep_p = EVAL / "packets" / "_internal" / "excerpt_report.json"
    ex_rep = json.loads(ex_rep_p.read_text(encoding="utf-8")) if ex_rep_p.exists() else {"apps": {}}
    masked = {app: sum(f.get("masked_texts", 0) for f in manifest["files"].values() if f["app"] == app and f.get("page") == 1
                       and f.get("viewport") == "desktop") for app in ("A", "B")}
    doc = ["# 익명화 기록 (판정 입력 아님)", "",
           f"만든 시각 {datetime.now(timezone.utc).isoformat(timespec='seconds')}. 앱 글자 A/B로 적는다. X/Y 배정은 `mapping.secret.json`.", "",
           "## 규칙 (`scripts/anonymize.py`)", build_rules_doc(), "",
           "## 패킷에서 지우거나 빼는 것",
           "- 앱 이름·저장소 이름·폴더 이름 → 규칙으로 치환(위 표). 화면 속 서비스 이름 → 캡처 직전 DOM 글자를 `○○○`로 바꿈(`scripts/capture.py`)",
           "- skill·작업 문서(`.agents/`, `.claude/`, `skills-lock.json`, `CLAUDE.md`, `DESIGN.md`, `agent.md`, `TODOS.md`) → 패킷 입력으로 쓰지 않음. 최종 누출 검사로 확인",
           "- 제작 시간·제작 순서·제작 도구 → 패킷에 쓰지 않음(meta.json에도 없음)",
           "- 설계 리뷰·결정 번호, 과정 이름·요구사항 번호 → 규칙으로 지움(표시 없이)", "",
           "## 화면에서 가린 글자 수(데스크톱 첫 장면 기준 합계)",
           *(f"- {app}: {masked[app]}곳" for app in ("A", "B")), "",
           "## 코드 발췌에서 지운 항목 (`packets/_internal/excerpt_report.json`)", "", "| 앱 | 파일 | 정의 | 규칙 | 원문 |", "|---|---|---|---|---|"]
    for app in ("A", "B"):
        for h in ex_rep["apps"].get(app, {}).get("hits", []):
            doc.append(f"| {app} | {h['file']} | {h['def']} | {h['rule']} | `{h['text']}` |")
    doc += ["", "## 패킷 본문(목적·기능·시나리오·객관 지표)에서 지운 항목", "", "| 앱 | 위치 | 규칙 | 원문 |", "|---|---|---|---|"]
    doc += [f"| {h['app']} | {h['where']} | {h['rule']} | `{h['text']}` |" for h in red.hits if h["where"] != "코드 발췌"] or ["| - | - | - | 없음 |"]
    doc += ["", f"## 최종 누출 검사: {len(leaks)}건", *(f"- `{Path(p).name}`: `{t}`" for p, t in leaks)]
    (out / "anonymization.md").write_text("\n".join(doc) + "\n", encoding="utf-8")

    report = {"built": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "inputs": {"meta.json": sha256(meta_p), "meta_status": meta.get("status"), "excerpt_spec.json": sha256(spec_p),
                         **{f"excerpt_{k}.md": sha256(v) for k, v in excerpts.items()},
                         "manifest.json": sha256(man_p) if man_p.exists() else None,
                         "capture_runs": [r["run_id"] for r in manifest.get("runs", [])],
                         "objective": sha256(a.objective) if a.objective.exists() else None},
              "packets": {k: {kk: vv for kk, vv in v.items() if kk != "copied"} for k, v in info.items()},
              "codex_runs": len(rows), "redactions_in_packet_text": len([h for h in red.hits if h["where"] != "코드 발췌"]),
              "leaks": leaks, "allow_missing": a.allow_missing}
    (out / "build_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for label in ("X", "Y"):
        print(f"{label}: 이미지 {info[label]['images']}장, {info[label]['chars']:,}자, 캡처 없는 시나리오 {info[label]['missing_units'] or '없음'}")
    print(f"codex: {len(rows)}건 → {out / 'codex'}\n익명화 기록: {out / 'anonymization.md'}")
    if meta.get("status") != "approved":
        print(f"주의: packets/meta.json status={meta.get('status')!r} (목적·기능 목록은 사용자 확인 전 초안)")
    if leaks:
        raise SystemExit(f"누출 검사 실패 {len(leaks)}건: {leaks[:5]}")
    print("누출 검사: 0건")
    return report


if __name__ == "__main__":
    main()

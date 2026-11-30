"""Phase 2 화면 수집: scenarios.yaml(v2)의 시나리오를 Playwright로 두 앱에서 실행하고 캡처한다.

  python scripts/capture.py --plan                    # 실행할 단위와 예상 앱 LLM 요청 수만 출력(서버·브라우저 안 띄움)
  python scripts/capture.py --no-llm                  # LLM을 부르지 않는 화면만(S1 첫 화면, S4 빈 입력)
  python scripts/capture.py --confirm-llm             # 전체(앱 LLM을 부르는 단위는 --confirm-llm이 있어야 실행)
  python scripts/capture.py --only A --confirm-llm    # A만 (기본: A, B 모두)
  python scripts/capture.py --only B --scenario S4    # B의 S4 세 건만(S4.empty처럼 한 건만도 가능)
  python scripts/capture.py --env <경로>/.env         # 다른 위치의 .env를 복사 없이 읽는다(= JUDGE_EVAL_ENV)
  python scripts/capture.py --gap-a 15 --gap-b 60     # 앱 LLM 요청 사이 최소 간격(초). 무료 RPM 5 (STATUS 6절)

지킬 것(scenarios.yaml llm_call_policy): 시나리오는 데스크톱(1440×900)에서 한 번만 실행하고, 같은 화면을
390×844로 바꿔 모바일 캡처를 얻는다(모바일용으로 다시 요청하지 않는다). 그래서 모바일 캡처는 창 크기만 바꾼 것이고
터치·모바일 UA 흉내는 하지 않는다(manifest에 기록).

출력
  captures/{A,B}/{단위}[-{장면}][-p2]_{desktop|mobile}.png   예: S1_desktop.png, S2-result_mobile.png, S4-empty_desktop.png
  captures/{A,B}/{단위}.json      그 단위에서 앱이 받은 LLM 관련 응답 원문(패킷에는 넣지 않음, 근거 보관용)
  captures/manifest.json          실행 ID·커밋·시각·파일 해시. 다시 받은 단위만 바꾸고 나머지 기록은 남긴다(날짜를 나눠 받기)
  runs/capture-<실행 ID>/server_{A,B}.log   서버 로그(gitignore). 키 문자열이 있으면 지우고 그 사실만 기록

화면의 서비스 이름(A "한 턴 복기", B "Poke-Agent")은 캡처 직전 DOM 글자만 "○○○"로 바꿔 가린다(anonymize.py와 같은 규칙).
앱 코드는 고치지 않는다. 단계가 실패하면 고치지 않고 manifest에 실패로 남기고 다음 단위로 넘어간다.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

EVAL = Path(__file__).resolve().parents[1]
REPO = EVAL.parent
SCEN = EVAL / "scenarios" / "scenarios.yaml"
CAPS = EVAL / "captures"
MANIFEST = CAPS / "manifest.json"
MASK = "○○○"
# anonymize.RULES의 service_name·repo_folder와 같은 글자(브라우저 안에서 쓰려고 JS 정규식으로 옮김)
MASK_RX = r"한 ?턴 ?복기(?: 코치)?|Poke-?Agent(?:-claude)?|POKE_RAG"

UNITS = ["S1", "S2", "S5", "S3", "S4.unknown_name", "S4.empty", "S4.rule_mismatch"]   # 실행 순서(S5는 S2 화면에서 이어 감)
UNIT_ORDER = ["S1", "S2", "S3", "S4.unknown_name", "S4.empty", "S4.rule_mismatch", "S5"]  # 패킷에 싣는 순서
SCEN_KEY = {"S1": "S1_first_view", "S2": "S2_core_main", "S3": "S3_core_variant", "S4": "S4_bad_input", "S5": "S5_revise_and_rerun"}
# 앱 LLM을 부르는 요청 수(추정, 이 스크립트가 보내는 화면 요청 기준). B는 요청 1건 안에서 LLM을 2~4번 부른다(STATUS 1절).
EXPECTED_REQ = {
    "A": {"S1": 0, "S2": 1, "S5": 0, "S3": 1, "S4.unknown_name": 1, "S4.empty": 0, "S4.rule_mismatch": 1},
    "B": {"S1": 0, "S2": 2, "S5": 1, "S3": 1, "S4.unknown_name": 1, "S4.empty": 0, "S4.rule_mismatch": 2},
}
NEEDS = {"A": {"S5": "S2"}, "B": {"S3": "S2", "S5": "S2"}}   # 같은 화면·대화를 이어 써야 하는 단위
# 앱 LLM을 부르는 엔드포인트(POST). A 복기(/api/feature/review)는 REVIEW_SUMMARY_LLM=1일 때만 LLM을 쓴다(기본 꺼짐).
LLM_PATHS = {"A": ["/api/feature/review/extract"], "B": ["/api/chat"]}
RECORD_PATHS = {"A": ["/api/feature/review/extract", "/api/feature/review"], "B": ["/api/chat"]}
B_EN = {  # 직접 선택 목록에서 한국어 이름이 그대로 보이지 않을 때 값(영문 폼)으로 찾는다. smoke.py와 같은 값
    "한카리아스": "Garchomp", "망나뇽": "Dragonite", "어흥염": "Incineroar", "대도각참": "Kingambit", "팬텀": "Gengar",
    "워시로토무": "Rotom-Wash", "포푸니크": "Sneasler", "리자몽": "Charizard", "마기라스": "Tyranitar", "갸라도스": "Gyarados",
    "님피아": "Sylveon", "엘풍": "Whimsicott"}
WAIT_LLM_MS = 300_000


def llm_units(app):
    return {u for u, n in EXPECTED_REQ[app].items() if n}


def expand(selection, app, no_llm):
    """--scenario 값 → 실행할 단위 목록(실행 순서). S4는 세 건 전부, S4.empty는 한 건."""
    if selection:
        want = set()
        for s in selection.split(","):
            s = s.strip()
            s = next((k for k, v in SCEN_KEY.items() if v == s), s)  # S2_core_main 같은 전체 이름도 받는다
            hit = [u for u in UNITS if u == s or u.split(".")[0] == s]
            if not hit:
                raise SystemExit(f"알 수 없는 시나리오: {s!r} (예: S1, S2, S4, S4.empty)")
            want.update(hit)
    else:
        want = set(UNITS)
    if no_llm:
        want = {u for u in want if u not in llm_units(app) and u not in NEEDS[app]}
    for u, dep in NEEDS[app].items():
        if u in want and dep not in want:
            raise SystemExit(f"{app} {u}는 같은 실행에서 {dep} 화면을 이어 써야 합니다. --scenario에 {dep}도 넣으세요.")
    return [u for u in UNITS if u in want]


def file_stem(unit, shot=None, page=0):
    return unit.replace(".", "-") + (f"-{shot}" if shot else "") + ("-p2" if page else "")


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8").stdout.strip()
    except OSError:
        return ""


def load_manifest():
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"schema": 1, "runs": [], "files": {}}


# ---------------------------------------------------------------- 브라우저 쪽 도우미
JS_MASK = """(rx) => {
  const re = new RegExp(rx, "g"); let n = 0;
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let t = w.nextNode(); t; t = w.nextNode()) {
    const v = t.nodeValue; if (re.test(v)) { re.lastIndex = 0; t.nodeValue = v.replace(re, () => { n++; return "%s"; }); }
    re.lastIndex = 0;
  }
  for (const el of document.querySelectorAll("input, textarea")) {
    for (const a of ["placeholder", "value"]) { const v = el[a]; if (v && re.test(v)) { re.lastIndex = 0; el[a] = v.replace(re, () => { n++; return "%s"; }); } re.lastIndex = 0; }
  }
  return n;
}""" % (MASK, MASK)

# focus 요소(마지막 일치)를 화면 맨 위로 올리고, page=1이면 그 스크롤 영역을 한 화면(85%) 더 내린다.
# A는 문서 전체가, B는 대화 영역(#messages)이 스크롤된다. 두 앱 모두 "보이는 창 크기 그대로" 캡처한다(전체 페이지 아님).
JS_SCROLL = """([sel, page]) => {
  const el = sel ? [...document.querySelectorAll(sel)].filter(e => e.offsetParent !== null).pop() : null;
  const scrollable = n => { while (n && n !== document.body && n !== document.documentElement) {
      const s = getComputedStyle(n); if (/(auto|scroll)/.test(s.overflowY) && n.scrollHeight > n.clientHeight + 1) return n; n = n.parentElement; }
    return document.scrollingElement; };
  const sc = scrollable(el ? el.parentElement : null);
  if (el) el.scrollIntoView({block: "start"}); else { sc.scrollTop = 0; window.scrollTo(0, 0); }
  const top0 = sc.scrollTop, view = sc === document.scrollingElement ? innerHeight : sc.clientHeight;
  if (page > 0) sc.scrollTop = top0 + Math.round(view * 0.85);
  return {moved: sc.scrollTop !== top0, top: sc.scrollTop, rest: sc.scrollHeight - sc.scrollTop - view};
}"""

JS_PAGE_STATE = """() => ({
  fonts: [...document.fonts].filter(f => f.status === "loaded").map(f => f.family).filter((v, i, a) => a.indexOf(v) === i),
  // fonts.check()는 그 글꼴 정의가 아예 없어도 true라서 쓰지 않는다. 실제로 내려받아 쓰인 글꼴(loaded)만 본다
  pretendard_loaded: [...document.fonts].some(f => f.status === "loaded" && /Pretendard/i.test(f.family)),
  body_font: getComputedStyle(document.body).fontFamily,
  broken_images: [...document.images].filter(i => i.complete && i.naturalWidth === 0 && i.offsetParent !== null).length,
  images: [...document.images].filter(i => i.offsetParent !== null).length,
})"""


class LLMStop(RuntimeError):
    """앱 LLM이 실패(한도 초과 등)해서 더 요청하지 않고 멈춘다."""


def llm_failure(app, path, status, body):
    """앱 응답에서 LLM 실패 신호를 찾는다. 없으면 None.
    A: 문장 읽기 type=fail, reason=llm_unavailable(키·한도·네트워크 예외를 앱이 이렇게 묶는다), 또는 HTTP 429.
    B: error.code가 UPSTREAM_ERROR·TIMEOUT·INVALID_KEY(앱이 429도 UPSTREAM_ERROR로 묶는다), 또는 HTTP 5xx·429."""
    if status == 429 or status >= 500:
        return f"HTTP {status}"
    try:
        d = json.loads(body)
    except (TypeError, ValueError):
        return None
    if not isinstance(d, dict):
        return None
    if app == "A" and path.endswith("/extract") and d.get("type") == "fail" and d.get("reason") == "llm_unavailable":
        return "A 문장 읽기 llm_unavailable"
    if app == "B":
        bad = ("UPSTREAM_ERROR", "TIMEOUT", "INVALID_KEY")
        code = (d.get("error") or {}).get("code")
        if code in bad:
            return f"B {code}"
        # 응답 단계 LLM이 실패하면 B는 템플릿으로 대신 답하고 error를 비운다 → 이벤트에서 찾는다
        for e in d.get("events") or []:
            pl = e.get("payload") or {}
            if e.get("type") == "error" and pl.get("code") in bad:
                return f"B {pl.get('code')} ({e.get('step')}{', 템플릿 대체' if pl.get('fallback') else ''})"
    return None


def b_llm_calls(body):
    """B 응답 1건의 LLM 호출 수(앱 기록 기준, SDK 내부 재시도 max_retries=1은 셀 수 없음).
    analyze 단계 1회 + respond 단계 1회(상태가 ask·error가 아니고 계획 저장이 아닐 때. 실패해 템플릿으로 대체된 것도 1회 시도)."""
    try:
        d = json.loads(body)
    except (TypeError, ValueError):
        return 0
    steps = [e.get("step") for e in d.get("events") or [] if e.get("type") == "step_end"]
    n = 1 if "analyze" in steps or d.get("intent") else 0
    if "respond" in steps and d.get("status") not in ("ask", "error") and d.get("intent") != "save_plan":
        n += 1
    return n


def a_llm_calls(since_iso):
    """A의 문장 읽기 LLM 호출 수: 앱 기록(data/logs/reviews.jsonl, 앱이 쓰는 파일)에서 이번 실행 이후 extract 줄의 llm_calls 합.
    이 워크트리의 이 파일에는 평가 실행 기록만 있다. 문장 원문은 읽어 오지 않는다."""
    p = REPO / "POKE_RAG(한턴복기)" / "data" / "logs" / "reviews.jsonl"
    if not p.exists():
        return None
    n = 0
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        try:
            ts = datetime.fromisoformat(d.get("ts", ""))
        except (TypeError, ValueError):
            continue
        if d.get("kind") == "extract" and ts >= datetime.fromisoformat(since_iso):
            n += int(d.get("llm_calls") or 0)
    return n


class Runner:
    def __init__(self, app, page, vps, out_dir, run_id, gap, log):
        self.app, self.page, self.vps, self.out, self.run_id, self.gap, self.log = app, page, vps, out_dir, run_id, gap, log
        self.unit, self.files, self.responses, self.req, self.notes = None, [], {}, {}, {}
        self.last_llm = 0.0
        self.llm_error = None
        self.shots_in_unit = {}
        page.on("request", self._on_request)
        page.on("response", self._on_response)

    # ---- 요청 기록
    def _path(self, url):
        return re.sub(r"^https?://[^/]+", "", url).split("?")[0]

    def _on_request(self, req):
        if req.method == "POST" and self._path(req.url) in LLM_PATHS[self.app] and self.unit:
            self.req[self.unit] = self.req.get(self.unit, 0) + 1

    def _on_response(self, resp):
        path = self._path(resp.url)
        if resp.request.method == "POST" and path in RECORD_PATHS[self.app] and self.unit:
            try:
                body = resp.text()
            except Exception as e:  # noqa: BLE001  응답이 끊긴 경우
                body = f"<본문을 읽지 못함: {type(e).__name__}>"
            try:
                req_body = resp.request.post_data_json
            except Exception:  # noqa: BLE001
                req_body = None
            self.responses.setdefault(self.unit, []).append(
                {"path": path, "status": resp.status, "request": req_body, "body": body,
                 "at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
            why = llm_failure(self.app, path, resp.status, body)
            if why and not self.llm_error:
                self.llm_error = f"{self.unit}: {why}"

    def before_llm(self):
        """앱 LLM 요청 사이 최소 간격(무료 RPM 5). 첫 요청은 기다리지 않는다.
        앞 응답에서 LLM 실패(한도 429 포함)가 보였으면 더 보내지 않고 멈춘다(실패한 재시도도 한도를 먹는다)."""
        if self.llm_error:
            raise LLMStop(self.llm_error)
        wait = self.last_llm + self.gap - time.time()
        if self.last_llm and wait > 0:
            self.log(f"  {self.app}: LLM 요청 간격 {wait:.0f}초 대기")
            time.sleep(wait)
        self.last_llm = time.time()

    def note(self, key, value):
        self.notes.setdefault(self.unit, {})[key] = value

    # ---- 캡처
    def shot(self, shot=None, focus=None, pages=1):
        """같은 화면을 데스크톱 → 모바일 크기로 캡처한다. pages=2면 한 화면 더 내린 장면도(내려갈 곳이 있을 때만)."""
        made = []
        masked = self.page.evaluate(JS_MASK, MASK_RX)
        for vp_name, vp in self.vps.items():
            self.page.set_viewport_size(vp)
            self.page.wait_for_timeout(500)
            masked += self.page.evaluate(JS_MASK, MASK_RX)   # 크기에 따라 새로 그려지는 글자가 있을 수 있다
            for pg in range(pages):
                pos = self.page.evaluate(JS_SCROLL, [focus, pg])
                if pg and not pos["moved"]:
                    break
                self.page.wait_for_timeout(250)
                name = f"{file_stem(self.unit, shot, pg)}_{vp_name}.png"
                path = self.out / name
                self.page.screenshot(path=str(path))
                made.append({"file": f"{self.app}/{name}", "app": self.app, "unit": self.unit, "shot": shot or "", "page": pg + 1,
                             "viewport": vp_name, "width": vp["width"], "height": vp["height"]})
                if pos["rest"] <= 2:
                    break
        self.page.set_viewport_size(self.vps["desktop"])
        self.page.wait_for_timeout(300)
        n = self.shots_in_unit.get(self.unit, 0) + 1
        self.shots_in_unit[self.unit] = n
        for m in made:
            m.update(run_id=self.run_id, masked_texts=masked, shot_index=n,
                     captured_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        self.files += made
        self.note(f"state_{shot or 'main'}", self.page.evaluate(JS_PAGE_STATE))


# ---------------------------------------------------------------- A: 한 턴 문장 입력 → 확인 → 복기
def a_wait_extract(page):
    page.wait_for_function("""() => {
      const s = document.getElementById('nlStatus').textContent;
      const vis = id => !document.getElementById(id).classList.contains('hidden');
      return !document.getElementById('askBtn').disabled && (vis('confirmView') || vis('ruleView') || (s && !s.includes('읽는 중')));
    }""", timeout=WAIT_LLM_MS)
    page.wait_for_timeout(400)


def a_wait_review(page):
    page.wait_for_function("() => !document.querySelector('#resultBody .progress') && document.getElementById('resultBody').children.length",
                           timeout=WAIT_LLM_MS)
    page.wait_for_timeout(600)


def a_fresh(r, urls):
    r.page.goto(urls["A"] + "/")
    r.page.wait_for_selector("#askView:not(.hidden)")
    r.page.wait_for_load_state("networkidle")


def a_submit_text(r, text):
    r.page.fill("#nlInput", text)
    r.before_llm()
    r.page.click("#askBtn")
    a_wait_extract(r.page)


def a_go(r):
    if r.page.is_disabled("#goBtn"):
        r.note("go_disabled_reason", r.page.text_content("#goReason"))
        return False
    r.page.click("#goBtn")
    a_wait_review(r.page)
    return True


def run_a(r, urls, units, scen):
    page = r.page
    s = scen["scenarios"]
    # 접속(초대 토큰 → 쿠키). 비밀값이 든 주소는 기록하지 않는다.
    page.goto(urls["A_login"])
    page.wait_for_selector("#askView:not(.hidden), #gateView:not(.hidden)")
    page.wait_for_load_state("networkidle")
    for unit in units:
        r.unit = unit
        yield unit
        if unit == "S1":
            r.shot(focus=None, pages=2)
        elif unit == "S2":
            a_submit_text(r, s["S2_core_main"]["A"]["text"])
            r.shot("confirm", focus="#askView")
            if a_go(r):
                r.shot("result", focus="#resultView")
        elif unit == "S5":   # S2 결과에서 조건 고치기 → 명랑, 스피드 SP 32 → 다시 복기
            page.click("#editBtn")
            page.wait_for_selector("#confirmView:not(.hidden)")
            page.select_option("#myNature", "jolly")
            page.fill("#mySp", "S32")
            if a_go(r):
                r.shot(focus="#resultView", pages=2)
        elif unit == "S3":
            a_fresh(r, urls)
            a_submit_text(r, s["S3_core_variant"]["A"]["text"])
            if a_go(r):
                r.shot(focus="#resultView", pages=2)
            else:
                r.shot(focus="#askView")
        elif unit.startswith("S4."):
            case = next(c for c in s["S4_bad_input"]["cases"] if c["id"] == unit[3:])
            a_fresh(r, urls)
            if case["id"] == "empty":   # 빈 입력으로 복기하기
                page.click("#askBtn")
                page.wait_for_timeout(500)
                r.note("status_text", page.text_content("#nlStatus"))
            else:
                a_submit_text(r, case["A"])
                r.note("status_text", page.text_content("#nlStatus"))
                r.note("go_disabled", page.is_disabled("#goBtn") if page.is_visible("#goBtn") else None)
            r.shot(focus="#askView")


# ---------------------------------------------------------------- B: 팀 입력(직접 선택·대화) → 선출 추천
def b_wait_reply(page):
    page.wait_for_function("() => !document.querySelector('#messages .typing') && !document.getElementById('send').disabled",
                           timeout=WAIT_LLM_MS)
    page.wait_for_timeout(800)


def b_rule_and_mode(page, mode):
    page.click('[data-game="champions"]')
    page.click('[data-battle="singles"]')
    page.click(f'[data-mode="{mode}"]')
    page.wait_for_timeout(200)


def b_pick(page, side, names):
    for name in names:
        page.click(f'.team[data-side="{side}"] .slot:not(.filled)')
        page.fill("#pk-q", name)
        item = page.locator(f'.pk-item[data-l="{name}"]')
        try:
            item.first.wait_for(timeout=15_000)
        except Exception:  # noqa: BLE001  목록 글자가 다르면 영문 폼 값으로 찾는다
            item = page.locator(f'.pk-item[data-v="{B_EN.get(name, name)}"]')
            item.first.wait_for(timeout=15_000)
        item.first.click()
        page.wait_for_timeout(250)


def b_fill_picker(r, my, opp):
    page = r.page
    b_rule_and_mode(page, "pick")
    page.click("#pk-clear")
    b_pick(page, "my", my)
    b_pick(page, "opp", opp)
    if page.is_visible(".picker-search"):
        page.keyboard.press("Escape")
    r.note("picked", {"my": page.locator('.team[data-side="my"] .slot.filled').count(),
                      "opp": page.locator('.team[data-side="opp"] .slot.filled').count()})


def b_answer_mega_none(r):
    """'메가스톤을 든 포켓몬' 질문이 오면 내 팀은 모두 '스톤 없음'을 고르고 이대로 계산(시나리오: 메가스톤 없음).
    상대 메가 예상은 건드리지 않는다(smoke.py와 같은 조건)."""
    page = r.page
    card = page.locator("#messages .msg.agent").last.locator(".clarify.mega:not(.mega-fold)")
    if not card.count():
        return False
    for chip in card.locator('.mega-chip[data-group^="my:"][data-value="none"]').all():
        chip.click()
    r.note("mega_ask", True)
    r.before_llm()
    card.locator(".primary").click()
    b_wait_reply(page)
    return True


def b_close_picker_search(r):
    """결과가 나온 뒤에도 '직접 선택' 검색 목록이 열려 있으면(빈 칸이 남은 경우 앱이 열어 둔다) 사용자가 할 법한 동작으로 닫는다.
    순서: Escape → 목록 밖(대화 영역) 클릭 → '대화로 입력' 전환. 시도마다 닫혔는지 manifest에 남긴다(LLM 호출 없음)."""
    page = r.page
    vis = lambda: page.is_visible(".picker-search")  # noqa: E731
    if not vis():
        r.note("picker_search_after_result", "닫혀 있음")
        return
    tried = []
    for name, act in (("Escape 키", lambda: page.keyboard.press("Escape")),
                      ("목록 밖(대화 영역) 클릭", lambda: page.mouse.click(*_messages_point(page))),
                      ("'대화로 입력' 전환", lambda: page.click('[data-mode="chat"]'))):
        act()
        page.wait_for_timeout(300)
        tried.append({"action": name, "closed": not vis()})
        if not vis():
            break
    r.note("picker_search_after_result", {"open_after_result": True, "tried": tried,
                                          "closed_by": next((t["action"] for t in tried if t["closed"]), None)})


def _messages_point(page):
    box = page.locator("#messages").bounding_box()
    return box["x"] + box["width"] - 20, box["y"] + 20


def b_send(r, text):
    r.page.fill("#input", text)
    r.before_llm()
    r.page.click("#send")
    b_wait_reply(r.page)


def b_last_status(r):
    st = r.page.locator("#messages .msg.agent").last.locator(".meta-line .badge").first
    r.note("status_badge", st.text_content().strip() if st.count() else None)


def run_b(r, urls, units, scen):
    page = r.page
    shared = scen["shared_situation"]
    s = scen["scenarios"]
    page.goto(urls["B"] + "/app/")
    page.wait_for_selector("#messages")
    page.wait_for_load_state("networkidle")
    last_agent = "#messages .msg.agent"
    for unit in units:
        r.unit = unit
        yield unit
        if unit == "S1":
            r.shot(focus=None, pages=2)
        elif unit == "S2":   # 챔피언스·싱글 6→3 → 직접 선택 → 선출 추천 받기 → (메가스톤 없음) → 결과
            b_fill_picker(r, shared["my_team"], shared["opp_team"])
            r.shot("input", focus=None)
            r.before_llm()
            page.click("#pk-go")
            b_wait_reply(page)
            b_answer_mega_none(r)
            b_last_status(r)
            r.shot("result", focus=last_agent)
        elif unit in ("S3", "S5"):   # S2와 같은 대화에 이어서 문장 전송
            key = "S3_core_variant" if unit == "S3" else "S5_revise_and_rerun"
            page.click('[data-mode="chat"]')
            b_send(r, s[key]["B"]["message"])
            b_answer_mega_none(r)
            b_last_status(r)
            r.shot(focus=last_agent, pages=2)
        elif unit.startswith("S4."):
            cid = unit[3:]
            page.click("#new-session")
            if cid == "unknown_name":   # 대화로 입력. 화면 예시 칩과 같은 "내 팀: … / 상대 팀: …" 형식(smoke.py와 같은 조건)
                b_rule_and_mode(page, "chat")
                opp = next(c for c in s["S4_bad_input"]["cases"] if c["id"] == cid)["B"]
                opp = re.sub(r'^대화로 입력\s*"?|"$', "", opp).strip()
                msg = f"내 팀: {', '.join(shared['my_team'])} / {opp}. 3마리 뭐 뽑아?"
                r.note("message", msg)
                b_send(r, msg)
                b_last_status(r)
                r.shot(focus=last_agent)
            elif cid == "empty":   # 팀을 비운 채 선출 추천 받기
                b_rule_and_mode(page, "pick")
                page.click("#pk-clear")
                r.note("pk_go_disabled", page.is_disabled("#pk-go"))
                if not page.is_disabled("#pk-go"):
                    r.before_llm()
                    page.click("#pk-go")
                    b_wait_reply(page)
                r.shot(focus=None)
            elif cid == "rule_mismatch":   # 상대 팀 5마리만 입력하고 선출 추천 받기
                b_fill_picker(r, shared["my_team"], shared["opp_team"][:5])
                r.before_llm()
                page.click("#pk-go")
                b_wait_reply(page)
                b_answer_mega_none(r)
                b_last_status(r)
                b_close_picker_search(r)   # 빈 칸(6번째)의 검색 목록이 결과를 가리면 닫는다(2026-11-30 사용자 결정)
                r.shot(focus=last_agent)


# ---------------------------------------------------------------- 실행
def scrub_log(path, secrets):
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    found = any(s and s in text for s in secrets)
    if found:
        for s in secrets:
            if s:
                text = text.replace(s, "***")
        path.write_text(text, encoding="utf-8")
    return {"path": str(path.relative_to(EVAL)).replace("\\", "/"), "sha256": sha256(path), "bytes": path.stat().st_size,
            "secret_removed": found}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=["A", "B"])
    ap.add_argument("--scenario", help="쉼표로: S1,S2,S3,S4,S5 또는 S4.unknown_name / S4.empty / S4.rule_mismatch")
    ap.add_argument("--no-llm", action="store_true", help="앱 LLM을 부르지 않는 화면만. 서버에는 쓸 수 없는 키를 넘기고 LLM 요청을 브라우저에서 막는다")
    ap.add_argument("--gap-a", type=float, default=15.0, help="A의 LLM 요청 사이 최소 간격(초)")
    ap.add_argument("--gap-b", type=float, default=60.0, help="B의 LLM 요청 사이 최소 간격(초). B는 요청 1건에 LLM 2~4회")
    ap.add_argument("--env", help=".env 경로(기본 judge-eval/.env, 또는 환경변수 JUDGE_EVAL_ENV)")
    ap.add_argument("--plan", action="store_true", help="실행할 단위와 예상 요청 수만 출력")
    ap.add_argument("--headed", action="store_true", help="브라우저 창을 띄워 본다(확인용)")
    ap.add_argument("--confirm-llm", action="store_true", help="앱 LLM을 부르는 단위를 실제로 실행(무료 한도를 쓴다)")
    args = ap.parse_args()
    if args.env:
        os.environ["JUDGE_EVAL_ENV"] = str(Path(args.env).resolve())

    import yaml
    scen = yaml.safe_load(SCEN.read_text(encoding="utf-8"))
    if scen.get("version") != 2:
        raise SystemExit(f"scenarios.yaml version {scen.get('version')}: 이 스크립트는 v2 형식을 읽는다")
    vps = scen["viewports"]
    apps = [args.only] if args.only else ["A", "B"]
    todo = {a: expand(args.scenario, a, args.no_llm) for a in apps}
    total = {a: sum(EXPECTED_REQ[a][u] for u in todo[a]) for a in apps}
    print("| 앱 | 단위 | 예상 앱 LLM 요청 |\n|---|---|---|")
    for a in apps:
        print(f"| {a} | {', '.join(todo[a]) or '-'} | {total[a]} |")
    print("B는 요청 1건 안에서 LLM을 2~4번 부른다(실제 LLM 호출 수는 요청 수의 2~4배, 추정). "
          f"간격: A {args.gap_a:.0f}초, B {args.gap_b:.0f}초")
    if args.plan:
        return
    if not any(todo.values()):
        raise SystemExit("실행할 단위가 없습니다")
    if any(total.values()) and not args.confirm_llm:
        raise SystemExit("앱 LLM을 부르는 단위가 있습니다. 위 예상 요청 수를 확인하고 --confirm-llm을 붙여 다시 실행하세요"
                         "(LLM 없이: --no-llm)")

    from serve import load_env, servers
    env = load_env()
    if not args.no_llm and not env.get("GEMINI_API_KEY"):
        raise SystemExit("GEMINI_API_KEY가 없습니다(.env). 키 없이 할 수 있는 캡처는 --no-llm")
    from playwright.sync_api import sync_playwright
    from importlib.metadata import version
    pw_version = version("playwright")

    run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + ("-nollm" if args.no_llm else "")
    run_dir = EVAL / "runs" / f"capture-{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)
    log_lines = []

    def log(msg):
        print(msg, flush=True)
        log_lines.append(msg)

    man = load_manifest()
    head = git("rev-parse", "HEAD")
    run = {"run_id": run_id, "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "git_commit": head, "git_branch": git("rev-parse", "--abbrev-ref", "HEAD"),
           "git_dirty": bool(git("status", "--porcelain")),
           "app_tree": {"A": git("rev-parse", "HEAD:POKE_RAG(한턴복기)"), "B": git("rev-parse", "HEAD:Poke-Agent-claude")},
           "app_dirty": {"A": bool(git("status", "--porcelain", "--", "POKE_RAG(한턴복기)")),
                         "B": bool(git("status", "--porcelain", "--", "Poke-Agent-claude"))},
           "scenarios_sha256": sha256(SCEN), "scenarios_version": scen.get("version"),
           "mode": "no-llm" if args.no_llm else "llm", "app_llm_model": None if args.no_llm else env.get("APP_LLM_MODEL", "gemini-3.5-flash"),
           "viewports": vps, "mobile_method": "같은 페이지에서 창 크기만 390×844로 바꿈(모바일 UA·터치 흉내 없음, devicePixelRatio 1)",
           "screenshot": "보이는 창 크기 그대로(전체 페이지 아님). 장면마다 최대 2장(한 화면 더 내린 장면)",
           "masking": f"캡처 직전 DOM 글자에서 /{MASK_RX}/ → {MASK}",
           "gaps_sec": {"A": args.gap_a, "B": args.gap_b}, "playwright": pw_version, "units": todo, "results": []}
    secrets = [env.get("GEMINI_API_KEY", ""), *(t.split(":", 1)[-1] for t in env.get("A_INVITE_TOKENS", "").split(",") if ":" in t)]

    with servers(run_dir, llm=not args.no_llm, apps=tuple(a for a in apps if todo[a])) as urls, sync_playwright() as p:
        browser = p.chromium.launch(headless=not args.headed)
        run["browser"] = {"name": "chromium", "version": browser.version}
        stop_all = None   # 앱 LLM 실패(한도 등)가 보이면 이후 단위·앱은 실행하지 않는다
        for app in apps:
            if not todo[app]:
                continue
            if stop_all:
                run["results"] += [{"app": app, "unit": u, "status": "not_run", "error": f"앞에서 LLM 실패로 멈춤 ({stop_all})"}
                                   for u in todo[app]]
                continue
            out = CAPS / app
            out.mkdir(parents=True, exist_ok=True)
            ctx = browser.new_context(viewport=vps["desktop"], device_scale_factor=1, locale="ko-KR",
                                      timezone_id="Asia/Seoul", color_scheme="light")
            page = ctx.new_page()
            page.set_default_timeout(30_000)
            failed_req = []
            page.on("requestfailed", lambda rq, f=failed_req: f.append(re.sub(r"\?.*$", "", rq.url)))
            if args.no_llm:   # 이중 안전장치: LLM 엔드포인트로 가는 요청은 브라우저에서 끊는다
                blocked = RECORD_PATHS[app]
                page.route(re.compile(r"^https?://127\.0\.0\.1:\d+(" + "|".join(map(re.escape, blocked)) + r")(\?.*)?$"),
                           lambda route: route.abort() if route.request.method == "POST" else route.continue_())
            r = Runner(app, page, vps, out, run_id, args.gap_a if app == "A" else args.gap_b, log)
            gen = (run_a if app == "A" else run_b)(r, urls, todo[app], scen)
            done_units = []
            while True:
                t0 = time.time()
                try:
                    unit = next(gen)
                except StopIteration:
                    unit = None
                except Exception as e:  # noqa: BLE001  단계 실패는 고치지 않고 기록
                    unit = r.unit
                    if done_units and done_units[-1]["unit"] == unit:
                        done_units[-1]["status"] = "failed"
                    log(f"{app} {unit}: 실패 {type(e).__name__}: {str(e).splitlines()[0][:200]}")
                    run["results"].append({"app": app, "unit": unit, "status": "failed",
                                           "error": f"{type(e).__name__}: {str(e).splitlines()[0][:300]}",
                                           "app_llm_requests": r.req.get(unit, 0), "notes": r.notes.get(unit, {})})
                    try:
                        r.shot("error", focus=None)   # 실패한 순간의 화면(패킷에는 넣지 않음)
                    except Exception:  # noqa: BLE001
                        pass
                    if r.llm_error:
                        stop_all = r.llm_error
                        log(f"{app}: 앱 LLM 실패 감지 → 여기서 멈춤 ({stop_all})")
                        rest = todo[app][todo[app].index(unit) + 1:]
                        run["results"] += [{"app": app, "unit": u, "status": "not_run", "error": f"LLM 실패로 멈춤 ({stop_all})"}
                                           for u in rest]
                        break
                    # 실패한 단위가 뒤 단위의 전제(S2)면 그 뒤는 이어 갈 수 없다
                    if any(dep == unit for dep in NEEDS[app].values()):
                        for u in todo[app][todo[app].index(unit) + 1:]:
                            if NEEDS[app].get(u) == unit:
                                run["results"].append({"app": app, "unit": u, "status": "skipped", "error": f"{unit} 실패"})
                    gen = (run_a if app == "A" else run_b)(r, urls, [u for u in todo[app][todo[app].index(unit) + 1:]
                                                                      if NEEDS[app].get(u) != unit], scen)
                    continue
                # 앞 단위가 끝났다
                if done_units and done_units[-1]["status"] == "running":
                    prev = done_units[-1]
                    prev.update(status="ok", sec=round(time.time() - prev.pop("_t"), 1))
                    if r.llm_error:   # 화면은 끝까지 갔지만 그 사이 LLM이 실패했다 → 결과 화면이 실패 화면일 수 있다
                        prev.update(status="llm_failed", error=r.llm_error)
                        stop_all = r.llm_error
                        log(f"{app} {prev['unit']}: 앱 LLM 실패 감지 → 여기서 멈춤 ({stop_all})")
                        rest = todo[app][todo[app].index(prev["unit"]) + 1:]
                        if unit is not None:
                            run["results"] += [{"app": app, "unit": u, "status": "not_run",
                                                "error": f"LLM 실패로 멈춤 ({stop_all})"} for u in rest]
                        break
                if unit is None:
                    break
                done_units.append({"app": app, "unit": unit, "status": "running", "_t": t0})
                log(f"{app} {unit}: 시작")
            for d in done_units:
                d.pop("_t", None)
                if d["status"] == "running":
                    d["status"] = "failed"
                if not any(x["app"] == app and x["unit"] == d["unit"] for x in run["results"]):
                    d.update(app_llm_requests=r.req.get(d["unit"], 0), notes=r.notes.get(d["unit"], {}))
                    run["results"].append(d)
            # 파일 기록: 다시 받은 단위의 예전 파일은 지운다
            redone = {f["unit"] for f in r.files}
            for k in [k for k, v in man["files"].items() if v["app"] == app and v["unit"] in redone]:
                old = CAPS / k
                if old.exists() and k not in {f["file"] for f in r.files}:
                    old.unlink()
                man["files"].pop(k)
            for f in r.files:
                path = CAPS / f["file"]
                f.update(sha256=sha256(path), bytes=path.stat().st_size)
                man["files"][f["file"]] = f
            for unit, resps in r.responses.items():
                (out / f"{unit}.json").write_text(json.dumps(resps, ensure_ascii=False, indent=1), encoding="utf-8")
            # 앱 기록 기준 LLM 호출 수(단위별). A는 앱 로그 합계만 알 수 있다
            per_unit = {u: sum(b_llm_calls(x["body"]) for x in rs if x["path"] == "/api/chat") for u, rs in r.responses.items()}                 if app == "B" else {}
            run.setdefault("app_llm_calls", {})[app] = {
                "total": a_llm_calls(run["started"]) if app == "A" else sum(per_unit.values()), "per_unit": per_unit,
                "screen_requests": dict(r.req), "llm_error": r.llm_error,
                "basis": "A: 앱 로그 data/logs/reviews.jsonl의 extract llm_calls 합" if app == "A"
                else "B: 응답 이벤트로 센 analyze+respond 호출 수",
                "not_counted": "LLM SDK 내부 재시도(두 앱 모두 max_retries=1)는 앱 기록에 남지 않아 세지 못함"}
            run.setdefault("failed_requests", {})[app] = sorted(set(failed_req))
            ctx.close()
        browser.close()
    run["ended"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    run["server_logs"] = [x for x in (scrub_log(run_dir / f"server_{a}.log", secrets) for a in ("A", "B")) if x]
    if args.no_llm and any(x.get("app_llm_requests") for x in run["results"]):
        run["warning"] = "no-llm 실행에서 LLM 엔드포인트 요청이 감지됨(브라우저에서 차단됨)"
    man["runs"].append(run)
    MANIFEST.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    (run_dir / "capture.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    ok = sum(x["status"] == "ok" for x in run["results"])
    print(f"\n단위 {len(run['results'])}개 중 성공 {ok}. 캡처 {sum(1 for f in man['files'].values() if f['run_id'] == run_id)}장 → {CAPS}")
    print(f"manifest: {MANIFEST}\n서버 로그: {run_dir}")
    if ok < len(run["results"]):
        sys.exit(2)


if __name__ == "__main__":
    main()

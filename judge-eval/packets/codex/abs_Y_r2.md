당신은 웹 서비스를 평가하는 심사위원입니다. 평가 대상은 포켓몬 대전 보조 웹 서비스이며, 서비스 이름은 X 또는 Y로만 표시됩니다.

규칙:
1. 제공된 패킷(서비스 목적, 기능 목록, 시나리오별 화면 캡처, 코드 발췌, 객관 지표)만 근거로 판단합니다. 패킷에 없는 정보는 추측하지 않습니다.
2. 기능의 개수가 아니라 "그 서비스가 스스로 밝힌 목적을 얼마나 잘 달성했는가"를 봅니다. 기능이 많다는 이유만으로 점수를 올리지 않습니다.
3. 답변이 길거나 화면이 화려하다는 것 자체는 근거가 아닙니다.
4. 제작자, 제작 도구, 제작 시간은 평가에 넣지 않습니다(패킷에도 없습니다).
5. 출력은 지정된 JSON 하나뿐입니다. 코드 블록 표시(```), 설명 문장, 앞뒤 공백 줄을 붙이지 않습니다.


# 절대 평가

아래 패킷은 서비스 Y 하나에 대한 자료입니다. 다른 서비스와 비교하지 말고 이 서비스만 평가하세요.

## 루브릭 (항목마다 1~5 정수)

### accuracy — 기능 정확성
- 5: 계산·판정 결과가 객관 지표와 화면에서 일관되게 맞고, 근거(수치·조건)를 함께 보여 준다
- 4: 대부분 맞고, 틀리거나 빠진 경우가 드물며 사소하다
- 3: 맞는 결과와 틀리거나 근거가 불분명한 결과가 섞여 있다
- 2: 핵심 결과에 오류가 여러 번 보이거나 근거를 확인할 수 없다
- 1: 핵심 기능이 동작하지 않거나 결과가 대부분 틀렸다

### purpose_fit — 목적 대비 완성도 (서비스 범위가 아니라, 스스로 밝힌 목적을 얼마나 달성했나)
- 5: 밝힌 목적의 핵심 질문에 끝까지 답하고, 빠진 단계가 없다
- 4: 목적은 달성하지만 일부 단계가 약하거나 사용자가 보충해야 한다
- 3: 목적의 절반 정도만 달성한다
- 2: 목적과 관련된 기능은 있으나 실제 답에 이르지 못하는 경우가 많다
- 1: 밝힌 목적을 달성하지 못한다

### usability — 사용성 (처음 온 사용자가 막힘 없이 쓸 수 있나)
- 5: 첫 화면에서 할 일이 분명하고, 입력 실수에도 다음 행동을 안내한다
- 4: 대체로 막힘이 없고, 한두 군데 설명이 부족하다
- 3: 설명을 읽거나 시행착오를 거쳐야 쓸 수 있다
- 2: 여러 단계에서 무엇을 해야 할지 알기 어렵다
- 1: 첫 사용자가 혼자서는 핵심 기능까지 가기 어렵다

### ui — UI 시각 품질 (데스크톱·모바일 캡처 기준)
- 5: 위계·여백·정렬·글자 크기가 일관되고, 모바일에서도 깨지지 않는다
- 4: 대체로 정돈됐고, 사소한 어긋남이 있다
- 3: 쓸 수는 있으나 정렬·밀도·대비에 눈에 띄는 문제가 있다
- 2: 겹침·잘림·읽기 어려운 대비 등 문제가 여러 곳이다
- 1: 화면이 깨지거나 읽기 어렵다

### code — 코드 품질 (발췌 기준: 가독성, 구조, 오류 처리)
- 5: 책임이 잘 나뉘고 이름이 명확하며, 입력 검증과 오류 처리가 일관된다
- 4: 대체로 읽기 쉽고, 오류 처리에 작은 빈틈이 있다
- 3: 동작은 이해되나 구조나 오류 처리가 고르지 않다
- 2: 읽기 어렵거나 오류 처리가 자주 빠져 있다
- 1: 구조를 파악하기 어렵고 오류 처리가 거의 없다

## 출력 형식 (이 JSON 하나만)
{"judge_model":"openai-codex","mode":"absolute","app":"Y","order":null,"run":2,
 "scores":{"accuracy":0,"purpose_fit":0,"usability":0,"ui":0,"code":0},
 "pairwise":null,
 "rationale":["근거 1","근거 2","근거 3"]}

- scores의 0을 1~5 정수로 바꿉니다.
- rationale은 정확히 3개이고, 각 항목은 패킷의 구체적 장면·수치를 가리키는 한 문장입니다.

## 패킷
# 서비스 Y

## 서비스 목적
포켓몬 대전에서 납득되지 않은 한 턴을 문장으로 적으면, 데미지와 스피드를 계산해 그런 결과가 나온 이유와 상대가 들고 있었을 도구·배분을 알려 준다.

## 기능 목록
- 한 턴을 자연어 한 문장으로 입력(예시 버튼 제공)
- 읽어 낸 내용(내·상대 포켓몬, 기술, 공격 측, 결과)을 보여 주고 고칠 수 있는 확인 화면
- 문장을 읽지 못하면 칸을 직접 채우는 입력으로 전환
- 더 정확하게 적기: 내 성격·도구·능력치 배분, 상대 배분, 맞기 전 HP
- 복기 결과: 16단계 난수 데미지, 스피드 비교, 상대 도구·배분 후보별 가능성 순위, 두 통계 기준이 다르면 둘 다 표시
- 결과 피드백(그 턴이 진짜 패인이었는지), 새 턴 복기, 기록 삭제 요청

## 시나리오별 화면
두 서비스에 같은 대전 상황을 썼다. 내 팀: 한카리아스, 망나뇽, 어흥염, 대도각참, 팬텀, 워시로토무 / 상대 팀: 포푸니크, 리자몽, 마기라스, 갸라도스, 님피아, 엘풍. 규칙: 포켓몬 챔피언스 싱글, 6마리 중 3마리 선출.

### S1. 처음 들어온 사용자가 무슨 서비스인지 이해할 수 있는가
- 진행: 접속(초대 토큰 쿠키 발급) → 첫 화면
데스크톱 1440×900:


[이미지: images/Y/S1_1_desktop.png 를 열어 볼 것]


모바일 390×844:


[이미지: images/Y/S1_1_mobile.png 를 열어 볼 것]



### S2. 같은 대전 상황으로 주 기능을 한 번 수행한다
- 입력 문장: "내 한카리아스가 상대 포푸니크보다 늦게 움직였고, 인파이트 한 방에 쓰러졌어"
- 진행: 입력 → 복기하기 → 확인 화면 → 이대로 복기 → 결과
데스크톱 1440×900:


[이미지: images/Y/S2_1_desktop.png 를 열어 볼 것]


모바일 390×844:


[이미지: images/Y/S2_1_mobile.png 를 열어 볼 것]


데스크톱 1440×900:


[이미지: images/Y/S2_2_desktop.png 를 열어 볼 것]


모바일 390×844:


[이미지: images/Y/S2_2_mobile.png 를 열어 볼 것]



### S3. 다른 대면 하나로 핵심 계산을 다시 본다(버팀·스피드)
- 입력 문장: "상대 포푸니크가 내 팬텀보다 먼저 지옥찌르기를 썼는데, 내 팬텀은 HP 25~50% 남기고 버텼어"
- 진행: 입력 → 복기하기 → 이대로 복기 → 결과
데스크톱 1440×900:


[이미지: images/Y/S3_1_desktop.png 를 열어 볼 것]


모바일 390×844:


[이미지: images/Y/S3_1_mobile.png 를 열어 볼 것]


데스크톱 1440×900, 2번째 화면:


[이미지: images/Y/S3_2_desktop.png 를 열어 볼 것]


모바일 390×844, 2번째 화면:


[이미지: images/Y/S3_2_mobile.png 를 열어 볼 것]



### S4. 잘못된 입력·경계 사례 처리
- 경우: `unknown_name`
- 입력: 내 피카츄몽이 상대 포푸니크한테 한 방에 쓰러졌어
데스크톱 1440×900:


[이미지: images/Y/S4-unknown_name_1_desktop.png 를 열어 볼 것]


모바일 390×844:


[이미지: images/Y/S4-unknown_name_1_mobile.png 를 열어 볼 것]



- 경우: `empty`
- 입력: 빈 입력으로 복기하기
데스크톱 1440×900:


[이미지: images/Y/S4-empty_1_desktop.png 를 열어 볼 것]


모바일 390×844:


[이미지: images/Y/S4-empty_1_mobile.png 를 열어 볼 것]



- 경우: `rule_mismatch`
- 입력: 내 팬텀이 지진으로 상대 리자몽을 공격했어
데스크톱 1440×900:


[이미지: images/Y/S4-rule_mismatch_1_desktop.png 를 열어 볼 것]


모바일 390×844:


[이미지: images/Y/S4-rule_mismatch_1_mobile.png 를 열어 볼 것]



### S5. 결과를 본 뒤 조건을 바꿔 다시 해 볼 수 있는가
- 진행: S2의 결과에서 조건 고치기 / 더 정확하게 적기 → 내 한카리아스: 명랑, 스피드 SP 32 → 다시 복기 → 결과
데스크톱 1440×900:


[이미지: images/Y/S5_1_desktop.png 를 열어 볼 것]


모바일 390×844:


[이미지: images/Y/S5_1_mobile.png 를 열어 볼 것]


데스크톱 1440×900, 2번째 화면:


[이미지: images/Y/S5_2_desktop.png 를 열어 볼 것]


모바일 390×844, 2번째 화면:


[이미지: images/Y/S5_2_mobile.png 를 열어 볼 것]



## 코드 발췌
같은 세 역할(계산 핵심 / 요청 처리 흐름 / 입력 검증·오류 처리), 최상위 함수 단위 원문, 300줄 상한.

### 계산 핵심

`prep/calculator.py` · `check_sp` (9줄)
```python
def check_sp(sp):
    """SP 입력 검증: 스탯당 0~32, 합계 66 이하."""
    unknown = set(sp) - set(STATS)
    if unknown:
        raise ValueError(f"알 수 없는 스탯: {sorted(unknown)}")
    if any(not isinstance(v, int) or not 0 <= v <= SP_PER_STAT for v in sp.values()):
        raise ValueError(f"SP는 스탯당 0~{SP_PER_STAT} 정수여야 합니다: {sp}")
    if sum(sp.values()) > SP_TOTAL:
        raise ValueError(f"SP 합계는 {SP_TOTAL} 이하여야 합니다: {sum(sp.values())}")
```

`prep/calculator.py` · `hp_stat` (3줄)
```python
def hp_stat(base, sp):
    """HP = 종족값 + SP + 75"""
    return base + sp + 75
```

`prep/calculator.py` · `other_stat` (3줄)
```python
def other_stat(base, sp, nature_pct=100):
    """그 외 = floor((종족값 + SP + 20) × 보정). 보정은 정수 %(110/100/90)로 받아 부동소수 오차를 피한다."""
    return (base + sp + 20) * nature_pct // 100
```

`prep/calculator.py` · `poke_round` (5줄)
```python
def poke_round(x):
    """가장 가까운 정수로 반올림, 0.5는 내림 ('rounding down at 0.5')."""
    x = Fraction(x)
    n = x.numerator // x.denominator
    return n + 1 if x - n > Fraction(1, 2) else n
```

`prep/calculator.py` · `type_effectiveness` (6줄)
```python
def type_effectiveness(db, move_type, def_types):
    m = Fraction(1)
    for t in def_types:
        if t:
            m *= Fraction(_one(db, "SELECT mult FROM type_chart WHERE atk_type=? AND def_type=?", (move_type, t))[0])
    return m
```

`prep/calculator.py` · `stage_stat` (3줄)
```python
def stage_stat(stat, stage):
    """랭크 보정: +n은 ×(2+n)/2, −n은 ×2/(2+n), 내림 (Stat modifier 문서)."""
    return stat * (2 + stage) // 2 if stage >= 0 else stat * 2 // (2 - stage)
```

`prep/calculator.py` · `speed` (5줄)
```python
def speed(db, build):
    """스피드 실수치. 구애스카프는 ×1.5 (PokeAPI 'Increases Speed by 50%')."""
    b = _build(build)
    s = actual_stats(db, b["form_key"], b["sp"], b["nature"])["spe"]
    return poke_round(s * Fraction(3, 2)) if b["item"] == "choice-scarf" else s
```

`prep/calculator.py` · `damage_rolls` (62줄)
```python
def damage_rolls(db, attacker, defender, move_key):
    """16개 난수별 데미지(싱글, 급소·날씨·화상 없음). attacker/defender는 {form_key, sp, nature, item, ability}.
    공격 측 atk_stage(공격·특공 랭크, 위협이면 −1), 방어 측 full_hp(멀티스케일용, 기본 True).
    특성은 SUPPORTED_ABILITIES만 계산한다. 반환: {'rolls': [16개], 'hp': 방어 측 최대 HP, 'effectiveness': 상성 배율 문자열}."""
    a, d = _build(attacker), _build(defender)
    mv = _one(db, "SELECT type, category, power, effect_en FROM move WHERE move_key=?", (move_key,))
    if mv is None:
        raise ValueError(f"알 수 없는 기술: {move_key}")
    mtype, category, power, effect = mv
    if category not in ("physical", "special") or not power:
        raise ValueError(f"위력이 있는 공격 기술이 아닙니다: {move_key} ({category}, power={power})")
    if move_key in SPECIAL_FORMULA_MOVES or MULTI_HIT.search(effect or ""):
        raise ValueError(f"일반 데미지 공식으로 계산하지 않는 기술입니다: {move_key}")
    stat, dstat = ("atk", "def") if category == "physical" else ("spa", "spd")
    a_types = _one(db, "SELECT type1, type2 FROM pokemon WHERE form_key=?", (a["form_key"],))
    d_types = _one(db, "SELECT type1, type2 FROM pokemon WHERE form_key=?", (d["form_key"],))
    if a_types is None or d_types is None:
        raise ValueError(f"알 수 없는 폼: {a['form_key'] if a_types is None else d['form_key']}")
    eff = type_effectiveness(db, mtype, d_types)
    d_stats = actual_stats(db, d["form_key"], d["sp"], d["nature"])
    if eff == 0 or (mtype == "ground" and (d["item"] == "air-balloon" or d["ability"] == "levitate")):
        return {"rolls": [0] * len(ROLLS), "hp": d_stats["hp"], "effectiveness": "0"}  # 상성 무효, 풍선·부유+땅 기술

    # 공격 측: 랭크 → 특성·도구 순(Showdown과 같은 순서). 도구 단계는 기존 상수 표로 구분하고 값은 item_multiplier(PokeAPI 문구)를 쓴다
    A, P, other = stage_stat(actual_stats(db, a["form_key"], a["sp"], a["nature"])[stat], a["atk_stage"]), power, Fraction(1)
    if a["ability"] in ATTACK_STAT_ABILITIES and stat == "atk":
        A *= 2
    if a["ability"] == "technician" and power <= 60:
        P = poke_round(P * Fraction(3, 2))  # PokeAPI "60 base power or less to 1.5×"
    if a["ability"] == "iron-fist" and move_key in PUNCH_MOVES:
        P = poke_round(P * Fraction(6, 5))  # PokeAPI "punch-based moves 1.2×" (위력 단계)
    if d["ability"] == "multiscale" and d["full_hp"]:
        other *= Fraction(1, 2)  # PokeAPI "Halves damage taken from full HP"
    stab = (2 if a["ability"] == "adaptability" else STAB) if mtype in a_types else 1  # PokeAPI "1.5× to 2×"
    if a["item"] and item_kind(db, a["item"], "attack") == "affects" and a["item"] != "choice-scarf":
        mult, _ = item_multiplier(db, a["item"], a["form_key"], mtype, category, stat, super_effective=eff > 1)
        if a["item"] in STAT_ITEMS or a["item"] in SPECIES_ITEMS:
            A = poke_round(A * mult)
        elif a["item"] in FINAL_ITEMS:
            other *= mult
        else:  # 힘의머리띠·박식안경·타입 강화 도구: 위력 단계
            P = poke_round(P * mult)
    # 방어 측 도구
    D = d_stats[dstat]
    if d["item"] in DEF_STAT_ITEMS and DEF_STAT_ITEMS[d["item"]][0] == dstat:
        D = poke_round(D * DEF_STAT_ITEMS[d["item"]][1])
    if d["item"] and eff > 1:
        row = _one(db, "SELECT effect_en FROM item WHERE key=?", (d["item"],))
        m = RESIST_BERRY.search((row[0] if row else "") or "")
        if m and m.group(1).lower() == mtype:
            other *= Fraction(1, 2)

    base = 22 * P * A // D // 50 + 2
    rolls = []
    for r in ROLLS:
        x = base * r // 100                      # 난수: 곱한 뒤 내림
        if stab != 1:
            x = poke_round(x * stab)            # 자속(적응력이면 2)
        x = int(x * eff)                         # 상성: 곱한 뒤 내림
        x = poke_round(x * other) if other != 1 else x  # 기타 보정(생명의구슬·달인의띠·반감 열매). 여러 개면 곱을 한 번에 적용(근사)
        rolls.append(max(x, 1))
    return {"rolls": rolls, "hp": d_stats["hp"], "effectiveness": str(eff)}
```

### 요청 처리 흐름

`server/app.py` · `Actual` (3줄)
```python
class Actual(BaseModel):
    kind: Literal["ko", "survived", "outsped", "slower"]
    hp_band: Literal["75+", "50-75", "25-50", "<25"] | None = None
```

`server/app.py` · `Build` (5줄)
```python
class Build(BaseModel):
    sp: dict[str, int] | None = None
    nature: str | None = None
    item: str | None = None
    ability: str | None = None
```

`server/app.py` · `ReviewIn` (12줄)
```python
class ReviewIn(BaseModel):
    session_id: str | None = Field(default=None, max_length=64)
    extraction_id: str | None = Field(default=None, max_length=64)
    my_form_key: str = Field(max_length=64)
    opp_form_key: str = Field(max_length=64)
    actor: Literal["me", "opp"]
    move_key: str = Field(max_length=64)
    actual: Actual
    flags: list[str] = Field(default_factory=list, max_length=10)
    my_build: Build | None = None
    opp_sp: dict[str, int] | None = None
    pre_hit_hp: float | None = Field(default=None, gt=0, le=1)
```

`server/app.py` · `_compute` (4줄)
```python
def _compute(db, req):
    out = rv.review(db, req)
    text, degraded, calls = summary.summarize(db, out, SUMMARY_LLM)
    return out, calls, summary.answer(db, out, req, text, degraded)
```

`server/app.py` · `review_route` (32줄)
```python
@app.post("/api/feature/review")
async def review_route(body: ReviewIn, label: str = Depends(access.require_label)):
    req = body.model_dump(include=set(FIELDS), exclude_none=True)
    if body.my_build:
        req["my_build"] = body.my_build.model_dump(exclude_none=True)
    req["actual"] = body.actual.model_dump(exclude_none=True)
    quota.take(label, "review", llm_calls=1 if config.REVIEW_SUMMARY_LLM else 0)
    saved = extractions.get(body.extraction_id) if body.extraction_id else None
    review_id = uuid.uuid4().hex

    async def stream():
        t0 = time.perf_counter()
        yield _sse("status", {"state": "computing"})
        try:
            async with slots:
                out, calls, answer = await run_in_threadpool(with_db, _compute, req)
        except ValueError as e:  # 알 수 없는 폼·기술, SP 초과 등 입력 오류
            yield _sse("error", {"code": "bad_input", "message": str(e)})
            return
        except Exception:  # 추적 정보는 내보내지 않는다
            yield _sse("error", {"code": "internal", "message": "계산 중 문제가 생겼어요. 잠시 뒤 다시 시도해 주세요"})
            return
        answer["review_id"] = review_id
        yield _sse("answer", answer)
        logs.append({"kind": "review", "label": label, "review_id": review_id, "session_id": body.session_id,
                     "text": saved["text"] if saved else None, "request": req,
                     "corrected": ex.corrected(saved["result"].get("fields", {}), req) if saved else None,
                     "causes": {b: [x["label"] for x in r["causes"]] for b, r in out["bases"].items()},
                     "unsupported": out["unsupported"], "reference_only": out["reference_only"], "differs": out["differs"],
                     "degraded": answer["degraded"], "llm_calls": calls, "latency_ms": round((time.perf_counter() - t0) * 1000)})

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})
```

`prep/review.py` · `review` (51줄)
```python
def review(db, req):
    """[service]. 두 기준(pokedb·Smogon)으로 각각 계산하고 차이를 판정한다. LLM 없이 동작한다."""
    for key in ("my_form_key", "opp_form_key", "actor", "move_key", "actual"):
        if key not in req:
            raise ValueError(f"필수 항목 없음: {key}")
    if req["actor"] not in ("me", "opp") or req["actual"].get("kind") not in ("ko", "survived", "outsped", "slower"):
        raise ValueError("actor는 me/opp, actual.kind는 ko/survived/outsped/slower")
    mv = db.execute("SELECT category, priority FROM move WHERE move_key=?", (req["move_key"],)).fetchone()
    if mv is None:
        raise ValueError(f"알 수 없는 기술: {req['move_key']}")
    category, priority = mv
    unsupported, assumptions = [], []
    flags = [f for f in req.get("flags", []) if f in FLAG_NAMES]
    if flags:
        unsupported.append("계산하지 않은 특수 상황: " + ", ".join(FLAG_NAMES[f] for f in flags if f != "trick_room") +
                           (" (트릭룸은 스피드 비교에 반영)" if "trick_room" in flags else ""))
    if req["actual"]["kind"] in ("outsped", "slower"):
        assumptions.append("상대가 우선도 0 기술을 썼다는 가정(상대 기술 입력은 v1 범위 밖)")
        if priority:
            unsupported.append("입력한 기술의 우선도가 0이 아니라 스피드 비교를 하지 않음")
            return {"bases": {}, "differs": False, "unsupported": unsupported, "assumptions": assumptions, "reference_only": True}
    opp_abilities = set(_form_abilities(db, req["opp_form_key"]))
    skipped = sorted(opp_abilities & UNCOMPUTED_ABILITIES - {"intimidate"})
    if skipped:
        ko = lambda k: (db.execute("SELECT name_ko FROM ability WHERE key=?", (k,)).fetchone() or [k])[0]
        unsupported.append("계산하지 않은 상대 특성: " + ", ".join(ko(k) for k in skipped))
    if req["actor"] == "me" and req["actual"]["kind"] == "survived" and "intimidate" in opp_abilities:
        assumptions.append("이 포켓몬도 위협 특성일 수 있음")
    bases, my_builds = {}, {}
    for basis in ("pokedb", "smogon"):
        me, note = my_default_build(db, basis, req, category)
        my_builds[basis] = me
        try:
            bases[basis] = compute_basis(db, basis, req, category, me)
        except ValueError as e:  # 특수 계산 기술 등: 일반 공식 대상이 아님(, v1 미지원)
            move_ko = _ko_name(db, "move", req["move_key"])
            unsupported.append(f"확인 불가: {str(e).replace(req['move_key'], move_ko)}")  # 기술 키 대신 한글 이름
            return {"bases": {}, "differs": False, "unsupported": unsupported, "assumptions": assumptions, "reference_only": True}
        if note:
            bases[basis]["notes"].append(note)
            if bases[basis]["zero_match"]:
                bases[basis]["notes"].append("이 결과는 위 내 빌드 가정과 맞지 않을 수 있어요. 실제 내 빌드를 넣으면 다시 계산합니다")
    diff, why = differs(bases["pokedb"], bases["smogon"])
    calc = calc_table(db, req, category, my_builds["pokedb"])  # 계산을 먼저 보여 준다. 내 빌드는 입력값, 없으면 pokedb 기준 가정
    fields = ("sp", "nature", "item") if req["actual"]["kind"] in ("outsped", "slower") else ("sp", "nature", "item", "ability")
    if diff and any(my_builds["pokedb"][f] != my_builds["smogon"][f] for f in fields):
        why += " (두 기준의 내 빌드 가정이 달라 생긴 차이일 수 있음)"
    if req.get("pre_hit_hp") is None and req["actual"]["kind"] in ("ko", "survived"):
        assumptions.append("맞기 전 HP는 가득 찬 상태로 가정")
    return {"bases": bases, "calc": calc, "kind": req["actual"]["kind"], "actor": req["actor"], "differs": diff, "diff_reason": why, "unsupported": unsupported, "assumptions": assumptions,
            "reference_only": bool(flags)}
```

### 입력 검증·오류 처리

`server/access.py` · `token_middleware` (14줄)
```python
async def token_middleware(request: Request, call_next):
    t = request.query_params.get("t")
    if t is None:
        resp = await call_next(request)
    elif label_of(t):
        resp = RedirectResponse(str(request.url.remove_query_params("t")), status_code=303)
        resp.set_cookie(COOKIE, t, httponly=True, samesite="strict", secure=request.url.scheme == "https", max_age=30 * 86400)
    elif request.url.path.startswith("/api/"):
        resp = JSONResponse(FORBIDDEN, status_code=403)
    else:  # 틀린 초대 링크로 화면을 열면 JSON 대신 t를 뗀 화면으로 보내고, 화면이 API 403을 받아 초대 안내를 띄운다(디자인 E5)
        resp = RedirectResponse(str(request.url.remove_query_params("t")), status_code=303)
        resp.delete_cookie(COOKIE)
    resp.headers["Referrer-Policy"] = "no-referrer"
    return resp
```

`server/access.py` · `require_label` (6줄)
```python
def require_label(request: Request):
    """API 의존성: 쿠키의 토큰 → 이름표. 없거나 모르는 토큰이면 403."""
    label = label_of(request.cookies.get(COOKIE))
    if not label:
        raise HTTPException(403, FORBIDDEN)
    return label
```

`server/access.py` · `Quota` (40줄)
```python
class Quota:
    def __init__(self):
        self._lock = threading.Lock()
        self.day, self.used, self.llm = None, Counter(), 0

    def _roll(self):
        today = logs.now().date().isoformat()
        if today != self.day:
            self.day, self.used, self.llm = today, Counter(), 0

    def seed(self, records):
        """오늘 기록으로 다시 센다. 기록 줄: kind(extract/review), label, llm_calls."""
        with self._lock:
            self._roll()
            for r in records:
                if str(r.get("ts", ""))[:10] == self.day and r.get("kind") in LIMITS:
                    self.used[r.get("label"), r["kind"]] += 1
                    self.llm += int(r.get("llm_calls", 0))

    def take(self, label, kind, llm_calls=1):
        """한 번 쓴다. 한도를 넘으면 429(쓰지 않음)."""
        with self._lock:
            self._roll()
            if self.used[label, kind] >= LIMITS[kind]():
                raise HTTPException(429, {"code": "token_limit", "message": "오늘 이용 횟수를 다 썼어요. 내일 다시 이용해 주세요"})
            if self.llm + llm_calls > config.DAILY_LLM_CALLS:
                raise HTTPException(429, {"code": "server_limit", "message": "오늘 서버 사용량이 다 찼어요. 내일 다시 이용해 주세요"})
            self.used[label, kind] += 1
            self.llm += llm_calls

    def add_llm(self, n):
        """이미 쓴 호출을 더한다(막지 않음). 다음 take부터 상한에 걸린다."""
        with self._lock:
            self._roll()
            self.llm += max(0, n)

    def remaining(self, label):
        with self._lock:
            self._roll()
            return {k: max(0, f() - self.used[label, k]) for k, f in LIMITS.items()}
```

`server/extract.py` · `_parse` (12줄)
```python
def _parse(raw):
    """LLM 응답 → dict, 실패 이유. 코드블록·앞뒤 말은 걷어 낸다."""
    if not raw or not raw.strip():
        return None, "empty"
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return None, "broken_json" if "{" in raw else "refusal"  # 여는 괄호만 있으면 잘린 JSON, 아예 없으면 거절·잡담
    try:
        out = json.loads(m.group())
    except json.JSONDecodeError:
        return None, "broken_json"
    return (out, None) if isinstance(out, dict) else (None, "broken_json")
```

`server/extract.py` · `resolve` (24줄)
```python
def resolve(db, kind, name):
    """원문 이름 → 키. 별칭 사전(alias)만 쓴다. 띄어쓰기, 앞에 붙은 SP·성격("CS 조심 메한카Z")은 무시하고,
    "메가"·"메" 줄임("메한카Z", "메가 한카")은 그 종의 메가 폼(뒤의 X·Y·Z 포함)으로 찾는다. 못 찾으면 None."""
    if not isinstance(name, str) or not name.strip():
        return None
    tries = [name.strip(), re.sub(r"\s+", "", name)]
    if kind == "pokemon":
        bare = rv.SP_ALIAS.sub("", rv.SP_PAIR.sub("", name.upper()))
        for n in sorted(natures_ko(db), key=len, reverse=True):
            bare = bare.replace(n, "")
        tries.append(re.sub(r"\s+", "", bare))
    for n in tries:
        k = _alias(db, kind, n)
        if k:
            return k
    if kind == "pokemon":
        m = re.fullmatch(r"메가?(.+?)([XYZ])?", tries[-1])
        species_form = m and _alias(db, "pokemon", m.group(1))
        if species_form:
            want = "-mega" + (f"-{m.group(2).lower()}" if m.group(2) else "")
            row = db.execute("SELECT form_key FROM pokemon WHERE is_mega=1 AND in_champions=1 AND form_key LIKE ? AND species=(SELECT species FROM pokemon WHERE form_key=?)",
                             ("%" + want, species_form)).fetchone()
            return row and row[0]
    return None
```


## 객관 지표
스피드·데미지 계산 시험 케이스와 결과. 기대값은 앱과 독립된 계산기(공개 공식) 기준이고, 앱의 계산 함수를 직접 호출해 비교했다. '기능없음'은 해당 계산 기능이 없어 비교하지 않은 경우다(점수 계산에서 제외).

| 케이스 | 내용 | 기대값 | 결과 | 판정 | 비고 |
|---|---|---|---|---|---|
| #S01 | 스피드 실수치: Sneasler(Jolly, SP SPE32) | 189 | 189 | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #S02 | 스피드 실수치: Gengar(Timid, SP SPE32) | 178 | 178 | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #S03 | 스피드 실수치: Garchomp(Jolly, SP SPE32) | 169 | 169 | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #S04 | 스피드 실수치: Garchomp(Hardy) | 122 | 122 | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #S05 | 스피드 실수치: Garchomp(Brave, SP SPE1) | 110 | 110 | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #S06 | 스피드 실수치: Garchomp(Jolly, SP SPE32, 도구 Choice Scarf) | 253 | 253 | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #S07 | 스피드 실수치: Garchomp(Jolly, SP SPE32, 랭크 +1) | 253 | null | 기능없음 | 스피드 랭크 보정 함수 없음 |
| #S08 | 스피드 실수치: Garchomp(Jolly, SP SPE32, 랭크 -1) | 112 | null | 기능없음 | 스피드 랭크 보정 함수 없음 |
| #D01 | 데미지 16난수: Sneasler(Jolly, SP ATK32 SPE32) → Close Combat(Fighting·120) → Garchomp(Jolly, SP ATK32 SPE32) | [108, 109, 109, 111, 112, 114, 115, 117, 118, 118, 120, 121, 123, 124, 126, 127] | [108, 109, 109, 111, 112, 114, 115, 117, 118, 118, 120, 121, 123, 124, 126, 127] | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #D02 | 데미지 16난수: Sneasler(Jolly, SP ATK32 SPE32) → Throat Chop(Dark·80) → Gengar(Hardy) | [138, 140, 142, 144, 144, 146, 148, 150, 152, 154, 154, 156, 158, 160, 162, 164] | [138, 140, 142, 144, 144, 146, 148, 150, 152, 154, 154, 156, 158, 160, 162, 164] | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #D03 | 데미지 16난수: Garchomp(Jolly, SP ATK32 SPE32) → Ice Fang(Ice·65) → Dragonite(Hardy) | [156, 160, 160, 164, 164, 168, 168, 172, 172, 176, 176, 180, 180, 184, 184, 188] | [156, 160, 160, 164, 164, 168, 168, 172, 172, 176, 176, 180, 180, 184, 184, 188] | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #D04 | 데미지 16난수: Gengar(Timid, SP SPA32) → Shadow Ball(Ghost·80) → Garchomp(Hardy) | [79, 81, 81, 82, 84, 84, 85, 85, 87, 88, 88, 90, 91, 91, 93, 94] | [79, 81, 81, 82, 84, 84, 85, 85, 87, 88, 88, 90, 91, 91, 93, 94] | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #D05 | 데미지 16난수: Gengar(Timid, SP SPA32) → Shadow Ball(Ghost·80) → Snorlax(Hardy) | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0] | [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0] | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #D06 | 데미지 16난수: Charizard(Modest, SP SPA32) → Flamethrower(Fire·90) → Blastoise(Hardy) | [36, 36, 37, 38, 38, 39, 39, 39, 39, 40, 41, 41, 42, 42, 42, 43] | [36, 36, 37, 38, 38, 39, 39, 39, 39, 40, 41, 41, 42, 42, 42, 43] | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #D07 | 데미지 16난수: Charizard(Modest, SP SPA32) → Flamethrower(Fire·90) → Scizor(Hardy) | [364, 364, 372, 376, 384, 384, 388, 396, 396, 400, 408, 412, 412, 420, 424, 432] | [364, 364, 372, 376, 384, 384, 388, 396, 396, 400, 408, 412, 412, 420, 424, 432] | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #D08 | 데미지 16난수: Garchomp(Jolly, SP ATK32, 도구 Choice Band) → Earthquake(Ground·100) → Snorlax(Hardy) | [181, 183, 186, 187, 190, 192, 195, 196, 198, 201, 202, 205, 207, 210, 211, 214] | [181, 183, 186, 187, 190, 192, 195, 196, 198, 201, 202, 205, 207, 210, 211, 214] | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #D09 | 데미지 16난수: Gengar(Timid, SP SPA32, 도구 Life Orb) → Shadow Ball(Ghost·80) → Garchomp(Hardy) | [103, 105, 105, 107, 109, 109, 110, 110, 113, 114, 114, 117, 118, 118, 121, 122] | [103, 105, 105, 107, 109, 109, 110, 110, 113, 114, 114, 117, 118, 118, 121, 122] | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |
| #D10 | 데미지 16난수: Garchomp(Jolly, SP ATK32 SPE32) → Earthquake(Ground·100) → Gengar(Hardy) | [258, 260, 264, 266, 270, 272, 276, 278, 282, 284, 288, 290, 294, 296, 300, 306] | [258, 260, 264, 266, 270, 272, 276, 278, 282, 284, 288, 290, 294, 296, 300, 306] | 정확 | 순수 계산 함수 직접 호출; LLM 0회 |


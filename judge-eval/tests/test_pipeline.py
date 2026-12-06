"""판정·집계 파이프라인 시험(LLM·키 불필요). 결과는 임시 폴더에만 쓴다(analysis/에 섞이지 않게).

  python -m unittest discover -s tests -t .      (judge-eval/에서)
"""
import csv
import json
import random
import re
import sys
import tempfile
import unittest
from pathlib import Path

EVAL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EVAL / "scripts"))
sys.path.insert(0, str(EVAL / "judges"))
import aggregate as ag  # noqa: E402
import judge as jg  # noqa: E402
from anonymize import redact  # noqa: E402
from schema import validate  # noqa: E402


def abs_rec(judge, label, run, s, model=None):
    return {"judge": judge, "judge_model": model, "run_id": f"abs_{label}_r{run}", "status": "ok", "retries": 0,
            "parsed": {"mode": "absolute", "scores": dict(zip(ag.ITEMS, s)), "rationale": ["a", "b", "c"]}}


def pw_rec(judge, order, run, pick):
    return {"judge": judge, "run_id": f"pw_{order}_r{run}", "status": "ok", "retries": 0,
            "parsed": {"mode": "pairwise", "order": order, "pairwise": {k: pick for k in ag.PAIR_ITEMS},
                       "rationale": ["a", "b", "c"]}}


class Alpha(unittest.TestCase):
    def test_hand_computed_interval(self):
        # u1=[1,2], u2=[3,3]: Do=0.5, De=22/12 → 1-0.5/(22/12)=0.72727
        a, n = ag.krippendorff_alpha({"u1": [1, 2], "u2": [3, 3]}, "interval")
        self.assertAlmostEqual(a, 1 - 0.5 / (22 / 12), places=6)
        self.assertEqual(n, 2)

    def test_perfect_agreement(self):
        self.assertEqual(ag.krippendorff_alpha({"u1": [2, 2], "u2": [5, 5]}, "interval")[0], 1.0)
        self.assertEqual(ag.krippendorff_alpha({"u1": [0, 0, 0], "u2": [1, 1]}, "nominal")[0], 1.0)

    def test_against_reference_package(self):
        try:
            import krippendorff  # pip install krippendorff (선택)
            import numpy as np
        except ImportError:
            self.skipTest("krippendorff 패키지 없음")
        rng = random.Random(7)
        for metric in ("interval", "nominal"):
            coders = [[rng.randint(1, 5) for _ in range(12)] for _ in range(3)]
            units = {i: [c[i] for c in coders] for i in range(12)}
            ours, _ = ag.krippendorff_alpha(units, metric)
            ref = krippendorff.alpha(reliability_data=np.array(coders, dtype=float), level_of_measurement=metric)
            self.assertAlmostEqual(ours, ref, places=6, msg=metric)


class Aggregate(unittest.TestCase):
    def run_pipeline(self, records, mapping):
        tmp = Path(tempfile.mkdtemp())
        raw = tmp / "raw"
        raw.mkdir()
        by = {}
        for r in records:
            by.setdefault(r["judge"], []).append(r)
        for j, rs in by.items():
            (raw / f"{j}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs), encoding="utf-8")
        rows = ag.compute(ag.load(raw), mapping)
        ag.write_csv(rows, tmp / "summary.csv")
        ag.report(tmp / "summary.csv", tmp / "report.md")
        with open(tmp / "summary.csv", encoding="utf-8") as f:
            return {(r["metric"], r["judge"], r["app"], r["item"]): r for r in csv.DictReader(f)}, (tmp / "report.md").read_text(encoding="utf-8")

    def test_mapping_and_position_bias(self):
        # X=B, Y=A로 배정. 판정 모델 g는 늘 먼저 보인 쪽을 고른다 → 순서 교체 시 100% 뒤집힘
        recs = [pw_rec("g", "XY", r, "X") for r in (1, 2, 3)] + [pw_rec("g", "YX", r, "Y") for r in (1, 2, 3)]
        s, rep = self.run_pipeline(recs, {"X": "B", "Y": "A"})
        self.assertEqual(float(s[("position_flip_rate", "ALL", "", "overall")]["value"]), 1.0)
        self.assertEqual(float(s[("first_position_pick_rate", "ALL", "", "overall")]["value"]), 1.0)
        self.assertEqual(float(s[("pw_rate", "ALL", "A", "overall")]["value"]), 0.5)

    def test_absolute_means_follow_mapping(self):
        recs = [abs_rec("g", "X", r, [5, 5, 5, 5, 5]) for r in (1, 2, 3)] + [abs_rec("g", "Y", r, [1, 2, 3, 4, 5]) for r in (1, 2, 3)]
        s, _ = self.run_pipeline(recs, {"X": "B", "Y": "A"})
        self.assertEqual(float(s[("abs_mean", "ALL", "B", "total")]["value"]), 25)
        self.assertEqual(float(s[("abs_mean", "ALL", "A", "total")]["value"]), 15)
        self.assertEqual(float(s[("abs_sd", "g", "A", "accuracy")]["value"]), 0)  # 회차 간 표준편차
        self.assertEqual(s[("abs_sd", "ALL", "A", "accuracy")]["value"], "")  # 판정 모델 1개면 판정 모델 간 편차 없음

    def test_self_preference_and_failures(self):
        recs = [abs_rec("claude", "X", 1, [5] * 5), abs_rec("gemini", "X", 1, [3] * 5),
                {"judge": "gemini", "run_id": "abs_Y_r1", "status": "schema_fail", "retries": 2, "parsed": None}]
        s, _ = self.run_pipeline(recs, {"X": "A", "Y": "B"})
        self.assertEqual(float(s[("self_pref_abs_diff", "claude", "A", "accuracy")]["value"]), 2)
        self.assertAlmostEqual(float(s[("fail_rate", "ALL", "", "")]["value"]), 1 / 3, places=3)

    def test_report_numbers_come_from_csv(self):
        recs = [abs_rec("g", "X", r, [4, 4, 4, 4, 4]) for r in (1, 2, 3)] + [abs_rec("g", "Y", r, [2] * 5) for r in (1, 2, 3)]
        s, rep = self.run_pipeline(recs, {"X": "A", "Y": "B"})
        summary = rep.split("## 요약 (5줄)")[1].split("## 1.")[0]
        self.assertEqual(sum(1 for line in summary.splitlines() if line[:2] in ("1.", "2.", "3.", "4.", "5.")), 5)
        self.assertIn("A 20.00, B 10.00", summary)

    def test_human_check_label_assignment(self):
        # order는 라벨 배정: XY → X=B·Y=A, YX → X=A·Y=B. 판정 모델 배정표에 의존하지 않는다.
        tmp = Path(tempfile.mkdtemp())
        f = tmp / "human_check.csv"
        f.write_text("name,order,p0,p1,p2,p3,p4,p5,p6\n"
                     "h1,XY,1,1,1,1,1,1,null\n"
                     " h2 , YX ,3,2,1,2,2,2,좋아서\n"
                     "h3,XY,2,3,2,2,2,2,\n", encoding="utf-8")
        rows = ag.human_rows(f)
        s = {(r["metric"], r["item"], r["app"]): r for r in rows}
        pc = lambda item: tuple(s[("human_pick_count", item, a)]["value"] for a in ("A", "B", "tie"))
        self.assertEqual(pc("q1_overall"), (0, 2, 1))   # h1 X(XY)=B, h2 Y(YX)=B, h3 비슷함
        self.assertEqual(pc("q2_usability"), (2, 1, 0))  # h1 B, h2 X(YX)=A, h3 Y(XY)=A
        self.assertEqual(s[("human_label_x_pick_rate", "q2_usability", "")]["value"], round(2 / 3, 4))
        self.assertEqual(s[("human_label_x_pick_rate", "q1_overall", "")]["n"], 2)
        self.assertEqual([s[("human_label_assignment_count", o, "")]["value"] for o in ("XY", "YX")], [2, 1])
        self.assertFalse(any(r["metric"] == "human_first_pick_rate" for r in rows))
        self.assertEqual([s[("human_experience", k, "")]["value"] for k in ("1_거의없음", "2_가끔", "3_자주")], [1, 1, 1])
        self.assertEqual(s[("human_reason_given", "q6_reason", "")]["value"], 1)
        self.assertEqual(ag.human_rows(tmp / "none.csv"), [])
        f.write_text("name,order,p0,p1,p2,p3,p4,p5,p6\nh1,X,1,1,1,1,1,1,null\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            ag.human_rows(f)

    def test_human_check_real_responses(self):
        # 실제 응답(analysis/human_check.csv) 검산표: 문항별 (B, A, 비슷함), 경험.
        rows = ag.human_rows(ag.EVAL / "analysis" / "human_check.csv")
        s = {(r["metric"], r["item"], r["app"]): r["value"] for r in rows}
        want = {"q1_overall": (5, 0, 0), "q2_usability": (3, 1, 1), "q3_accuracy": (0, 4, 1),
                "q4_usability": (5, 0, 0), "q5_ui": (5, 0, 0)}
        for item, w in want.items():
            self.assertEqual(tuple(s[("human_pick_count", item, a)] for a in ("B", "A", "tie")), w, item)
        self.assertEqual([s[("human_experience", k, "")] for k in ("1_거의없음", "2_가끔", "3_자주")], [0, 4, 1])

    def test_human_section_in_report_comes_from_csv(self):
        tmp = Path(tempfile.mkdtemp())
        f = tmp / "human_check.csv"
        # h1(XY) X=B, h2(YX) Y=B → 두 사람 모두 B
        f.write_text("name,order,p0,p1,p2,p3,p4,p5,p6\nh1,XY,2,1,1,1,1,1,null\nh2,YX,2,2,2,2,2,2,null\n", encoding="utf-8")
        recs = [pw_rec("g", "XY", 1, "X"), pw_rec("g", "YX", 1, "X")]
        tmp2 = Path(tempfile.mkdtemp())
        (tmp2 / "g.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
        rows = ag.compute(ag.load(tmp2), {"X": "B", "Y": "A"}) + ag.human_rows(f)
        ag.write_csv(rows, tmp / "summary.csv")
        ag.report(tmp / "summary.csv", tmp / "report.md")
        rep = (tmp / "report.md").read_text(encoding="utf-8")
        sec = rep.split("## 9. 사람 검증")[1]
        self.assertIn("| q1_overall | overall | 0 / 2 / 0 | 0% / 100% / 0% | 50% (2명) |", sec)
        self.assertIn("가끔 2명", sec)
        self.assertIn("응답자 2명 모두 B", sec)
        self.assertNotIn("먼저 본 쪽", sec.split("### 사실")[1])
        # 판정 모델 표(1절)에 human이 판정 모델로 끼지 않는다
        self.assertNotIn("| human |", rep.split("## 2.")[0])
        # 5줄 요약은 그대로 5줄, 사람 값은 요약에 없다
        summary = rep.split("## 요약 (5줄)")[1].split("## 1.")[0]
        self.assertEqual(sum(1 for line in summary.splitlines() if line[:2] in ("1.", "2.", "3.", "4.", "5.")), 5)

    def test_import_manual_format(self):
        # import_manual.py가 만드는 형식(judge 키 없음, 파일 이름이 판정 모델)
        rec = {"source": "chatgpt_app", "run_id": "abs_X_r2", "mode": "absolute", "status": "ok",
               "parsed": {"mode": "absolute", "scores": dict(zip(ag.ITEMS, [3] * 5)), "rationale": ["a", "b", "c"]}}
        tmp = Path(tempfile.mkdtemp())
        (tmp / "chatgpt.jsonl").write_text(json.dumps(rec) + "\n", encoding="utf-8")
        r = ag.load(tmp)[0]
        self.assertEqual((r["judge"], r["label"], r["run"]), ("chatgpt", "X", 2))


class Mixing(unittest.TestCase):
    """Gemini 판정: 12건 = flash-lite 6 + flash 6 (사용자 결정 2026-11-27 개정)."""

    def test_default_plan_is_6_and_6_covering_all_12_once(self):
        plan = {m: jg.plan(units) for m, units, _ in jg.gemini_plan(jg.GEMINI_PLAN_DEFAULT)}
        self.assertEqual(len(plan["gemini-3.5-flash-lite"]), 6)
        self.assertEqual(len(plan["gemini-3.5-flash"]), 6)
        ids = sorted(j["run_id"] for jobs in plan.values() for j in jobs)
        self.assertEqual(ids, sorted(j["run_id"] for j in jg.plan()))   # 3회차 12건을 한 번씩

    def test_each_model_gets_balanced_apps_and_orders(self):
        for model, units, _ in jg.gemini_plan(jg.GEMINI_PLAN_DEFAULT):
            jobs = jg.plan(units)
            self.assertEqual(sum(j["app"] == "X" for j in jobs), sum(j["app"] == "Y" for j in jobs), model)
            self.assertEqual(sum(j["order"] == "XY" for j in jobs), sum(j["order"] == "YX" for j in jobs), model)

    def test_double_assignment_is_rejected(self):
        with self.assertRaises(SystemExit):
            jg.gemini_plan("a:1+3abs:6,b:3:20")

    def test_judges_are_equally_weighted_and_submodels_reported(self):
        # gemini 10회차 전부 5점, claude 3회차 전부 1점 → 단순 합산이면 약 4.08, 동일 가중이면 3.0
        recs = [abs_rec("gemini", "X", r, [5] * 5, "lite" if r % 3 else "flash") for r in range(1, 11)]
        recs += [abs_rec("claude", "X", r, [1] * 5) for r in (1, 2, 3)]
        s, rep = Aggregate().run_pipeline(recs, {"X": "A", "Y": "B"})
        self.assertEqual(float(s[("abs_mean", "ALL", "A", "accuracy")]["value"]), 3.0)
        self.assertEqual(s[("abs_mean", "gemini:flash", "A", "accuracy")]["n"], "3")
        self.assertIn("gemini:lite", rep)


class Schema(unittest.TestCase):
    def test_rejects_bad_scores(self):
        self.assertTrue(validate({"mode": "absolute", "scores": {k: 6 for k in ag.ITEMS}, "rationale": ["a", "b", "c"]}, "absolute"))
        self.assertFalse(validate({"mode": "absolute", "scores": {k: 3 for k in ag.ITEMS}, "rationale": ["a", "b", "c"]}, "absolute"))


class Anonymize(unittest.TestCase):
    def test_removes_traces_without_markers(self):
        text, hits = redact("계산(eng #3 R4, D25)은 한 턴 복기 코치가 GMS로 한다 # noqa: F401")
        self.assertNotIn("[ref]", text)
        self.assertNotIn("eng", text)
        self.assertIn("noqa: F401", text)
        self.assertIn("[service]", text)
        self.assertTrue(hits)


# ---------------------------------------------------------------- Phase 2·4: 캡처 단위, 패킷 (키·브라우저 불필요)
import os  # noqa: E402
import shutil  # noqa: E402
import struct  # noqa: E402
import subprocess  # noqa: E402
import zlib  # noqa: E402

import build_packets as bp  # noqa: E402
import capture as cap  # noqa: E402


def fake_png(path, w=8, h=8):
    """Pillow 없이 만드는 작은 PNG(가짜 캡처)."""
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    raw = b"".join(b"\x00" + b"\x80\x80\x80" * w for _ in range(h))
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def fake_captures(root, drop=()):
    """두 앱의 모든 단위에 데스크톱·모바일 캡처 1장씩 + manifest."""
    files, results = {}, []
    for app in ("A", "B"):
        (root / app).mkdir(parents=True)
        for unit in cap.UNITS:
            if (app, unit) in drop:
                continue
            for vp in ("desktop", "mobile"):
                rel = f"{app}/{cap.file_stem(unit)}_{vp}.png"
                fake_png(root / rel)
                files[rel] = {"file": rel, "app": app, "unit": unit, "shot": "", "page": 1, "shot_index": 1, "viewport": vp,
                              "run_id": "t", "sha256": cap.sha256(root / rel), "masked_texts": 1}
            results.append({"app": app, "unit": unit, "status": "ok"})
    (root / "manifest.json").write_text(json.dumps({"schema": 1, "runs": [{"run_id": "t", "results": results}], "files": files},
                                                   ensure_ascii=False), encoding="utf-8")


class CaptureUnits(unittest.TestCase):
    def test_no_llm_mode_keeps_only_screens_without_app_llm(self):
        self.assertEqual(cap.expand(None, "A", True), ["S1", "S4.empty"])
        self.assertEqual(cap.expand(None, "B", True), ["S1", "S4.empty"])
        for app in ("A", "B"):
            self.assertEqual(sum(cap.EXPECTED_REQ[app][u] for u in cap.expand(None, app, True)), 0)

    def test_scenario_selection_and_dependencies(self):
        self.assertEqual(cap.expand("S4", "B", False), ["S4.unknown_name", "S4.empty", "S4.rule_mismatch"])
        self.assertEqual(cap.expand("S4_bad_input", "A", False), cap.expand("S4", "A", False))
        self.assertEqual(cap.expand("S2,S5", "A", False), ["S2", "S5"])
        with self.assertRaises(SystemExit):
            cap.expand("S3", "B", False)      # B S3는 S2 대화에 이어서만
        with self.assertRaises(SystemExit):
            cap.expand("S9", "A", False)
        self.assertEqual(cap.expand("S3", "A", False), ["S3"])   # A S3는 혼자 가능

    def test_expected_requests_match_status_plan(self):
        # STATUS 2절: A 문장 읽기 4회. B 1일차(S2·S3·S5) 요청 4건, 2일차(S4) 3건
        self.assertEqual(sum(cap.EXPECTED_REQ["A"].values()), 4)
        self.assertEqual(sum(cap.EXPECTED_REQ["B"][u] for u in ("S2", "S3", "S5")), 4)
        self.assertEqual(sum(cap.EXPECTED_REQ["B"][u] for u in cap.expand("S4", "B", False)), 3)

    def test_file_names_have_no_app_name(self):
        for unit in cap.UNITS:
            self.assertNotRegex(cap.file_stem(unit, "result", 1), r"[AB]_|Poke|복기")
        self.assertEqual(cap.file_stem("S4.empty"), "S4-empty")
        self.assertEqual(cap.file_stem("S2", "result", 1), "S2-result-p2")


class Packets(unittest.TestCase):
    def build(self, drop=(), allow_missing=False, seed=11):
        tmp = Path(tempfile.mkdtemp())
        fake_captures(tmp / "captures", drop)
        out = tmp / "packets"
        rep = bp.main(["--captures", str(tmp / "captures"), "--out", str(out), "--objective", str(tmp / "none.csv"),
                       "--seed", str(seed), *(["--allow-missing"] if allow_missing else [])])
        return tmp, out, rep

    def test_contract_layout_and_mapping(self):
        tmp, out, rep = self.build()
        m = json.loads((out / "mapping.secret.json").read_text(encoding="utf-8"))
        self.assertEqual({m["X"], m["Y"]}, {"A", "B"})
        self.assertIsInstance(m["seed"], int)
        for label in ("X", "Y"):
            text = (out / label / "packet.md").read_text(encoding="utf-8")
            order = [text.index(h) for h in ("## 서비스 목적", "## 기능 목록", "## 시나리오별 화면", "## 코드 발췌", "## 객관 지표")]
            self.assertEqual(order, sorted(order))
            refs = jg.IMG_RX.findall(text)
            self.assertEqual(len(refs), len(cap.UNITS) * 2)
            for ref in refs:
                self.assertTrue((out / label / "images" / ref).exists(), ref)
                self.assertNotRegex(ref, r"(^|_)[AB](_|\.)|Poke|복기")
        self.assertEqual(rep["leaks"], [])
        # 같은 시드 → 같은 배정
        _, out2, _ = self.build(seed=11)
        self.assertEqual(json.loads((out2 / "mapping.secret.json").read_text(encoding="utf-8")), m)

    def test_codex_bundle_has_12_prompts_with_images(self):
        _, out, _ = self.build()
        with open(out / "codex" / "runs.csv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(sorted(r["run_id"] for r in rows), sorted(j["run_id"] for j in jg.plan()))
        pw = next(r for r in rows if r["run_id"] == "pw_XY_r1")
        body = (out / "codex" / pw["prompt_file"]).read_text(encoding="utf-8")
        self.assertIn("[이미지: images/X/", body)
        self.assertIn("[이미지: images/Y/", body)
        self.assertEqual(int(pw["image_count"]), len(cap.UNITS) * 2 * 2)
        for r in rows:
            for rel in re.findall(r"\[이미지: (\S+) ", (out / "codex" / r["prompt_file"]).read_text(encoding="utf-8")):
                self.assertTrue((out / "codex" / rel).exists(), rel)

    def test_missing_captures_stop_unless_allowed(self):
        tmp = Path(tempfile.mkdtemp())
        fake_captures(tmp / "captures", {("B", "S4.empty")})
        with self.assertRaises(SystemExit):
            bp.main(["--captures", str(tmp / "captures"), "--out", str(tmp / "packets"), "--objective", str(tmp / "x.csv")])
        self.assertFalse((tmp / "packets").exists())   # 멈출 때 배정표·패킷 일부를 남기지 않는다
        _, out, rep = self.build(drop={("B", "S4.empty")}, allow_missing=True)
        miss = [v["missing_units"] for v in rep["packets"].values()]
        self.assertIn(["S4.empty"], miss)

    def test_leak_scan_catches_skill_files_and_names(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "p.md").write_text("설정은 .agents/skills/x 와 skills-lock.json 참고. Poke-Agent 화면", encoding="utf-8")
        (tmp / ".claude").mkdir()
        (tmp / ".claude" / "a.png").write_bytes(b"x")
        found = bp.leak_scan([tmp / "p.md", tmp / ".claude" / "a.png"])
        texts = " ".join(t for _, t in found)
        for needle in (".agents/", "skills-lock", "Poke-Agent", "a.png"):
            self.assertIn(needle, texts)

    def test_judge_mock_reads_built_packets(self):
        tmp, out, _ = self.build()
        raw = tmp / "raw"
        env = {**os.environ, "JUDGE_PACKETS_DIR": str(out), "JUDGE_RAW_DIR": str(raw), "PYTHONIOENCODING": "utf-8",
               "JUDGE_EVAL_ENV": str(tmp / "no.env")}
        r = subprocess.run([sys.executable, str(EVAL / "judges" / "judge.py"), "--mock"], env=env, capture_output=True,
                           text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        recs = [json.loads(line) for f in raw.glob("*.jsonl") for line in f.read_text(encoding="utf-8").splitlines() if line]
        self.assertEqual(len(recs), 12)
        self.assertTrue(all(x["status"] == "ok" for x in recs))
        shutil.rmtree(tmp, ignore_errors=True)


class LLMFailureDetect(unittest.TestCase):
    """앱 LLM 실패(무료 한도 429 포함)를 응답에서 찾아 캡처를 멈추는 신호."""

    def test_a_and_b_failure_signals(self):
        self.assertTrue(cap.llm_failure("A", "/api/feature/review/extract", 200,
                                        json.dumps({"type": "fail", "reason": "llm_unavailable"})))
        self.assertIsNone(cap.llm_failure("A", "/api/feature/review/extract", 200,
                                          json.dumps({"type": "fail", "reason": "not_understood"})))
        self.assertTrue(cap.llm_failure("B", "/api/chat", 200, json.dumps({"status": "error", "error": {"code": "UPSTREAM_ERROR"}})))
        # 응답 단계 실패는 템플릿으로 대체되고 error가 비어 있다 → 이벤트로 찾는다
        fb = {"status": "ok", "error": None, "events": [{"type": "error", "step": "respond",
                                                        "payload": {"code": "UPSTREAM_ERROR", "fallback": "template"}}]}
        self.assertIn("템플릿", cap.llm_failure("B", "/api/chat", 200, json.dumps(fb)))
        self.assertTrue(cap.llm_failure("B", "/api/chat", 429, ""))
        self.assertIsNone(cap.llm_failure("B", "/api/chat", 200, json.dumps({"status": "ask", "events": []})))

    def test_b_llm_call_count(self):
        ev = lambda *steps: [{"type": "step_end", "step": s} for s in steps]  # noqa: E731
        self.assertEqual(cap.b_llm_calls(json.dumps({"status": "ok", "intent": "plan_selection",
                                                     "events": ev("analyze", "plan", "execute", "respond")})), 2)
        self.assertEqual(cap.b_llm_calls(json.dumps({"status": "ask", "intent": "plan_selection",
                                                     "events": ev("analyze", "respond")})), 1)
        self.assertEqual(cap.b_llm_calls("not json"), 0)


class ObjectiveInPacket(unittest.TestCase):
    def test_case_ids_survive_and_app_letters_removed(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "results.csv").write_text("case_id,app,expected,actual,verdict,note\n"
                                         "S01,A,189,189,정확,LLM 0회\nD08,A,[1],null,기능없음,A 데미지 모듈 문서에 도구 미지원\n",
                                         encoding="utf-8")
        (tmp / "cases.yaml").write_text(json.dumps({"cases": [
            {"id": "S01", "kind": "speed", "attacker": {"name": "Sneasler", "nature": "Jolly", "sp": {"spe": 32}}},
            {"id": "D08", "kind": "damage", "attacker": {"name": "Garchomp", "item": "Choice Band"},
             "defender": {"name": "Snorlax"}, "move": {"name": "Earthquake", "type": "Ground", "power": 100}}]}),
            encoding="utf-8")
        text = bp.objective_section("A", tmp / "results.csv", bp.Redactor())
        self.assertIn("#S01", text)
        self.assertIn("#D08", text)
        self.assertIn("Earthquake", text)
        self.assertIn("| 데미지 모듈 문서에 도구 미지원 |", text)
        p = tmp / "p.md"
        p.write_text(text + "\n\n```python\nA = 1\n```\n문장 속 (```) 표시\n", encoding="utf-8")
        self.assertEqual(bp.leak_scan([p]), [])
        p.write_text("비고: B 모듈 문서\n", encoding="utf-8")
        self.assertTrue(bp.leak_scan([p]))


if __name__ == "__main__":
    unittest.main()

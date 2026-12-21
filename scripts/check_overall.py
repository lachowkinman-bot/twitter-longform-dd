#!/usr/bin/env python3
"""全盘复盘（overall review）确定性校验器（overall-v1）。

校验五件固定产物的结构不变量，不依赖具体语料规模（不硬编码报告数）：

  manifest.json       冻结语料清单（可见报告 / 去重组 / T1–T4 分层 / 重复对 / 例外）
  scorecards.json     每份报告一行 scorecard（真值画像 / 营销 / 可落地 / 成果三方交叉 / 证据引用）
  calibration-log.json 两位独立盲评的校准记录（可复算 exact/adjacent/severe/加权 Kappa）
  overall-evals.json  自动验收结果（H1–H10 / rubric / 负样本注入 / 30 条溯源抽检）
  全盘尽调复盘总结报告.md  主报告（12 章 + 附录 A/B/C + 口径与局限披露）

可选：report-meta.json（跨报告主题：>=5 个，每个 >=3 支持 + 反例 + 置信度）。

用法：
  python scripts/check_overall.py --dir <全盘复盘目录> [--json]
  python scripts/check_overall.py --bundle evals/cases-overall-golden.json
  python scripts/check_overall.py --bundle evals/cases-overall-fail.json

目录模式退出码：0 = 全部通过，1 = 有失败项。bundle 模式退出码：0 = 每个用例都达到其 expect，1 = 有偏差。
仅标准库、只读。
"""
import argparse
import json
import math
import os
import sys

GRADES = ["完美", "夯实", "中规中矩", "NPC", "拉完了"]
H_IDS = ["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8", "H9", "H10"]
TIER_KEYS = {"T1_v1_full": "t1", "T2_early_no_v1_ledger": "t2", "T3_legacy": "t3", "T4_anomaly": "t4"}
ROW_REQUIRED = ["report_id", "title", "report_path", "evidence_layer", "confidence", "assessor_notes",
                "claimed_result", "process_inference", "marketing_quality_grade",
                "marketing_persuasion_grade", "practicality_grade"]
REPORT_MARKERS = [
    "冻结日期", "T3 legacy", "T4", "legacy", "NOT_ASSESSABLE", "证据不足", "article_verdict",
    "营销可信度", "营销说服力", "marketing_share_pct", "分母", "idx17", "idx31", "idx2", "idx644",
    "非 clippings", "局限", "待补证", "溯源评估", "定期复盘", "技能同步", "自动化",
    "v1.2 接口", "review-revision", "evidence_refs",
]


def pct(n, d):
    return round(n * 1000.0 / d) / 10.0 if d else 0.0


def as_int(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def check(files):
    """files: dict with parsed manifest/scorecards/calibration/overall_evals/meta (dicts) and report (str)."""
    failures = []

    def fail(code, msg):
        failures.append({"code": code, "msg": str(msg)[:400]})

    man = files.get("manifest") or {}
    sc = files.get("scorecards") or {}
    cal = files.get("calibration") or {}
    ov = files.get("overall_evals") or {}
    rep = files.get("report") or ""
    meta = files.get("meta")

    # ---------------- manifest ----------------
    reports = man.get("reports") or []
    tot = man.get("totals") or {}
    man_ids = [r.get("report_id") for r in reports]
    if not reports:
        fail("MAN-01", "manifest.reports empty")
    if tot.get("visible_reports") != len(reports):
        fail("MAN-01", "totals.visible_reports %r != reports %d" % (tot.get("visible_reports"), len(reports)))
    if as_int(tot.get("sub")) + as_int(tot.get("root")) != as_int(tot.get("visible_reports")):
        fail("MAN-02", "sub+root != visible_reports")
    if as_int(tot.get("unique_report_groups")) + as_int(tot.get("duplicate_report_members")) != as_int(tot.get("visible_reports")):
        fail("MAN-03", "unique_report_groups + duplicate_report_members != visible_reports")
    layer_sum = sum(as_int(tot.get(k)) for k in TIER_KEYS.values())
    if layer_sum != as_int(tot.get("visible_reports")):
        fail("MAN-04", "T1+T2+T3+T4 (%d) != visible_reports" % layer_sum)
    by_layer = {}
    for r in reports:
        by_layer[r.get("layer")] = by_layer.get(r.get("layer"), 0) + 1
    for layer, tk in TIER_KEYS.items():
        if as_int(tot.get(tk)) != by_layer.get(layer, 0):
            fail("MAN-05", "totals.%s %r != reports with layer %s (%d)" % (tk, tot.get(tk), layer, by_layer.get(layer, 0)))
    dup_pairs = man.get("duplicate_report_pairs") or []
    if len(dup_pairs) != as_int(tot.get("duplicate_report_members")):
        fail("MAN-06", "duplicate_report_pairs %d != duplicate_report_members %r" % (len(dup_pairs), tot.get("duplicate_report_members")))
    idset = set(man_ids)
    if len(idset) != len(man_ids):
        fail("MAN-07", "duplicate report_id in manifest")
    for p in dup_pairs:
        if p.get("duplicate_of_report_id") not in idset:
            fail("MAN-08", "duplicate pair %r primary %r not in manifest reports" % (p.get("report_id"), p.get("duplicate_of_report_id")))
    for r in reports:
        if r.get("duplicate_of_report_id") and r.get("duplicate_of_report_id") not in idset:
            fail("MAN-09", "report %r duplicate_of %r not found" % (r.get("report_id"), r.get("duplicate_of_report_id")))
        if r.get("layer") not in TIER_KEYS:
            fail("MAN-10", "report %r unknown layer %r" % (r.get("report_id"), r.get("layer")))
    exc = (tot.get("exclusions") or {})
    for k in ("idx2_deferred_no_report", "idx644_known_missing", "non_clippings_idx433_438"):
        if k not in exc:
            fail("MAN-11", "exclusions missing disclosure %s" % k)

    # ---------------- scorecards ----------------
    rows = sc.get("rows") or []
    if len(rows) != as_int(tot.get("visible_reports")):
        fail("SC-01", "scorecards rows %d != manifest visible %r" % (len(rows), tot.get("visible_reports")))
    row_ids = [r.get("report_id") for r in rows]
    if set(row_ids) != idset:
        fail("SC-02", "scorecards ids != manifest ids (missing %d, extra %d)" % (
            len(idset - set(row_ids)), len(set(row_ids) - idset)))
    if len(set(row_ids)) != len(row_ids):
        fail("SC-03", "duplicate report_id in scorecards")
    main = [r for r in rows if r.get("in_main_stats")]
    expected_main = as_int(tot.get("unique_report_groups")) - as_int(tot.get("t4"))
    if len(main) != expected_main:
        fail("SC-04", "main stats rows %d != unique groups - T4 (%d)" % (len(main), expected_main))
    for r in rows:
        rid = r.get("report_id")
        for k in ROW_REQUIRED:
            if r.get(k) is None or str(r.get(k)).strip() == "":
                fail("SC-05", "%s blank field %s" % (rid, k))
        if not isinstance(r.get("evidence_refs"), list) or not r.get("evidence_refs"):
            fail("SC-06", "%s evidence_refs empty" % rid)
        if not isinstance(r.get("marketing_denominator_units"), int) or r.get("marketing_denominator_units") <= 0:
            fail("SC-07", "%s marketing_denominator_units invalid" % rid)
        else:
            recalc = round(as_int(r.get("marketing_unit_count")) * 1000.0 / r["marketing_denominator_units"]) / 10.0
            if abs(recalc - float(r.get("marketing_share_pct") or 0)) > 0.11:
                fail("SC-08", "%s marketing_share_pct %r != recomputed %.1f" % (rid, r.get("marketing_share_pct"), recalc))
        if as_int(r.get("marketing_unit_count")) > 0:
            units = r.get("marketing_units") or []
            if not units or any(u.get("line") is None or not u.get("quote") or not isinstance(u.get("tags"), list) for u in units):
                fail("SC-09", "%s marketing_units must list line/quote/tags" % rid)
        for k in ("marketing_quality_grade", "marketing_persuasion_grade", "practicality_grade"):
            if r.get(k) not in GRADES:
                fail("SC-10", "%s %s not in grade enum: %r" % (rid, k, r.get(k)))
        og = str(r.get("outcome_grade") or "")
        is_t4 = r.get("evidence_layer") == "T4_anomaly"
        if not (og in GRADES or (is_t4 and og.startswith("NOT_ASSESSABLE"))):
            fail("SC-11", "%s outcome_grade invalid: %r" % (rid, og))
        tp = r.get("truth_profile") or {}
        if r.get("evidence_layer") == "T3_legacy":
            if tp.get("total") is not None:
                fail("SC-12", "%s T3 truth_profile has numeric total (must be NOT_ASSESSABLE)" % rid)
            if not str(tp.get("status") or "").startswith("NOT_ASSESSABLE"):
                fail("SC-12", "%s T3 truth_profile status missing NOT_ASSESSABLE" % rid)
            if not r.get("not_assessable_reason"):
                fail("SC-13", "%s T3 not_assessable_reason empty" % rid)
        elif tp.get("total") is None:
            fail("SC-14", "%s non-T3 truth_profile.total null" % rid)
        if r.get("duplicate_of_report"):
            if r.get("in_main_stats"):
                fail("SC-15", "%s duplicate member counted in main stats" % rid)
            if r.get("duplicate_of_report") not in idset:
                fail("SC-16", "%s duplicate_of_report %r not a report" % (rid, r.get("duplicate_of_report")))
        if is_t4 and r.get("in_main_stats"):
            fail("SC-17", "%s T4 counted in main stats" % rid)
        if is_t4 and len(main) and not og.startswith("NOT_ASSESSABLE"):
            fail("SC-18", "%s T4 outcome not NOT_ASSESSABLE" % rid)
        if og in ("完美", "夯实") and not is_t4:
            if not (isinstance(r.get("external_evidence"), list) and len(r["external_evidence"]) >= 1):
                fail("SC-19", "%s high outcome without independent external evidence" % rid)
            if not str(r.get("process_inference") or "").strip():
                fail("SC-20", "%s high outcome without process inference" % rid)
            if not (isinstance(r.get("practicality_evidence"), list) and r["practicality_evidence"]):
                fail("SC-21", "%s high outcome without practicality evidence" % rid)
        if as_int(tp.get("refuted")) > 0 and og != "拉完了":
            fail("SC-22", "%s refuted>0 but outcome %r != 拉完了" % (rid, og))
        if r.get("practicality_grade") in ("完美", "夯实"):
            ev = r.get("practicality_evidence") or []
            sigs = set(e.get("signal") for e in ev)
            if len(ev) < 3 or "steps" not in sigs or "risks" not in sigs or any(e.get("line") is None or not e.get("quote") for e in ev):
                fail("SC-23", "%s high practicality lacks >=3 evidence with steps+risks" % rid)
    # distributions vs counts
    counts = sc.get("counts") or {}
    gm = counts.get("grades_main") or {}
    dims = {"marketing_quality": "marketing_quality_grade", "marketing_persuasion": "marketing_persuasion_grade",
            "practicality": "practicality_grade", "outcome": "outcome_grade"}
    for dname, key in dims.items():
        dist = dict((g, 0) for g in GRADES)
        for r in main:
            v = r.get(key)
            if v in dist:
                dist[v] += 1
        if sum(dist.values()) != len(main):
            fail("SC-24", "%s distribution sum %d != main %d" % (dname, sum(dist.values()), len(main)))
        stated = gm.get(dname) or {}
        for g in GRADES:
            if as_int(stated.get(g)) != dist[g]:
                fail("SC-25", "%s %s stated %r != recomputed %d" % (dname, g, stated.get(g), dist[g]))
    truth = {"supported": 0, "misleading": 0, "refuted": 0, "insufficient": 0, "unassessed": 0, "opinion": 0, "total": 0}
    for r in main:
        if r.get("evidence_layer") in ("T1_v1_full", "T2_early_no_v1_ledger"):
            tp = r.get("truth_profile") or {}
            if tp.get("total") is not None:
                for k in truth:
                    truth[k] += as_int(tp.get(k))
    st = counts.get("truth_main") or {}
    for k in truth:
        if as_int(st.get(k)) != truth[k]:
            fail("SC-26", "truth_main %s stated %r != recomputed %d" % (k, st.get(k), truth[k]))
    if truth["supported"] + truth["misleading"] + truth["refuted"] + truth["insufficient"] + truth["unassessed"] + truth["opinion"] != truth["total"]:
        fail("SC-27", "truth components do not sum to total")
    sc_tot = sc.get("totals") or {}
    if as_int(sc_tot.get("main_stats_rows")) != len(main):
        fail("SC-28", "scorecards totals.main_stats_rows %r != main %d" % (sc_tot.get("main_stats_rows"), len(main)))

    # ---------------- calibration ----------------
    pairs = cal.get("pairs") or []
    unit_count = as_int(cal.get("unit_count"))
    if not (25 <= unit_count <= 40):
        fail("CAL-01", "unit_count %r outside 25-40" % cal.get("unit_count"))
    if as_int(cal.get("ratings_total")) != unit_count * 4 or len(pairs) != unit_count * 4:
        fail("CAL-02", "ratings_total %r / pairs %d != unit_count*4 %d" % (cal.get("ratings_total"), len(pairs), unit_count * 4))
    n = len(pairs)
    if n:
        idx = lambda g: GRADES.index(g) if g in GRADES else None
        bad = [p for p in pairs if p.get("A") not in GRADES or p.get("B") not in GRADES]
        if bad:
            fail("CAL-03", "%d pairs with invalid grade" % len(bad))
        exact = sum(1 for p in pairs if p.get("A") == p.get("B"))
        adjacent = sum(1 for p in pairs if idx(p.get("A")) is not None and idx(p.get("B")) is not None and abs(idx(p["A"]) - idx(p["B"])) <= 1)
        severe = sum(1 for p in pairs if {p.get("A"), p.get("B")} == {"完美", "拉完了"})
        exact_pct, adjacent_pct = pct(exact, n), pct(adjacent, n)
        mat = dict((a, dict((b, 0) for b in GRADES)) for a in GRADES)
        ma = dict((g, 0) for g in GRADES)
        mb = dict((g, 0) for g in GRADES)
        for p in pairs:
            if p.get("A") in GRADES and p.get("B") in GRADES:
                mat[p["A"]][p["B"]] += 1
                ma[p["A"]] += 1
                mb[p["B"]] += 1
        od = ed = 0.0
        for a in GRADES:
            for b in GRADES:
                w = abs(GRADES.index(a) - GRADES.index(b)) / (len(GRADES) - 1)
                od += w * mat[a][b] / n
                ed += w * (ma[a] / n) * (mb[b] / n)
        kappa = 1.0 if ed == 0 else 1 - od / ed
        ag = cal.get("agreement") or {}
        if abs(float(ag.get("exact_pct") or 0) - exact_pct) > 0.11:
            fail("CAL-04", "agreement.exact_pct %r != recomputed %.1f" % (ag.get("exact_pct"), exact_pct))
        if abs(float(ag.get("adjacent_pct") or 0) - adjacent_pct) > 0.11:
            fail("CAL-05", "agreement.adjacent_pct %r != recomputed %.1f" % (ag.get("adjacent_pct"), adjacent_pct))
        if as_int(ag.get("severe_mismatch")) != severe:
            fail("CAL-06", "agreement.severe_mismatch %r != recomputed %d" % (ag.get("severe_mismatch"), severe))
        if abs(float(ag.get("weighted_kappa_linear") or 0) - round(kappa, 3)) > 0.002:
            fail("CAL-07", "agreement.weighted_kappa_linear %r != recomputed %.3f" % (ag.get("weighted_kappa_linear"), kappa))
        th = cal.get("thresholds") or {}
        if not (exact_pct >= 80 or adjacent_pct >= 95):
            fail("CAL-08", "exact %.1f%% and adjacent %.1f%% both below threshold" % (exact_pct, adjacent_pct))
        if severe != 0:
            fail("CAL-09", "severe mismatch %d != 0" % severe)
        if round(kappa, 3) < 0.6:
            fail("CAL-10", "weighted kappa %.3f < 0.6" % kappa)
        for k in ("exact_ge_80_or_adjacent_ge_95", "severe_mismatch_0", "weighted_kappa_ge_0_6"):
            if th.get(k) is not True:
                fail("CAL-11", "thresholds.%s not true" % k)
        if cal.get("all_pass") is not True:
            fail("CAL-12", "calibration all_pass not true")
    gd = cal.get("grade_distribution") or {}
    for dname in dims:
        d = gd.get(dname) or {}
        for prefix in ("population", "sample_anchor", "reviewer_A", "reviewer_B", "structurally_absent_in_population", "present_but_not_sampled"):
            if not any(str(k).startswith(prefix) for k in d):
                fail("CAL-13", "grade_distribution.%s missing %s*" % (dname, prefix))
    if not (cal.get("sample_limitations") or {}).get("note"):
        fail("CAL-14", "sample_limitations.note missing (must disclose structural absence)")
    if not cal.get("selection_method"):
        fail("CAL-15", "selection_method missing")

    # ---------------- overall-evals ----------------
    if ov.get("all_pass") is not True:
        fail("OV-01", "overall-evals all_pass not true")
    hg = ov.get("hard_gates") or {}
    for h in H_IDS:
        if not (hg.get(h) or {}).get("pass"):
            fail("OV-02", "%s not pass" % h)
    rub = ov.get("rubric") or {}
    if not (rub.get("pass") is True and as_int(rub.get("total")) >= 85):
        fail("OV-03", "rubric not pass or total %r < 85" % rub.get("total"))
    for dname, d in (rub.get("dims") or {}).items():
        if float(d.get("ratio") or 0) < 0.6:
            fail("OV-04", "rubric dim %s ratio %r < 0.6" % (dname, d.get("ratio")))
    neg = ov.get("negative_sample_tests") or {}
    if as_int(neg.get("total")) != 9 or as_int(neg.get("caught")) != 9:
        fail("OV-05", "negative tests %r/%r != 9/9" % (neg.get("caught"), neg.get("total")))
    for c in neg.get("cases") or []:
        if not c.get("caught"):
            fail("OV-06", "negative case %r not caught" % c.get("id"))
    spot = ov.get("traceability_spotcheck") or {}
    if as_int(spot.get("sampled")) < 30:
        fail("OV-07", "spotcheck sampled %r < 30" % spot.get("sampled"))
    if as_int(spot.get("passed")) < math.ceil(0.95 * as_int(spot.get("sampled"))) or float(spot.get("pass_rate_pct") or 0) < 95:
        fail("OV-08", "spotcheck passed %r/%r < 95%%" % (spot.get("passed"), spot.get("sampled")))
    if not ov.get("acceptance_signoff"):
        fail("OV-09", "overall-evals.acceptance_signoff missing")

    # ---------------- report ----------------
    for i in range(1, 13):
        if ("## %d." % i) not in rep:
            fail("REP-01", "report missing chapter ## %d." % i)
    for a in ("附录 A", "附录 B", "附录 C"):
        if a not in rep:
            fail("REP-02", "report missing %s" % a)
    for mk in REPORT_MARKERS:
        if mk not in rep:
            fail("REP-03", "report missing marker %r" % mk)
    must_nums = [str(as_int(tot.get("visible_reports"))), str(as_int(tot.get("unique_report_groups"))),
                 str(len(main)), str(truth["total"])]
    ag = cal.get("agreement") or {}
    if ag.get("exact_pct") is not None:
        must_nums.append(str(ag.get("exact_pct")))
    if ag.get("weighted_kappa_linear") is not None:
        must_nums.append(str(ag.get("weighted_kappa_linear")))
    for num in must_nums:
        if num not in rep:
            fail("REP-04", "report missing number %r" % num)
    if len(rep) < 5000:
        fail("REP-05", "report too short (%d chars < 5000)" % len(rep))

    # ---------------- meta (optional) ----------------
    if meta is not None:
        themes = meta.get("themes") or []
        if len(themes) < 5:
            fail("META-01", "themes %d < 5" % len(themes))
        for t in themes:
            if as_int(t.get("supports")) < 3:
                fail("META-02", "theme %r supports %r < 3" % (t.get("id"), t.get("supports")))
            if as_int(t.get("counterexamples")) < 1:
                fail("META-03", "theme %r counterexamples %r < 1" % (t.get("id"), t.get("counterexamples")))
            if not t.get("confidence"):
                fail("META-04", "theme %r confidence missing" % t.get("id"))

    return {"ok": not failures, "failures": failures, "main_rows": len(main),
            "truth_total": truth["total"]}


def load_dir(d):
    files = {
        "manifest": os.path.join(d, "manifest.json"),
        "scorecards": os.path.join(d, "scorecards.json"),
        "calibration": os.path.join(d, "calibration-log.json"),
        "overall_evals": os.path.join(d, "overall-evals.json"),
        "report": os.path.join(d, "全盘尽调复盘总结报告.md"),
    }
    out = {}
    missing = []
    for k, p in files.items():
        if not os.path.exists(p):
            missing.append(p)
            continue
        if k == "report":
            with open(p, encoding="utf-8") as f:
                out[k] = f.read()
        else:
            with open(p, encoding="utf-8") as f:
                out[k] = json.load(f)
    m = os.path.join(d, "report-meta.json")
    if os.path.exists(m):
        with open(m, encoding="utf-8") as f:
            out["meta"] = json.load(f)
    if missing:
        raise SystemExit("missing files: " + ", ".join(missing))
    return out


def run_bundle(path):
    with open(path, encoding="utf-8") as f:
        bundle = json.load(f)
    cases = bundle.get("cases") or []
    if not cases:
        raise SystemExit("bundle has no cases")
    defaults = dict(bundle.get("defaults") or {})
    bad = 0
    for c in cases:
        files = dict(defaults)
        files.update(c.get("files") or {})
        res = check(files)
        expect = c.get("expect", "ok")
        good = (res["ok"] if expect == "ok" else not res["ok"])
        if not good:
            bad += 1
        codes = sorted(set(f["code"] for f in res["failures"]))
        print(("%s %s (expect=%s, got=%s)" % ("PASS" if good else "FAIL", c.get("name"), expect, "ok" if res["ok"] else "fail"))
              + (" failures=" + ",".join(codes) if codes else ""))
        if expect != "ok" and c.get("expect_code") and c["expect_code"] not in codes:
            print("  WARN expected failure code %r not triggered" % c["expect_code"])
    print("BUNDLE_%s %d/%d" % ("OK" if bad == 0 else "FAIL", len(cases) - bad, len(cases)))
    return 0 if bad == 0 else 1


def main():
    ap = argparse.ArgumentParser(description="overall review deterministic checker (overall-v1)")
    ap.add_argument("--dir", help="全盘复盘目录（含 manifest.json/scorecards.json/calibration-log.json/overall-evals.json/全盘尽调复盘总结报告.md）")
    ap.add_argument("--bundle", help="评测用例 JSON：{cases:[{name, expect:ok|fail, expect_code?, files:{manifest,scorecards,calibration,overall_evals,report,meta?}}]}")
    ap.add_argument("--json", action="store_true", help="JSON 输出（目录模式）")
    args = ap.parse_args()
    if args.bundle:
        return run_bundle(args.bundle)
    if not args.dir:
        ap.error("需要 --dir 或 --bundle")
    res = check(load_dir(args.dir))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print("OVERALL_CHECK %s | failures=%d | main_rows=%d truth_total=%d" % (
            "OK" if res["ok"] else "FAIL", len(res["failures"]), res["main_rows"], res["truth_total"]))
        for f in res["failures"]:
            print("  %s: %s" % (f["code"], f["msg"]))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

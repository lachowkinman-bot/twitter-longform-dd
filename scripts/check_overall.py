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
import hashlib
import json
import math
import os
import re
import sys

GRADES = ["完美", "夯实", "中规中矩", "NPC", "拉完了"]
H_IDS = ["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8", "H9", "H10"]
TIER_KEYS = {"T1_v1_full": "t1", "T2_early_no_v1_ledger": "t2", "T3_legacy": "t3", "T4_anomaly": "t4"}
ROW_REQUIRED = ["report_id", "title", "report_path", "evidence_layer", "confidence", "assessor_notes",
                "claimed_result", "process_inference", "marketing_quality_grade",
                "marketing_persuasion_grade", "practicality_grade"]
REPORT_MARKERS = [
    "冻结日期", "T3 legacy", "T4", "legacy", "NOT_ASSESSABLE", "证据不足", "article_verdict",
    "营销可信度", "营销说服力", "marketing_share_pct", "分母", "partial_fail", "暂缓", "known-missing",
    "非 clippings", "局限", "待补证", "溯源评估", "定期复盘", "技能同步", "自动化",
    "v1.2 接口", "review-revision", "evidence_refs",
]
UNIT_SUFFIX = ("份", "个", "组", "条")


def pct(n, d):
    return round(n * 1000.0 / d) / 10.0 if d else 0.0


def as_int(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check(files, opts=None):
    """files: dict with parsed manifest/scorecards/calibration/overall_evals/meta (dicts) and report (str).
    opts.strict_paths: report paths must exist on disk and match sha256 / resolvable evidence refs."""
    strict = bool((opts or {}).get("strict_paths"))
    qa_dir = (opts or {}).get("qa_dir") or None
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
    # manifest is a disk snapshot: with strict paths every report must exist and match its frozen sha256
    if strict:
        for r in reports:
            p = r.get("path")
            if not p or not os.path.exists(p):
                fail("MAN-12", "%s path missing on disk: %r" % (r.get("report_id"), p))
                continue
            if r.get("sha256") and sha256_file(p) != r.get("sha256"):
                fail("MAN-13", "%s sha256 differs from frozen manifest (report changed after freeze)" % r.get("report_id"))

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
        refs = r.get("evidence_refs")
        if not isinstance(refs, list) or not refs:
            fail("SC-06", "%s evidence_refs empty" % rid)
        else:
            for ref in refs:
                t = ref.get("type")
                if t == "report_line":
                    if not ref.get("report_path") or as_int(ref.get("line"), -1) < 1 or not str(ref.get("quote") or "").strip():
                        fail("SC-06", "%s report_line ref needs report_path/line>=1/quote" % rid)
                    elif strict and os.path.exists(ref["report_path"]):
                        lines = open(ref["report_path"], encoding="utf-8", errors="replace").read().splitlines()
                        ln = lines[as_int(ref["line"]) - 1] if as_int(ref["line"]) <= len(lines) else ""
                        q = " ".join(str(ref["quote"]).split())[:24]
                        if q not in " ".join(ln.split()):
                            fail("SC-06", "%s report_line quote not found at %s:%s" % (rid, os.path.basename(ref["report_path"]), ref["line"]))
                elif t == "v1_claim":
                    if not ref.get("idx") or not ref.get("claim_id"):
                        fail("SC-06", "%s v1_claim ref needs idx/claim_id" % rid)
                    elif strict and qa_dir:
                        qp = os.path.join(qa_dir, str(ref["idx"]) + ".v1.json")
                        if os.path.exists(qp):
                            try:
                                v1 = json.load(open(qp, encoding="utf-8"))
                                if not any(str(c.get("claim_id")) == str(ref["claim_id"]) for c in v1.get("claims") or []):
                                    fail("SC-06", "%s v1_claim %s not found in %s" % (rid, ref["claim_id"], os.path.basename(qp)))
                            except Exception as e:  # noqa: BLE001
                                fail("SC-06", "%s v1_claim resolution error: %s" % (rid, e))
                        else:
                            fail("SC-06", "%s v1_claim ref %s cannot be resolved: %s missing" % (rid, ref["claim_id"], os.path.basename(qp)))
                else:
                    fail("SC-06", "%s evidence_ref unknown type %r" % (rid, t))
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
            numeric = [k for k in ("supported", "misleading", "refuted", "insufficient", "unassessed", "opinion") if tp.get(k) is not None]
            if numeric:
                fail("SC-12", "%s T3 truth_profile carries claim-level numbers %s (must be NOT_ASSESSABLE, never fake)" % (rid, ",".join(numeric)))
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
        if is_t4 and not og.startswith("NOT_ASSESSABLE"):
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
        if not pairs:
            continue
        dp = [p for p in pairs if p.get("dim") == dname]
        if len(dp) != unit_count:
            fail("CAL-17", "pairs for dim %s = %d != unit_count %d" % (dname, len(dp), unit_count))
            continue
        pop = dict((g, 0) for g in GRADES)
        for r in main:
            v = r.get(dims[dname])
            if v in pop:
                pop[v] += 1
        samp, ra, rb = (dict((g, 0) for g in GRADES) for _ in range(3))
        for p in dp:
            for v, m in ((p.get("anchor"), samp), (p.get("A"), ra), (p.get("B"), rb)):
                if v in m:
                    m[v] += 1
        stored = {}
        for k, v in d.items():
            for prefix in ("population", "sample_anchor", "reviewer_A", "reviewer_B"):
                if str(k).startswith(prefix) and isinstance(v, dict):
                    stored[prefix] = v
        for prefix, calc in (("population", pop), ("sample_anchor", samp), ("reviewer_A", ra), ("reviewer_B", rb)):
            s = stored.get(prefix) or {}
            for g in GRADES:
                if as_int(s.get(g)) != calc[g]:
                    fail("CAL-16", "%s %s[%s] stored %r != recomputed %d" % (dname, prefix, g, s.get(g), calc[g]))
        absent = sorted(g for g in GRADES if pop[g] == 0)
        if absent != sorted(d.get("structurally_absent_in_population") or []):
            fail("CAL-18", "%s structurally_absent stored %r != recomputed %r" % (dname, d.get("structurally_absent_in_population"), absent))
        pns = sorted(g for g in GRADES if pop[g] > 0 and samp[g] == 0)
        if pns != sorted(d.get("present_but_not_sampled") or []):
            fail("CAL-19", "%s present_but_not_sampled stored %r != recomputed %r" % (dname, d.get("present_but_not_sampled"), pns))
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
    items = spot.get("items") or []
    if items:
        oks = sum(1 for x in items if x.get("ok"))
        if len(items) != as_int(spot.get("sampled")) or oks != as_int(spot.get("passed")):
            fail("OV-10", "spotcheck items %d (ok %d) inconsistent with sampled %r / passed %r" % (len(items), oks, spot.get("sampled"), spot.get("passed")))
    if not ov.get("acceptance_signoff"):
        fail("OV-09", "overall-evals.acceptance_signoff missing")
    # independent review binding: required in strict mode; when provided it must be bound to THIS report and be PASS
    ir = files.get("independent_review")
    if ir is None and strict:
        fail("IR-00", "independent-review.json missing: independent review binding cannot be verified")
    if ir is not None:
        rsha = files.get("report_sha256")
        bound = (ir.get("reviewer") or {}).get("report_sha256")
        if not rsha or bound != rsha:
            fail("IR-01", "independent review not bound to current report sha256 (reviewer=%r current=%r)" % (bound, rsha))
        if ir.get("verdict") != "PASS" or (ir.get("critical") or []) or (ir.get("major") or []):
            fail("IR-02", "independent review not PASS or has critical/major (verdict=%r critical=%d major=%d)" % (ir.get("verdict"), len(ir.get("critical") or []), len(ir.get("major") or [])))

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
    labeled = [(as_int(tot.get("visible_reports")), "visible reports"), (as_int(tot.get("unique_report_groups")), "unique groups"),
               (len(main), "main stats rows"), (truth["total"], "truth claims")]
    unit_re = re.compile(r"\s*(" + "|".join(UNIT_SUFFIX) + ")")
    for num, what in labeled:
        if not unit_re.search(rep, rep.find(str(num))) or not any(re.search(re.escape(str(num)) + r"\s*" + u, rep) for u in UNIT_SUFFIX):
            fail("REP-04", "report missing %s %r followed by a unit (%s)" % (what, num, "/".join(UNIT_SUFFIX)))
    ag = cal.get("agreement") or {}
    for num, what in ((ag.get("exact_pct"), "calibration exact_pct"), (ag.get("weighted_kappa_linear"), "calibration kappa")):
        if num is not None and str(num) not in rep:
            fail("REP-04", "report missing %s %r" % (what, num))
    if len(rep) < 5000:
        fail("REP-05", "report too short (%d chars < 5000)" % len(rep))

    # ---------------- meta (required: theme gate) ----------------
    if meta is None:
        fail("META-00", "report-meta.json missing: theme gate cannot be verified")
    else:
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


def find_qa_dir(start):
    """Locate the v1 ledger qa/ dir: scan up to 4 ancestors and their children, pick the one with the most <idx>.v1.json."""
    cands = []
    cur = os.path.abspath(start)
    for _ in range(4):
        try:
            names = os.listdir(cur)
        except OSError:
            names = []
        for q in [os.path.join(cur, "qa")] + [os.path.join(cur, nm, "qa") for nm in names]:
            if os.path.isdir(q) and q not in cands:
                cands.append(q)
        nxt = os.path.dirname(cur)
        if nxt == cur:
            break
        cur = nxt
    if not cands:
        return None

    def score(q):
        try:
            return sum(1 for f in os.listdir(q) if f.endswith(".v1.json"))
        except OSError:
            return 0

    best = max(cands, key=score)
    return best if score(best) > 0 else cands[0]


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
            out["report_sha256"] = sha256_file(p)
        else:
            with open(p, encoding="utf-8") as f:
                out[k] = json.load(f)
    for k, name in (("meta", "report-meta.json"), ("independent_review", "independent-review.json")):
        p = os.path.join(d, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                out[k] = json.load(f)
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
        res = check(files, {"strict_paths": False})
        expect = c.get("expect", "ok")
        good = (res["ok"] if expect == "ok" else not res["ok"])
        codes = sorted(set(f["code"] for f in res["failures"]))
        if expect != "ok" and c.get("expect_code") and c["expect_code"] not in codes:
            good = False
            print("  MISSING expected failure code %r (got %s)" % (c["expect_code"], ",".join(codes) or "none"))
        if not good:
            bad += 1
        print(("%s %s (expect=%s, got=%s)" % ("PASS" if good else "FAIL", c.get("name"), expect, "ok" if res["ok"] else "fail"))
              + (" failures=" + ",".join(codes) if codes else ""))
    print("BUNDLE_%s %d/%d" % ("OK" if bad == 0 else "FAIL", len(cases) - bad, len(cases)))
    return 0 if bad == 0 else 1


def main():
    ap = argparse.ArgumentParser(description="overall review deterministic checker (overall-v1)")
    ap.add_argument("--dir", help="全盘复盘目录（含 manifest.json/scorecards.json/calibration-log.json/overall-evals.json/全盘尽调复盘总结报告.md）")
    ap.add_argument("--bundle", help="评测用例 JSON：{cases:[{name, expect:ok|fail, expect_code?, files:{manifest,scorecards,calibration,overall_evals,report,meta?}}]}")
    ap.add_argument("--json", action="store_true", help="JSON 输出（目录模式）")
    ap.add_argument("--strict-paths", dest="strict_paths", action="store_true", default=None, help="目录模式默认开启：manifest 报告必须存在且 sha256 与冻结值一致，evidence_refs 需可解析")
    ap.add_argument("--no-strict-paths", dest="strict_paths", action="store_false", help="关闭磁盘路径/哈希校验（仅适合合成夹具）")
    ap.add_argument("--qa-dir", help="v1 台账目录（qa/<idx>.v1.json），缺省自动在整体目录附近查找")
    args = ap.parse_args()
    if args.bundle:
        return run_bundle(args.bundle)
    if not args.dir:
        ap.error("需要 --dir 或 --bundle")
    strict = True if args.strict_paths is None else args.strict_paths
    qa_dir = args.qa_dir or (find_qa_dir(args.dir) if strict else None)
    res = check(load_dir(args.dir), {"strict_paths": strict, "qa_dir": qa_dir})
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

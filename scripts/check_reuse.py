#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_reuse.py — 复用导向尽调 v2（reuse-v1 / triage-v1）确定性校验器（0 LLM，纯标准库）。

校验对象：复用导向尽调 v2 的 `reuse/<idx>.json`（reuse-v1 契约）与可选配对的 `triage/<idx>.json`（triage-v1）。
检查范围：字段完整性、枚举/模式、source_hash、source_spans 格式与范围（a<=b）、method/reusable_logic 证据跨度非空、
ontology 实体/关系枚举与悬挂引用、triage ↔ reuse 一致性、以及**许可红线**：
  - `commercial_use == "commercial_ok"` 必须 license 属于白名单（MIT/Apache-2.0/BSD-2-Clause/BSD-3-Clause/ISC/Unlicense/CC0-1.0），
    且 license_evidence 为 ≥8 字符的非占位证据（含「未核」/「NOASSERTION」等一律判违规）；
  - `allowed_use == "direct"` 仅允许出现在有开放许可证据的语境；纯文章（版权默认保留）应为 `reference_only` / `unknown_needs_check`。
说明：本脚本是轻量确定性闸门（与工作目录 reuse-validate.mjs 的完整 JSON-Schema 校验互补），不是完整 JSON Schema 实现。

用法：
  python scripts/check_reuse.py <reuse.json> [<reuse.json> ...] [--triage-dir DIR] [--json]
  python scripts/check_reuse.py --dir <reuse_dir> [--triage-dir DIR] [--json]
  python scripts/check_reuse.py --bundle <cases.json> [--json]     # 评测用例包：[{name, reuse, triage?}]
退出码：0 全部通过 / 1 有违规 / 2 参数或输入错误
"""
import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

WHITELIST = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Unlicense", "CC0-1.0"}
ALLOWED_USE = {"direct", "reference_only", "unknown_needs_check"}
CONFIDENCE = {"high", "medium", "low"}
ENTITY_TYPES = {"Article", "Author", "Organization", "URL", "Evidence", "Claim", "License", "Method", "Pattern",
                "ArchitecturePattern", "RuntimeLogic", "ActionPlan", "DistillationMethod", "CodeAsset", "Repo", "Package",
                "AppBlueprint", "Skill", "Topic", "Problem", "UseCase", "Tool", "Combination", "GraphView"}
RELATION_TYPES = {"extracted_from", "supports", "refutes", "teaches", "requires", "implements", "extends", "complements",
                  "contradicts", "alternative_to", "same_as", "licensed_under", "commercial_use_allowed", "depends_on",
                  "part_of", "derived_from", "distilled_to_skill"}
TOP_KEYS = {"idx", "schema_version", "source_hash", "triage", "summary", "methods", "code_assets", "app_blueprints",
            "skill_candidates", "reusable_logic", "combinations", "ontology", "unverified"}
SPAN_RE = re.compile(r"^L(\d+)(?:-L?(\d+))?$")


def valid_span(s):
    m = SPAN_RE.match(str(s))
    if not m:
        return False
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) else a
    return 1 <= a <= b


def check_span_list(spans, where, errs):
    if not isinstance(spans, list) or not spans:
        errs.append(f"{where}: source_spans 必须是非空数组")
        return
    for s in spans:
        if not valid_span(s):
            errs.append(f"{where}: source_span 非法（应为 L12 或 L12-L20 且 a<=b）: {s!r}")


def validate_triage(t):
    errs = []
    if not isinstance(t, dict):
        return ["triage 不是对象"]
    if t.get("schema_version") != "triage-v1":
        errs.append("triage.schema_version 必须为 triage-v1")
    if not re.match(r"^[0-9]+$", str(t.get("idx", ""))):
        errs.append("triage.idx 必须为数字字符串")
    allowed_ct = {"methodology", "code", "skill", "opinion", "soft_ad", "news", "list", "tool_release", "report", "other"}
    if t.get("content_type") not in allowed_ct:
        errs.append(f"triage.content_type 非法: {t.get('content_type')!r}")
    if not (isinstance(t.get("reuse_value"), int) and 0 <= t["reuse_value"] <= 5):
        errs.append("triage.reuse_value 必须为 0-5 整数")
    if t.get("skill_candidate") not in {"high", "medium", "low", "none"}:
        errs.append(f"triage.skill_candidate 非法: {t.get('skill_candidate')!r}")
    if t.get("depth") not in {"standard", "deep", "skill"}:
        errs.append(f"triage.depth 非法: {t.get('depth')!r}")
    if not (isinstance(t.get("priority"), int) and 1 <= t["priority"] <= 5):
        errs.append("triage.priority 必须为 1-5 整数")
    if not isinstance(t.get("candidate_items"), list):
        errs.append("triage.candidate_items 必须为数组")
    if not isinstance(t.get("reason"), str) or not t.get("reason", "").strip():
        errs.append("triage.reason 必须为非空字符串")
    return errs


def validate_reuse(d, triage=None):
    errs = []
    if not isinstance(d, dict):
        return ["reuse 不是对象"]
    extra = set(d.keys()) - TOP_KEYS
    missing = TOP_KEYS - set(d.keys())
    if missing:
        errs.append(f"缺少顶层字段: {sorted(missing)}")
    if extra:
        errs.append(f"存在未声明顶层字段: {sorted(extra)}")
    if not re.match(r"^[0-9]+$", str(d.get("idx", ""))):
        errs.append("idx 必须为数字字符串")
    if d.get("schema_version") != "reuse-v1":
        errs.append("schema_version 必须为 reuse-v1")
    if not re.match(r"^sha256:[0-9a-f]{64}$", str(d.get("source_hash", ""))):
        errs.append("source_hash 必须为 sha256:<64位十六进制>")
    tr = d.get("triage")
    if not isinstance(tr, dict):
        errs.append("reuse.triage 缺失或不是对象")
    else:
        if not (isinstance(tr.get("value_score"), int) and 0 <= tr["value_score"] <= 5):
            errs.append("reuse.triage.value_score 必须为 0-5 整数")
        if tr.get("skill_candidate") not in {"high", "medium", "low", "none"}:
            errs.append("reuse.triage.skill_candidate 非法")
        if tr.get("depth") not in {"standard", "deep", "skill"}:
            errs.append("reuse.triage.depth 非法")
        if isinstance(triage, dict):
            if str(triage.get("idx")) != str(d.get("idx")):
                errs.append("triage.idx 与 reuse.idx 不一致")
            if triage.get("reuse_value") != tr.get("value_score"):
                errs.append("triage.reuse_value != reuse.triage.value_score")
            if triage.get("skill_candidate") != tr.get("skill_candidate"):
                errs.append("triage.skill_candidate != reuse.triage.skill_candidate")
            if triage.get("depth") != tr.get("depth"):
                errs.append("triage.depth != reuse.triage.depth")
    sm = d.get("summary")
    if not isinstance(sm, dict):
        errs.append("summary 缺失或不是对象")
    else:
        if not (isinstance(sm.get("one_liner"), str) and 1 <= len(sm["one_liner"]) <= 300):
            errs.append("summary.one_liner 必须为 1-300 字符")
        if not sm.get("verification_status"):
            errs.append("summary.verification_status 缺失")
        if not isinstance(sm.get("risk_flags"), list):
            errs.append("summary.risk_flags 必须为数组")
    for key in ("methods", "code_assets", "app_blueprints", "skill_candidates", "reusable_logic", "combinations", "unverified"):
        if not isinstance(d.get(key), list):
            errs.append(f"{key} 必须为数组")
    for i, m in enumerate(d.get("methods") or []):
        w = f"methods[{i}]"
        if not isinstance(m, dict):
            errs.append(f"{w}: 不是对象"); continue
        if not re.match(r"^M[0-9]+$", str(m.get("id", ""))):
            errs.append(f"{w}: id 必须匹配 M<n>")
        if not m.get("name"):
            errs.append(f"{w}: name 缺失")
        if not isinstance(m.get("steps"), list) or not m.get("steps"):
            errs.append(f"{w}: steps 必须非空")
        if not m.get("completion_signal"):
            errs.append(f"{w}: completion_signal 缺失")
        check_span_list(m.get("source_spans"), w, errs)
        if not isinstance(m.get("evidence_refs"), list):
            errs.append(f"{w}: evidence_refs 必须为数组")
        if m.get("allowed_use") not in ALLOWED_USE:
            errs.append(f"{w}: allowed_use 非法: {m.get('allowed_use')!r}")
        if m.get("confidence") not in CONFIDENCE:
            errs.append(f"{w}: confidence 非法: {m.get('confidence')!r}")
    for i, r in enumerate(d.get("reusable_logic") or []):
        w = f"reusable_logic[{i}]"
        if not isinstance(r, dict):
            errs.append(f"{w}: 不是对象"); continue
        if not re.match(r"^R[0-9]+$", str(r.get("id", ""))):
            errs.append(f"{w}: id 必须匹配 R<n>")
        if r.get("kind") not in {"architecture", "runtime_logic", "action_plan", "distillation_method"}:
            errs.append(f"{w}: kind 非法: {r.get('kind')!r}")
        if not r.get("summary"):
            errs.append(f"{w}: summary 缺失")
        if r.get("allowed_use") not in ALLOWED_USE:
            errs.append(f"{w}: allowed_use 非法")
        check_span_list(r.get("source_spans"), w, errs)
    for i, a in enumerate(d.get("code_assets") or []):
        w = f"code_assets[{i}]"
        if not isinstance(a, dict):
            errs.append(f"{w}: 不是对象"); continue
        if not re.match(r"^A[0-9]+$", str(a.get("id", ""))):
            errs.append(f"{w}: id 必须匹配 A<n>")
        if a.get("kind") not in {"repo", "snippet", "package", "app_blueprint"}:
            errs.append(f"{w}: kind 非法: {a.get('kind')!r}")
        if a.get("commercial_use") not in {"commercial_ok", "reference_only", "unknown"}:
            errs.append(f"{w}: commercial_use 非法: {a.get('commercial_use')!r}")
        if a.get("effort") not in {"S", "M", "L"}:
            errs.append(f"{w}: effort 非法")
        if not isinstance(a.get("notice_required"), bool):
            errs.append(f"{w}: notice_required 必须为布尔")
        if not isinstance(a.get("license_evidence"), str) or not a.get("license_evidence", "").strip():
            errs.append(f"{w}: license_evidence 缺失")
        if a.get("commercial_use") == "commercial_ok":
            lic = str(a.get("license", ""))
            ev = str(a.get("license_evidence", ""))
            if lic not in WHITELIST:
                errs.append(f"{w}: 许可红线违规：commercial_ok 但 license={lic!r} 不在白名单")
            if len(ev.strip()) < 8 or ("未核" in ev) or ("NOASSERTION" in ev.upper()) or ("unknown" in ev.lower() and "LICENSE" not in ev):
                errs.append(f"{w}: 许可红线违规：commercial_ok 的 license_evidence 必须是已核 LICENSE 原文证据（当前: {ev[:60]!r}）")
    for i, k in enumerate(d.get("skill_candidates") or []):
        w = f"skill_candidates[{i}]"
        if not isinstance(k, dict):
            errs.append(f"{w}: 不是对象"); continue
        if not re.match(r"^K[0-9]+$", str(k.get("id", ""))):
            errs.append(f"{w}: id 必须匹配 K<n>")
        if k.get("type") not in set("ABCDEF"):
            errs.append(f"{w}: type 非法: {k.get('type')!r}")
        if not (isinstance(k.get("priority"), int) and 1 <= k["priority"] <= 5):
            errs.append(f"{w}: priority 必须为 1-5 整数")
        if k.get("longform_to_skill") not in {"run", "hold", "no"}:
            errs.append(f"{w}: longform_to_skill 非法")
        if not isinstance(k.get("scope_warning"), bool):
            errs.append(f"{w}: scope_warning 必须为布尔")
        if not k.get("reason"):
            errs.append(f"{w}: reason 缺失")
    for i, b in enumerate(d.get("app_blueprints") or []):
        w = f"app_blueprints[{i}]"
        if not isinstance(b, dict):
            errs.append(f"{w}: 不是对象"); continue
        if not re.match(r"^B[0-9]+$", str(b.get("id", ""))):
            errs.append(f"{w}: id 必须匹配 B<n>")
        for fld in ("architecture", "data_flow", "dependencies", "mvp_steps", "risks"):
            if not isinstance(b.get(fld), list):
                errs.append(f"{w}: {fld} 必须为数组")
    ont = d.get("ontology")
    if not isinstance(ont, dict):
        errs.append("ontology 缺失或不是对象")
    else:
        ents = ont.get("entities") or []
        rels = ont.get("relations") or []
        ids = set()
        if not isinstance(ents, list) or not isinstance(rels, list):
            errs.append("ontology.entities/relations 必须为数组")
        else:
            for i, e in enumerate(ents):
                w = f"ontology.entities[{i}]"
                if not isinstance(e, dict):
                    errs.append(f"{w}: 不是对象"); continue
                if not re.match(r"^entity:[a-z_]+:.+$", str(e.get("id", ""))):
                    errs.append(f"{w}: id 必须匹配 entity:<type_lower>:<slug>")
                if e.get("type") not in ENTITY_TYPES:
                    errs.append(f"{w}: type 非法: {e.get('type')!r}")
                if not e.get("name"):
                    errs.append(f"{w}: name 缺失")
                ids.add(e.get("id"))
            for i, r in enumerate(rels):
                w = f"ontology.relations[{i}]"
                if not isinstance(r, dict):
                    errs.append(f"{w}: 不是对象"); continue
                if r.get("type") not in RELATION_TYPES:
                    errs.append(f"{w}: type 非法: {r.get('type')!r}")
                if r.get("from") not in ids or r.get("to") not in ids:
                    errs.append(f"{w}: 悬挂关系（from/to 未在本篇 entities 中声明）: {r.get('from')} -> {r.get('to')}")
                if not isinstance(r.get("evidence_refs"), list):
                    errs.append(f"{w}: evidence_refs 必须为数组")
                if r.get("confidence") not in CONFIDENCE:
                    errs.append(f"{w}: confidence 非法")
    for i, u in enumerate(d.get("unverified") or []):
        if not isinstance(u, str):
            errs.append(f"unverified[{i}] 必须为字符串")
    if isinstance(triage, dict):
        errs.extend("triage: " + e for e in validate_triage(triage))
    return errs


def run_bundle(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    cases = data if isinstance(data, list) else data.get("cases", [])
    results = []
    for c in cases:
        errs = validate_reuse(c.get("reuse"), c.get("triage"))
        results.append({"name": c.get("name", "?"), "valid": not errs, "violations": errs})
    return results


def main():
    ap = argparse.ArgumentParser(description="复用导向尽调 v2 reuse-v1/triage-v1 确定性校验器")
    ap.add_argument("files", nargs="*", help="reuse JSON 文件")
    ap.add_argument("--dir", help="reuse JSON 目录（扫描 *.json）")
    ap.add_argument("--triage-dir", help="配对的 triage JSON 目录（按 <idx>.json 读取）")
    ap.add_argument("--bundle", help="评测用例包 JSON：[{name, reuse, triage?}]")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    args = ap.parse_args()
    if args.bundle:
        results = run_bundle(args.bundle)
        bad = [r for r in results if not r["valid"]]
        out = {"bundle": args.bundle, "cases": len(results), "valid": len(results) - len(bad), "invalid": len(bad), "results": results}
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=1))
        else:
            for r in results:
                print(("PASS " if r["valid"] else "FAIL ") + r["name"] + ("" if r["valid"] else " :: " + "; ".join(r["violations"][:4])))
            print(("BUNDLE_OK " if not bad else "BUNDLE_FAIL ") + str(len(results) - len(bad)) + "/" + str(len(results)))
        sys.exit(0 if not bad else 1)
    files = list(args.files)
    if args.dir:
        files += sorted(str(p) for p in Path(args.dir).glob("*.json"))
    if not files:
        print("用法: check_reuse.py <reuse.json...> [--triage-dir DIR] | --dir DIR | --bundle cases.json", file=sys.stderr)
        sys.exit(2)
    results = []
    for f in files:
        try:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
        except Exception as e:
            results.append({"file": f, "valid": False, "violations": [f"JSON 读取失败: {e}"]})
            continue
        triage = None
        if args.triage_dir:
            tp = Path(args.triage_dir) / (str(d.get("idx", Path(f).stem)) + ".json")
            if tp.exists():
                try:
                    triage = json.loads(tp.read_text(encoding="utf-8"))
                except Exception as e:
                    triage = {"__error__": str(e)}
        errs = validate_reuse(d, triage)
        results.append({"file": f, "idx": d.get("idx"), "valid": not errs, "violations": errs})
    bad = [r for r in results if not r["valid"]]
    out = {"files": len(results), "valid": len(results) - len(bad), "invalid": len(bad), "results": results}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        for r in results:
            print(("PASS " if r["valid"] else "FAIL ") + str(r.get("idx", r["file"])) + ("" if r["valid"] else " :: " + "; ".join(r["violations"][:4])))
        print(("REUSE_CHECK_OK " if not bad else "REUSE_CHECK_FAIL ") + str(len(results) - len(bad)) + "/" + str(len(results)))
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()

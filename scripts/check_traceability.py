#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_traceability.py — claim → evidence → URL → 访问状态 → quote 溯源评估器（确定性）

用法：
  python3 check_traceability.py <claims.json | -> [--json] [--strict-warnings]

输入 JSON（对象或数组）：
  {"claims": [
    {"claim_id": "C01", "verdict": "SUPPORTED",
     "evidence": [
       {"evidence_id": "C01-E1", "url": "https://example.org/a",
        "accessed": true, "access_status": "ok", "quote": "原文片段"}
     ]}
  ]}
  兼容字段：url 可用 url_or_identifier；accessed 缺省时由 access_status 推导：
    ok -> 已访问；throttled/access_blocked/not_found/source_down/mismatch/login/shell/failed -> 未访问；
    其他/缺失 -> unknown（不得当作已访问）。
  verdict：SUPPORTED / REFUTED / MISLEADING 为**决定性裁定**；其他（UNASSESSED/INSUFFICIENT/...）为非决定性。

口径（红线 / 警告）：
  - 硬违规（退出码 1）：
      1) 决定性裁定没有任何「本次访问成功 URL + 非空且非 UNKNOWN 的 quote」证据；
      2) 重复 claim_id；3) claims 为空或结构非法；4) claim 无 ID。
  - 警告（默认不影响退出码；--strict-warnings 时退出码 1）：
      非决定性 claim 无证据、证据 URL 未访问成功/缺访问状态、quote 缺失/UNKNOWN、
      同一 claim 内重复证据 URL、claim 无证据。
  - 只做确定性评估，不判断证据是否真的支持结论（语义判断由 LLM/人工完成）。
输出：汇总指标 + hard_violations / warnings / per_claim（--json 输出机器可读）。
"""
import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DECISIVE = {"SUPPORTED", "REFUTED", "MISLEADING"}
TRUE_ACCESS = {"ok", "success", "accessed", "active"}
FALSE_ACCESS = {
    "failed", "throttled", "access_blocked", "not_found", "source_down",
    "mismatch", "login", "shell", "unknown_error",
}


def is_url(value) -> bool:
    return isinstance(value, str) and value.strip().lower().startswith(("http://", "https://"))


def quote_ok(ev: dict) -> bool:
    q = ev.get("quote")
    return isinstance(q, str) and bool(q.strip()) and q.strip().upper() != "UNKNOWN"


def access_state(ev: dict) -> str:
    """返回 ok / failed / unknown。显式 accessed 布尔优先于 access_status 缺失，但不覆盖明确失败状态。"""
    status = str(ev.get("access_status") or ev.get("source_status") or "").strip().lower()
    if status in TRUE_ACCESS:
        return "ok"
    if status in FALSE_ACCESS:
        return "failed"
    if isinstance(ev.get("accessed"), bool):
        return "ok" if ev["accessed"] else "failed"
    return "unknown"


def evaluate(data) -> dict:
    hard, warnings, per_claim = [], [], []
    claims = data.get("claims") if isinstance(data, dict) else data
    if not isinstance(claims, list) or len(claims) == 0:
        hard.append({"claim_id": None, "reason": "claims_empty_or_invalid"})
        return {
            "ok": False, "claims_total": 0, "claims_with_evidence": 0,
            "traceable_claims": 0, "traceable_rate": None,
            "decisive_verdicts": 0, "decisive_traceable": 0,
            "evidence_items": 0, "evidence_accessed_ok": 0,
            "evidence_access_failed": 0, "evidence_access_unknown": 0,
            "hard_violation_count": len(hard), "warning_count": 0,
            "hard_violations": hard, "warnings": warnings, "per_claim": per_claim,
        }

    counts = {
        "claims_total": len(claims), "claims_with_evidence": 0,
        "traceable_claims": 0, "decisive_verdicts": 0, "decisive_traceable": 0,
        "evidence_items": 0, "evidence_accessed_ok": 0,
        "evidence_access_failed": 0, "evidence_access_unknown": 0,
    }
    seen_ids = set()
    for i, c in enumerate(claims):
        if not isinstance(c, dict):
            hard.append({"claim_id": f"#{i}", "reason": "claim_not_object"})
            continue
        cid = str(c.get("claim_id") or c.get("id") or "").strip()
        if not cid:
            cid = f"#{i}"
            hard.append({"claim_id": cid, "reason": "missing_claim_id"})
        elif cid in seen_ids:
            hard.append({"claim_id": cid, "reason": "duplicate_claim_id"})
        seen_ids.add(cid)
        verdict = str(c.get("verdict") or c.get("final_verdict") or "").strip().upper()
        decisive = verdict in DECISIVE
        evidence = c.get("evidence")
        if evidence is None:
            evidence = c.get("evidence_pack") or []
        if not isinstance(evidence, list):
            hard.append({"claim_id": cid, "reason": "evidence_not_array"})
            evidence = []
        if evidence:
            counts["claims_with_evidence"] += 1
        traceable = False
        url_seen = set()
        c_warn = []
        for j, ev in enumerate(evidence):
            counts["evidence_items"] += 1
            if not isinstance(ev, dict):
                warnings.append({"claim_id": cid, "reason": "evidence_not_object", "index": j})
                continue
            url = ev.get("url") or ev.get("url_or_identifier") or ""
            if not is_url(url):
                c_warn.append("evidence_not_http_url")
                continue
            if url in url_seen:
                c_warn.append("duplicate_evidence_url")
                warnings.append({"claim_id": cid, "reason": "duplicate_evidence_url", "url": url})
            url_seen.add(url)
            st = access_state(ev)
            if st == "ok":
                counts["evidence_accessed_ok"] += 1
            elif st == "failed":
                counts["evidence_access_failed"] += 1
                c_warn.append("evidence_access_failed")
                warnings.append({"claim_id": cid, "reason": "evidence_access_failed", "url": url})
            else:
                counts["evidence_access_unknown"] += 1
                c_warn.append("evidence_access_unknown")
                warnings.append({"claim_id": cid, "reason": "evidence_access_unknown", "url": url})
            q_ok = quote_ok(ev)
            if not q_ok:
                c_warn.append("quote_missing_or_unknown")
                warnings.append({"claim_id": cid, "reason": "quote_missing_or_unknown", "url": url})
            if st == "ok" and q_ok:
                traceable = True

        if traceable:
            counts["traceable_claims"] += 1
        if decisive:
            counts["decisive_verdicts"] += 1
            if traceable:
                counts["decisive_traceable"] += 1
            else:
                hard.append({
                    "claim_id": cid, "verdict": verdict,
                    "reason": "decisive_verdict_without_accessed_url_and_quote",
                })
        elif not evidence:
            c_warn.append("no_evidence")
            warnings.append({"claim_id": cid, "reason": "no_evidence", "verdict": verdict or "UNSPECIFIED"})
        per_claim.append({
            "claim_id": cid, "verdict": verdict, "decisive": decisive,
            "evidence_count": len(evidence), "traceable": traceable,
            "issues": sorted(set(c_warn)),
        })

    counts["traceable_rate"] = round(counts["traceable_claims"] / counts["claims_total"] * 100, 2) if counts["claims_total"] else None
    return {
        "ok": len(hard) == 0,
        **counts,
        "hard_violation_count": len(hard),
        "warning_count": len(warnings),
        "hard_violations": hard,
        "warnings": warnings,
        "per_claim": per_claim,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="twitter-longform-dd 溯源评估器")
    ap.add_argument("claims_json", help='claims JSON 文件路径，或 "-" 读 stdin')
    ap.add_argument("--json", action="store_true", help="机器可读 JSON 输出")
    ap.add_argument("--strict-warnings", action="store_true", help="存在 warning 也退出码 1")
    args = ap.parse_args()

    text = sys.stdin.read() if args.claims_json == "-" else Path(args.claims_json).read_text(encoding="utf-8")
    data = json.loads(text)
    result = evaluate(data)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"traceability: {'OK' if result['ok'] else 'VIOLATION'} | claims {result['traceable_claims']}/{result['claims_total']} traceable"
              f" ({result['traceable_rate'] if result['traceable_rate'] is not None else '-'}%) | decisive {result['decisive_traceable']}/{result['decisive_verdicts']}"
              f" | evidence accessed ok {result['evidence_accessed_ok']} / failed {result['evidence_access_failed']} / unknown {result['evidence_access_unknown']}"
              f" | hard={result['hard_violation_count']} warnings={result['warning_count']}")
        for v in result["hard_violations"]:
            print(f"  HARD {v.get('claim_id')}: {v.get('reason')}")
    if not result["ok"] or (args.strict_warnings and result["warning_count"] > 0):
        sys.exit(1)


if __name__ == "__main__":
    main()

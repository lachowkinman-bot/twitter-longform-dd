#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dd_eval.py — twitter-longform-dd 回测/评估打分器（iteration-rules.md T2/T3 的标准指标计算）

输入 JSON（文件路径或 stdin），两种形态均可：
  [{"id":"C1","expected":"绿","actual":"绿","evidence_urls":["https://..."]}, ...]
  {"claims":[ ...同上... ]}

字段约定：
  expected/actual ∈ 绿 | 黄 | 红 | 不计   （"不计" = 观点/玩梗等反例边界声明，不应被打分）
  evidence_urls = 实际访问过的证据 URL 列表

口径（与 assets/backtest-record.md 一致）：
  命中率   = actual == expected 的声明占比，分母为可计声明数（expected != "不计"），
            避免观点/玩梗占比高时命中率上限被压低而永远达不到基线（基线 ≥90%）
  误报率   = expected=="不计" 却被打分的声明占比（基线 ≤5%）
  漏报率   = actual=="绿" 而 expected∈{黄,红} 的声明占比（基线 ≤10%）
  溯源完整率 = actual∈{绿,红} 的声明中带 ≥1 个证据 URL 的占比（红线 100%）
  分级偏差 = actual 与 expected 均非"不计"但不相等、且非漏报（如黄判红），单独列出

用法：
  python dd_eval.py claims.json [--strict-urls]
  cat claims.json | python dd_eval.py -
退出码：全部达标 0；任一指标越界 1（供 CI / evals harness 判定，不只看文本）。
"""
import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = {"hit": 90.0, "fp": 5.0, "miss": 10.0, "trace": 100.0}


def load(path: str):
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    data = json.loads(text)
    claims = data["claims"] if isinstance(data, dict) else data
    if not isinstance(claims, list):
        raise SystemExit("JSON 结构错误：需要 claims 数组")
    return claims


def main() -> None:
    ap = argparse.ArgumentParser(description="twitter-longform-dd 回测打分器")
    ap.add_argument("claims_json", help='声明 JSON 文件路径，或 "-" 读 stdin')
    ap.add_argument("--strict-urls", action="store_true", help="黄级结论也必须带证据 URL")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出指标、明细与是否全部达标（供 CI/evals 自动化读取）")
    args = ap.parse_args()

    claims = load(args.claims_json)
    total = len(claims)
    if total == 0:
        raise SystemExit("没有声明，无法评估")

    hits = fp = miss = 0
    graded_fact = 0
    trace_ok = trace_need = 0
    deviants = []
    miss_items, fp_items = [], []

    for c in claims:
        exp = str(c.get("expected", "")).strip()
        act = str(c.get("actual", "")).strip()
        urls = c.get("evidence_urls") or []
        cid = str(c.get("id", "?"))

        if exp == "不计":
            if act != "不计":
                fp += 1
                fp_items.append(cid)
        else:
            if act == exp:
                hits += 1
            elif act == "绿" and exp in ("黄", "红"):
                miss += 1
                miss_items.append(cid)
            elif act in ("绿", "红") and exp in ("黄", "红"):
                deviants.append(f"{cid}: 预期{exp} 实际{act}")
            elif act == "不计":
                fp += 1
                fp_items.append(cid)
            if act in ("绿", "红"):
                graded_fact += 1
                trace_need += 1
                if urls:
                    trace_ok += 1
            elif args.strict_urls and act == "黄":
                trace_need += 1
                if urls:
                    trace_ok += 1

    graded_total = sum(1 for c in claims if str(c.get("expected", "")).strip() != "不计")
    hit_rate = (hits / graded_total * 100) if graded_total else 100.0
    fp_rate = fp / total * 100
    miss_rate = miss / total * 100
    trace_rate = (trace_ok / trace_need * 100) if trace_need else 100.0

    rows = [
        ("核查命中率", hit_rate, f"{hits}/{graded_total}", f"≥{BASE['hit']:.0f}%", hit_rate >= BASE["hit"]),
        ("误报率", fp_rate, f"{fp}/{total}", f"≤{BASE['fp']:.0f}%", fp_rate <= BASE["fp"]),
        ("漏报率", miss_rate, f"{miss}/{total}", f"≤{BASE['miss']:.0f}%", miss_rate <= BASE["miss"]),
        ("溯源完整率", trace_rate, f"{trace_ok}/{trace_need}", "=100%", trace_rate >= BASE["trace"]),
    ]

    all_ok = all(row[4] for row in rows)
    metrics = {
        "total": total,
        "graded_total": graded_total,
        "hit_rate": round(hit_rate, 2),
        "false_positive_rate": round(fp_rate, 2),
        "miss_rate": round(miss_rate, 2),
        "trace_completeness_rate": round(trace_rate, 2),
        "hits": hits,
        "false_positives": fp,
        "misses": miss,
        "trace_ok": trace_ok,
        "trace_need": trace_need,
        "deviants": deviants,
        "false_positive_items": fp_items,
        "miss_items": miss_items,
        "all_ok": all_ok,
    }
    if args.json:
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
    else:
        print(f"总声明数：{total}")
        print(f"{'指标':<8}\t{'本次':>8}\t{'基线':>8}\t{'判定':>4}\t{'明细'}")
        for name, val, detail, base_txt, ok in rows:
            ok_txt = "达标" if ok else "❌ 越界"
            print(f"{name:<8}\t{val:>7.1f}%\t{base_txt:>8}\t{ok_txt:>4}\t{detail}")

        if deviants:
            print("\n分级偏差（非漏报/误报口径，计入命中率失分）：")
            for d in deviants:
                print(f"  - {d}")
        if fp_items:
            print(f"\n误报明细：{', '.join(fp_items)}")
        if miss_items:
            print(f"\n漏报明细：{', '.join(miss_items)}")

        print("\n结论：" + ("全部达标（单次观察；『连续 2 次』规则见 iteration-rules.md §二）" if all_ok
                          else "存在越界（单次观察 → 记录；连续 2 次同侧才触发 T2/T3 修订；"
                               "若因未覆盖异常模式导致，按 T1 立即走变更流程）"))
    sys.exit(0 if all_ok else 1)

if __name__ == "__main__":
    main()

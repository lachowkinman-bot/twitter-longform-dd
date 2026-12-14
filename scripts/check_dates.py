#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_dates.py — 时间线三时点机械比对（validation-rules.md §三「时间线」行的确定性执行）

把 LLM 从日期算术里解放出来：本脚本只做日期计算与状态判定，语义解读（如"是否故意包装紧迫感"）仍由 LLM 完成。

输入（全部 YYYY-MM-DD）：
  --event    事件开始/发生日（可选）
  --deadline 事件截止日（可选；申报窗口、活动结束等）
  --publish  推文发布日（必需）
  --material 引用材料的日期（可选；通知落款/快照日期）

输出 JSON：
  {
    "checks": {
      "ordering_ok":            时序是否倒挂（material/publish 之后存在的材料 → false，对应规则"红"）,
      "days_publish_vs_event":  发布日距事件开始日的天数（负=发布早于事件）,
      "days_publish_vs_deadline": 发布日距截止日的天数（正=发布时已截止 N 天）,
      "staleness":              "expired"（发布时已过截止日）| "current" | "unknown"（未给 deadline）
    },
    "flags":                [超期/倒挂等触发项的文字说明列表，与 verdict_suggestion 一致],
    "verdict_suggestion": "绿（时间线自洽）| 黄（时效失真：...）| 红（时序倒挂：...）"
  }
判定映射（与 validation-rules §三 一致）：
  时序倒挂 → 红；发布时已过截止日 → 黄（时效失真，旧闻新发）；否则 → 绿/黄由 LLM 结合单源与日期含糊情况终裁。

用法：
  python check_dates.py --publish 2026-11-08 --event 2026-08-11 --deadline 2026-09-09 --material 2026-08-11
"""
import argparse
import json
import sys
from datetime import date

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def parse(s: str | None) -> date | None:
    if not s:
        return None
    return date.fromisoformat(s.strip())


def days(a: date, b: date) -> int:
    return (a - b).days


def main() -> None:
    ap = argparse.ArgumentParser(description="三时点机械比对")
    ap.add_argument("--publish", required=True, help="推文发布日 YYYY-MM-DD")
    ap.add_argument("--event", help="事件开始/发生日")
    ap.add_argument("--deadline", help="事件截止日")
    ap.add_argument("--material", help="引用材料日期（通知落款/快照日期）")
    args = ap.parse_args()

    publish = parse(args.publish)
    event = parse(args.event)
    deadline = parse(args.deadline)
    material = parse(args.material)
    if publish is None:
        raise SystemExit("publish 必需且格式为 YYYY-MM-DD")

    checks: dict = {"ordering_ok": True}
    flags: list[str] = []

    if material is not None and material > publish:
        checks["ordering_ok"] = False
        flags.append(f"红（时序倒挂：引用材料日期 {material} 晚于发布日 {publish}——引用了发布时尚不存在的材料）")

    if event is not None:
        checks["days_publish_vs_event"] = days(publish, event)

    if deadline is not None:
        d = days(publish, deadline)
        checks["days_publish_vs_deadline"] = d
        if d > 0:
            checks["staleness"] = "expired"
            flags.append(f"黄（时效失真：发布日 {publish} 已晚于截止日 {deadline} 共 {d} 天——旧闻新发/包装紧迫感）")
        else:
            checks["staleness"] = "current"
    else:
        checks["staleness"] = "unknown"

    if not flags:
        verdict = "绿（时间线自洽：三时点顺序正常且事件未过期；单源/日期含糊情况由 LLM 终裁）"
    else:
        rank = {"红": 2, "黄": 1}
        worst = max(flags, key=lambda f: rank.get(f[:2], 0))
        verdict = worst

    print(json.dumps({"checks": checks, "flags": flags, "verdict_suggestion": verdict},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

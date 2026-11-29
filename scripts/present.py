#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""present.py — 把上游脚本的 JSON 输出压缩成适合 LLM/用户阅读的紧凑摘要

目的：避免把完整 JSON 塞进上下文。只保留结论字段，丢弃原始数据。

当前支持：
  present.py probe <probe输出JSON文件或->   → 覆盖度档位 + 缺失项 + 降级路径（报告头直接引用）

用法：
  python probe.py --no-cache | python present.py probe -
  python present.py probe probe-result.json
"""
import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load(path: str):
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    return json.loads(text)


def present_probe(data: dict) -> str:
    lines = []
    tier = data.get("tier_hint", "A/B（由代理结合工具面判定）")
    blocking = data.get("blocking") or []
    lines.append(f"覆盖度档位提示：{tier}")
    if blocking:
        lines.append("⛔ 阻止项：")
        lines += [f"  - {b}" for b in blocking]
    missing_opt = data.get("missing_optional") or []
    if missing_opt:
        lines.append(f"缺失可选依赖（已自动降级）：{', '.join(missing_opt)}")
    else:
        lines.append("可选依赖：齐备")
    deg = data.get("degraded_paths") or []
    if deg:
        lines.append("降级路径：")
        lines += [f"  - {d}" for d in deg]
    else:
        lines.append("降级路径：无")
    lines.append("（本摘要丢弃 available 明细；需要逐项布尔值时直接读上游 JSON）")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="上游 JSON → 紧凑摘要")
    ap.add_argument("kind", choices=["probe"], help="上游脚本类型")
    ap.add_argument("source", help="JSON 文件路径或 '-'（stdin）")
    args = ap.parse_args()

    data = load(args.source)
    if args.kind == "probe":
        print(present_probe(data))


if __name__ == "__main__":
    main()

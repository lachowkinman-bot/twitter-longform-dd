#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract_claims.py — 推文文本的机械预提取（第 1 步「声明拆解」的脚本化辅助）

把确定性的机械提取（URL、数字、日期）从 LLM 移入脚本：LLM 拿到结构化清单后，
只做语义归类与原子化拆分，不再手抄数字/手点链接清单。

输入：文件路径或 "-"（stdin），UTF-8 文本（推文正文/剪藏）。
输出 JSON：
  {
    "urls":    ["https://..."],                  # 原文内全部链接（去重、保序）
    "numbers": [{"value": "69,563", "context": "一共资助 69,563 项"}],  # 含千分位/百分数的数字及其上下文
    "dates":   ["2026-08-26", "2026年8月26日"],   # 常见日期写法
    "handle_like": ["@xxx"]                      # @提及（账号矩阵线索）
  }
注意：输出只是"候选清单"——数字是否构成事实声明、日期属于哪个时点，由 LLM 判定；
本脚本不做任何语义判断。

用法：
  python extract_claims.py --file tweet.txt
  cat tweet.txt | python extract_claims.py -
"""
import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

URL_RE = re.compile(r"https?://[^\s）)\"'》>\]]+")
# 注意：边界用 ASCII 字符类而非 \w——Python 的 \w 把中文算作 word 字符，
# 会导致「资助69,563」这类紧邻中文的数字全部漏匹配。
NUM_RE = re.compile(r"(?<![A-Za-z0-9_.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?%?|\d+(?:\.\d+)?%)(?![A-Za-z0-9_.])")
DATE_RE = re.compile(r"(\d{4}-\d{1,2}-\d{1,2}|\d{4}年\d{1,2}月\d{1,2}日)")
HANDLE_RE = re.compile(r"(?<![A-Za-z0-9_])@[A-Za-z0-9_]{2,15}")


def context_of(text: str, m: re.Match, width: int = 24) -> str:
    s = max(0, m.start() - width)
    e = min(len(text), m.end() + width)
    return text[s:e].replace("\n", " ").strip()


def main() -> None:
    ap = argparse.ArgumentParser(description="推文文本机械预提取（URL/数字/日期/@提及）")
    ap.add_argument("--file", help="UTF-8 文本文件路径；省略则用位置参数 '-' 表示 stdin")
    ap.add_argument("stdin_flag", nargs="?", default=None, help="'-' 表示读 stdin")
    args = ap.parse_args()

    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    elif args.stdin_flag == "-":
        text = sys.stdin.read()
    else:
        raise SystemExit("用法：python extract_claims.py --file <path>  或  cat x.txt | python extract_claims.py -")

    urls = list(dict.fromkeys(URL_RE.findall(text)))
    numbers = [{"value": m.group(1), "context": context_of(text, m)} for m in NUM_RE.finditer(text)]
    dates = list(dict.fromkeys(DATE_RE.findall(text)))
    handles = list(dict.fromkeys(h.rstrip(".。,，") for h in HANDLE_RE.findall(text)))

    print(json.dumps({"urls": urls, "numbers": numbers, "dates": dates, "handle_like": handles},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

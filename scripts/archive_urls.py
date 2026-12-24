#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""archive_urls.py — 为目标链接生成公开 Archive 快照查询 URL（validation-rules.md 证据源第 3 项）

推文里的链接会删改、会 404；「发布时是什么样」只能靠公开快照回答。
本脚本不抓取网页，只生成应逐个访问的查询 URL（访问与取证由执行者完成）。
合规提示：仅查询公开归档（web.archive.org）且遵守其访问条款与频率限制；
不查询/不尝试恢复被删除、登录墙后或付费墙后的内容。

用法：
  python archive_urls.py <url> [url2 ...]
  cat links.txt | python archive_urls.py -
"""
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def urls_for(target: str) -> list[str]:
    target = target.strip()
    if not target or target.startswith("#"):
        return []
    if not target.lower().startswith(("http://", "https://")):
        target = "https://" + target
    return [
        f"https://web.archive.org/web/2/{target}",      # 最近一次公开快照
        f"https://web.archive.org/web/*/{target}",      # 公开快照时间线（看改动史）
    ]


def main() -> None:
    args = sys.argv[1:]
    targets = sys.stdin.read().split() if args == ["-"] else args
    if not targets:
        raise SystemExit(__doc__)
    for t in targets:
        generated = urls_for(t)
        if not generated:
            continue
        print(f"◆ {t}")
        for u in generated:
            print(f"  {u}")
        print("  访问要点：快照日期 vs 推文发布日期；内容是否被改动；404 但有快照 = 链接已失效，以快照内容取证。")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_duplicates.py — 重复/旧文新发/实质更新检查（确定性辅助）

用法：
  python3 check_duplicates.py file1.md [file2.md ...] [--json]
  python3 check_duplicates.py --dir <clippings目录> [--json]

输出：重复对（exact_duplicate / duplicate_copy / old_article_republished / update_review /
near_duplicate_review），附相似度、元数据变化、是否含实质新增；distinct 不输出。

判定口径（与全盘复盘验收标准一致）：
  - 原始或规范化正文 SHA-256 相同：
      元数据(source/published/author)变更 -> old_article_republished（旧文章新发布）
      否则 -> exact_duplicate（重复剪藏）
  - 5-字符 shingle Jaccard >= 0.98：
      新增数字/URL/标题数变化/长度变化>10% -> update_review（疑似实质更新，不跳过）
      元数据(source/published/author)变更 -> old_article_republished（旧文章新发布）
      否则 -> duplicate_copy（重复剪藏副本）
  - 0.85 <= Jaccard < 0.98 -> near_duplicate_review（待复核，不自动跳过）
  - < 0.85 -> distinct（不输出）

说明：脚本只做初筛，不做最终裁定；同一正文的多个账号/链接不是独立来源；
只有新增事实才按 update 处理；不修改任何输入文件。
"""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def parse_frontmatter(text: str):
    m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n?", text)
    if not m:
        return {}, text
    raw = m.group(1)
    body = text[m.end():]
    fields = {}
    for line in raw.splitlines():
        kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if kv:
            fields[kv.group(1)] = kv.group(2).strip().strip('"')
    return fields, body


def normalize_body(body: str) -> str:
    s = body or ""
    s = re.sub(r"<!--[\s\S]*?-->", " ", s)
    s = re.sub(r"!\[\[[^\]]*\]\]", " ", s)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    s = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"https?://[^\s)]+", " ", s, flags=re.I)
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"[^\w]+", "", s, flags=re.UNICODE)
    return s.replace("_", "")


def load_doc(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    fields, body = parse_frontmatter(text)
    title = str(fields.get("title") or path.stem)
    source = str(fields.get("source") or "").strip()
    author = str(fields.get("author") or "").strip()
    published = str(fields.get("published") or fields.get("date") or "").strip()
    norm = normalize_body(body)
    return {
        "path": str(path),
        "name": path.name,
        "title": title,
        "source": source,
        "author": author,
        "published": published,
        "body": body,
        "norm": norm,
        "norm_hash": hashlib.sha256(norm.encode("utf-8")).hexdigest(),
        "raw_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "shingles": {norm[i:i + 5] for i in range(max(0, len(norm) - 4))} if norm else set(),
    }


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def numbers(body: str):
    return set(re.findall(r"\d+(?:[.,]\d+)*(?:%|万|亿|千|百)?", body or ""))


def urls(body: str):
    return set(re.findall(r"https?://[^\s)\]>]+", body or ""))


def heading_count(body: str) -> int:
    return sum(1 for ln in (body or "").splitlines() if re.match(r"^\s*#{1,6}\s+", ln))


def substantive_delta(a, b):
    reasons = []
    new_numbers = sorted(numbers(b["body"]) - numbers(a["body"]))
    new_urls = sorted(urls(b["body"]) - urls(a["body"]))
    if new_numbers:
        reasons.append("新增数字 " + ",".join(new_numbers[:5]))
    if new_urls:
        reasons.append("新增 URL " + ",".join(new_urls[:3]))
    if heading_count(a["body"]) != heading_count(b["body"]):
        reasons.append(f"标题数 {heading_count(a['body'])}→{heading_count(b['body'])}")
    la, lb = len(a["norm"]), len(b["norm"])
    ratio = (lb / la) if la else 1.0
    if abs(1 - ratio) > 0.10:
        reasons.append(f"长度比 {ratio:.2f}")
    return (len(reasons) > 0), reasons


def meta_delta(a, b):
    d = {}
    for k in ("source", "published", "author", "title"):
        if a[k] != b[k]:
            d[k] = [a[k], b[k]]
    return d


def classify_pair(a, b):
    sim = jaccard(a["shingles"], b["shingles"])
    meta = meta_delta(a, b)
    meta_core = any(k in meta for k in ("source", "published", "author"))
    sub, reasons = substantive_delta(a, b)
    if a["raw_hash"] == b["raw_hash"] or a["norm_hash"] == b["norm_hash"]:
        if meta_core:
            kind, label, skip = "old_article_republished", "旧文章新发布", True
        else:
            kind, label, skip = "exact_duplicate", "重复剪藏", True
    elif sim >= 0.98:
        if sub:
            kind, label, skip = "update_review", "疑似实质更新（不跳过）", False
        elif meta_core:
            kind, label, skip = "old_article_republished", "旧文章新发布", True
        else:
            kind, label, skip = "duplicate_copy", "重复剪藏（高相似副本）", True
    elif sim >= 0.85:
        kind = "near_duplicate_review"
        label = "疑似重复且含更新（待复核）" if sub else "疑似重复（待复核）"
        skip = False
    else:
        kind, label, skip = "distinct", "不同内容", False
    return {
        "similarity": round(sim, 4),
        "kind": kind,
        "label": label,
        "skip": skip,
        "meta_delta": meta,
        "substantive": sub,
        "substantive_reasons": reasons,
        "attribution_changed": bool("author" in meta),
    }


def main():
    ap = argparse.ArgumentParser(description="重复/旧文新发/实质更新检查")
    ap.add_argument("files", nargs="*", help="待比较的 md/文本文件")
    ap.add_argument("--dir", help="目录（读取其下 *.md）")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    args = ap.parse_args()
    paths = [Path(x) for x in args.files]
    if args.dir:
        paths.extend(sorted(Path(args.dir).glob("*.md")))
    paths = list(dict.fromkeys(paths))
    if len(paths) < 2:
        raise SystemExit("至少需要 2 个文件（或 --dir 含多个 .md）")
    docs = [load_doc(p) for p in paths]
    pairs = []
    for i in range(len(docs)):
        for j in range(i + 1, len(docs)):
            r = classify_pair(docs[i], docs[j])
            if r["kind"] == "distinct":
                continue
            pairs.append({
                "a": docs[i]["path"], "b": docs[j]["path"],
                **r,
                "a_title": docs[i]["title"], "b_title": docs[j]["title"],
            })
    result = {
        "files": len(docs),
        "pairs": pairs,
        "summary": {
            "exact_duplicate": sum(1 for p in pairs if p["kind"] == "exact_duplicate"),
            "duplicate_copy": sum(1 for p in pairs if p["kind"] == "duplicate_copy"),
            "old_article_republished": sum(1 for p in pairs if p["kind"] == "old_article_republished"),
            "update_review": sum(1 for p in pairs if p["kind"] == "update_review"),
            "near_duplicate_review": sum(1 for p in pairs if p["kind"] == "near_duplicate_review"),
        },
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"文件数：{len(docs)}；命中重复/相近对：{len(pairs)}")
        for p in pairs:
            print(f"[{p['kind']}] {p['label']} sim={p['similarity']} skip={p['skip']}")
            print(f"  A: {p['a']}")
            print(f"  B: {p['b']}")
            if p["substantive_reasons"]:
                print("  差异: " + "; ".join(p["substantive_reasons"]))
            if p["meta_delta"]:
                print("  元数据变化: " + json.dumps(p["meta_delta"], ensure_ascii=False))
        print("汇总：" + json.dumps(result["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()

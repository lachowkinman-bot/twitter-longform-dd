#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""audit_inventory.py — 语料盘点与覆盖口径体检（确定性、只读）

用法：
  python3 audit_inventory.py --vault <库根> [--report-subdir 尽调报告] [--report-prefix "尽调报告 ｜ "] [--tag clippings] [--json]
  python3 audit_inventory.py --vault <库根> --remaining <remaining.tsv> --reuse-dir <reuse/reuse> \
      [--duplicate-ledger <duplicate-ledger.json>] [--deferred 2] [--json]

作用：
1) 根目录 .md 全量分类：报告文件（前缀匹配）/ 带 clippings 标签剪藏 / 无标签文件；
   无标签文件按正文有效字符数分为 substantive（≥ --substantive-chars）与 stub（空/仅链接/过短）。
   避免只数 clippings 而漏掉根目录里未纳管、无标签的实质文章。
2) 可选对账：
   - remaining.tsv：queue_rows / done / not_done / pending_clippings（未完成、存在且带 tag）；
   - reuse 目录：复用卡文档数、队列内/外、队列行无复用卡及分类
     （duplicate_member / deferred / non_clipping / missing_note / unexplained）；
   - pending_clippings 中 actionable、covered、missing_actionable 与 warnings。
3) 只读：不修改任何文件；不替代项目级例外表；warnings 必须逐条回应。

口径提醒：回答「只新增 N 篇」「全部完成」前先跑本脚本 + 去重扫描：
  - 新增 = 文件增量 − 重复副本（逐份说明去向）；唯一新增入队后须二次扫描确认 newUnique=0；
  - 完成必须说清产物类型（v1 尽调报告 vs v2 复用卡）、分母、缺口与例外；
  - 无标签实质文章不在 clippings 语料内，必须单列披露或请用户决定是否纳入。
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def split_frontmatter(text: str):
    m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n?", text)
    if not m:
        return None, text or ""
    return m.group(1), text[m.end():]


def has_tag(text: str, tag: str) -> bool:
    fm, _ = split_frontmatter(text or "")
    if fm is None:
        return False
    m = re.search(r"^tags:\s*(.*)$", fm, re.M)
    if not m:
        return False
    inline = m.group(1).strip()
    if inline:
        return bool(re.search(r"(?<![\w-])" + re.escape(tag) + r"(?![\w-])", inline))
    for line in fm[m.end():].splitlines():
        if re.match(r"^\s*-\s+", line):
            val = re.sub(r"^\s*-\s+", "", line).strip().strip("\"'")
            if val == tag:
                return True
        elif line.strip() == "":
            continue
        else:
            break
    return False


def effective_chars(body: str) -> int:
    s = body or ""
    s = re.sub(r"https?://[^\s)\]>]+", "", s, flags=re.I)
    s = re.sub(r"[!\[\]()#>*`~_\-|]", "", s)
    return len(re.sub(r"\s+", "", s))


def key_of(p: str) -> str:
    return os.path.normcase(os.path.abspath(str(p)))


def main():
    ap = argparse.ArgumentParser(description="语料盘点与覆盖口径体检（只读）")
    ap.add_argument("--vault", required=True, help="库根目录（X 剪藏根目录）")
    ap.add_argument("--report-subdir", default="尽调报告", help="报告子目录名（默认 尽调报告）")
    ap.add_argument("--report-prefix", default="尽调报告 ｜ ", help="报告文件名前缀（默认 尽调报告 ｜ ）")
    ap.add_argument("--tag", default="clippings", help="剪藏标签（默认 clippings）")
    ap.add_argument("--substantive-chars", type=int, default=200, help="无标签文件正文有效字符 ≥ 该值视为 substantive（默认 200）")
    ap.add_argument("--remaining", help="remaining.tsv（可选，用于队列/完成度对账）")
    ap.add_argument("--reuse-dir", help="复用卡目录（reuse/reuse，可选）")
    ap.add_argument("--duplicate-ledger", help="duplicate-ledger.json（可选，用于区分重复成员）")
    ap.add_argument("--deferred", default="", help="已知暂缓 idx，逗号分隔（如 2）")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    args = ap.parse_args()

    vault = Path(args.vault)
    if not vault.is_dir():
        raise SystemExit(f"vault 不存在：{vault}")

    summary = {
        "vault": str(vault),
        "root_md_total": 0,
        "root_reports": 0,
        "subdir_reports": 0,
        "reports_total": 0,
        "root_article_md": 0,
        "clippings_tagged": 0,
        "untagged_total": 0,
        "untagged_substantive": 0,
        "untagged_stub": 0,
    }
    untagged_substantive = []
    untagged_stub = []

    for p in sorted(vault.glob("*.md")):
        text = p.read_text(encoding="utf-8", errors="replace")
        summary["root_md_total"] += 1
        if p.name.startswith(args.report_prefix):
            summary["root_reports"] += 1
            continue
        summary["root_article_md"] += 1
        if has_tag(text, args.tag):
            summary["clippings_tagged"] += 1
            continue
        _, body = split_frontmatter(text)
        ec = effective_chars(body)
        summary["untagged_total"] += 1
        if ec >= args.substantive_chars:
            summary["untagged_substantive"] += 1
            untagged_substantive.append({"name": p.name, "size": p.stat().st_size, "effective_chars": ec})
        else:
            summary["untagged_stub"] += 1
            untagged_stub.append({"name": p.name, "size": p.stat().st_size, "effective_chars": ec})

    report_sub = vault / args.report_subdir
    if report_sub.is_dir():
        summary["subdir_reports"] = sum(1 for p in report_sub.glob("*.md") if p.name.startswith(args.report_prefix))
    summary["reports_total"] = summary["root_reports"] + summary["subdir_reports"]

    result = {
        "schema": "inventory-audit-v1",
        "summary": summary,
        "untagged_substantive": untagged_substantive,
        "untagged_stub": untagged_stub,
    }
    warnings = []
    if untagged_substantive:
        warnings.append(f"发现 {len(untagged_substantive)} 个无 {args.tag} 标签的实质 .md（不在剪藏语料/覆盖范围内）：须单列披露或请用户决定是否纳入")
    if untagged_stub:
        warnings.append(f"发现 {len(untagged_stub)} 个无标签空壳/仅链接 .md（不计入实质文章；如已被队列当作历史非剪藏行须说明）")

    # ---- optional: remaining.tsv + reuse dir + duplicate ledger ----
    reuse_idx = None
    reuse_docs = None
    if args.reuse_dir:
        rdir = Path(args.reuse_dir)
        reuse_idx = set()
        if rdir.is_dir():
            for f in sorted(rdir.glob("*.json")):
                try:
                    j = json.loads(f.read_text(encoding="utf-8"))
                    idx = str(j.get("idx") if j.get("idx") is not None else f.stem)
                except Exception:
                    idx = f.stem
                reuse_idx.add(idx)
        reuse_docs = len(reuse_idx)

    dup_paths, dup_idx = set(), set()
    if args.duplicate_ledger and Path(args.duplicate_ledger).is_file():
        led = json.loads(Path(args.duplicate_ledger).read_text(encoding="utf-8"))
        for m in led.get("duplicateMembers", []):
            if m.get("path"):
                dup_paths.add(key_of(m["path"]))
            if m.get("tracked_idx") is not None:
                dup_idx.add(str(m["tracked_idx"]))
    deferred = {x.strip() for x in args.deferred.split(",") if x.strip()}

    if args.remaining:
        rp = Path(args.remaining)
        rows = []
        for line in rp.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            c = line.split("\t")
            if len(c) >= 2:
                rows.append({
                    "idx": c[0], "note": c[1],
                    "report": c[2] if len(c) > 2 else "", "result": c[3] if len(c) > 3 else "",
                })
        done_rows, not_done = [], []
        for r in rows:
            ok = bool(r["report"]) and bool(r["result"]) and Path(r["report"]).exists() and Path(r["result"]).exists()
            (done_rows if ok else not_done).append(r)

        def note_state(r):
            np = Path(r["note"])
            if not np.exists():
                return "missing_note", None
            t = np.read_text(encoding="utf-8", errors="replace")
            return ("clipping" if has_tag(t, args.tag) else "non_clipping"), t

        pending = []
        missing_notes, non_clipping_pending = [], []
        for r in not_done:
            st, _ = note_state(r)
            if st == "missing_note":
                missing_notes.append(r["idx"])
            elif st == "non_clipping":
                non_clipping_pending.append(r["idx"])
            else:
                pending.append(r)

        q = {
            "queue_rows": len(rows),
            "done_rows": len(done_rows),
            "not_done_rows": len(not_done),
            "not_done_missing_note": missing_notes,
            "not_done_non_clipping": non_clipping_pending,
            "pending_clippings": len(pending),
        }
        result["queue"] = q

        if reuse_idx is not None:
            def classify_missing(r):
                st, _ = note_state(r)
                if r["idx"] in dup_idx or key_of(r["note"]) in dup_paths:
                    return "duplicate_member"
                if r["idx"] in deferred:
                    return "deferred"
                if st == "missing_note":
                    return "missing_note"
                if st == "non_clipping":
                    return "non_clipping"
                return "unexplained"

            no_reuse_all = [r for r in rows if r["idx"] not in reuse_idx]
            q_no = {"duplicate_member": 0, "deferred": 0, "missing_note": 0, "non_clipping": 0, "unexplained": 0}
            for r in no_reuse_all:
                q_no[classify_missing(r)] += 1

            pending_no = [r for r in pending if r["idx"] not in reuse_idx]
            p_no = {"duplicate_member": 0, "deferred": 0, "missing_note": 0, "non_clipping": 0, "unexplained": 0}
            for r in pending_no:
                p_no[classify_missing(r)] += 1

            pending_dup = sum(1 for r in pending if (r["idx"] in dup_idx or key_of(r["note"]) in dup_paths))
            pending_def = sum(1 for r in pending if r["idx"] in deferred and not (r["idx"] in dup_idx or key_of(r["note"]) in dup_paths))
            actionable = len(pending) - pending_dup - pending_def
            missing_actionable = [r for r in pending_no if classify_missing(r) == "unexplained"]
            covered_actionable = actionable - len(missing_actionable)

            result["reuse_coverage"] = {
                "reuse_docs": reuse_docs,
                "reuse_docs_in_queue": sum(1 for r in rows if r["idx"] in reuse_idx),
                "reuse_docs_outside_queue": reuse_docs - sum(1 for r in rows if r["idx"] in reuse_idx),
                "queue_rows_without_reuse": {
                    "total": len(no_reuse_all),
                    "breakdown": q_no,
                    "items": [{"idx": r["idx"], "kind": classify_missing(r), "note": Path(r["note"]).name} for r in no_reuse_all],
                },
                "pending_clippings_without_reuse": {
                    "total": len(pending_no),
                    "breakdown": p_no,
                    "items": [{"idx": r["idx"], "kind": classify_missing(r), "note": Path(r["note"]).name} for r in pending_no],
                },
                "pending_clippings": len(pending),
                "pending_duplicate_members": pending_dup,
                "pending_deferred": pending_def,
                "actionable_pending": actionable,
                "covered_actionable": covered_actionable,
                "missing_actionable": len(missing_actionable),
                "missing_actionable_items": [{"idx": r["idx"], "note": Path(r["note"]).name} for r in missing_actionable],
                "unexplained_pending": p_no["unexplained"],
            }
            if missing_actionable:
                warnings.append(f"仍有 {len(missing_actionable)} 篇可执行唯一待办缺复用卡：{', '.join(r['idx'] for r in missing_actionable)}")
            if p_no["unexplained"] == 0 and not missing_actionable:
                warnings.append("覆盖口径：pending_clippings 中可执行唯一待办已全部有复用卡（0 缺失）；但需在答复中说明 v1 尽调报告与 v2 复用卡是两类产物")
        else:
            result["queue"]["pending_rows_without_reuse_unchecked"] = "pass --reuse-dir to reconcile"

    result["warnings"] = warnings

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        s = summary
        print(f"[inventory] 根目录 .md={s['root_md_total']}：报告(根)={s['root_reports']} + 剪藏({args.tag})={s['clippings_tagged']} + 无标签={s['untagged_total']}（实质={s['untagged_substantive']} / 空壳={s['untagged_stub']}）；报告总计={s['reports_total']}（子目录 {s['subdir_reports']}）")
        for u in untagged_substantive:
            print(f"  ⚠ 无标签实质文章: {u['name']}（{u['size']} bytes, 有效字符 {u['effective_chars']}）")
        if "queue" in result:
            q = result["queue"]
            print(f"[queue] rows={q['queue_rows']} done={q['done_rows']} notDone={q['not_done_rows']} pending_clippings={q['pending_clippings']} missing_note={q['not_done_missing_note']} non_clipping={q['not_done_non_clipping']}")
        if "reuse_coverage" in result:
            rc = result["reuse_coverage"]
            print(f"[coverage] reuse_docs={rc['reuse_docs']} (in queue {rc['reuse_docs_in_queue']} / outside {rc['reuse_docs_outside_queue']})；pending_clippings={rc['pending_clippings']} = actionable {rc['actionable_pending']} + duplicate {rc['pending_duplicate_members']} + deferred {rc['pending_deferred']}；covered_actionable={rc['covered_actionable']}/{rc['actionable_pending']} missing={rc['missing_actionable']}")
            print(f"  queue_without_reuse={rc['queue_rows_without_reuse']['total']} {rc['queue_rows_without_reuse']['breakdown']}；pending_without_reuse={rc['pending_clippings_without_reuse']['total']} {rc['pending_clippings_without_reuse']['breakdown']}")
        for w in warnings:
            print("  ⚠ " + w)


if __name__ == "__main__":
    main()

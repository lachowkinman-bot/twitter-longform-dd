#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regression tests for inventory audit + duplicate filename/title mismatch flags.

Run (from repo root):
  python -m unittest discover -s evals -p "test_*.py" -v
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"


def note_text(title, body, tags=("clippings",), source="https://x.com/a/status/1", published="2026-12-20"):
    tag_block = "\n".join(f'  - "{t}"' for t in tags)
    return (
        "---\n"
        f'title: "{title}"\n'
        f'source: "{source}"\n'
        "author:\n"
        '  - "[[@alice]]"\n'
        f"published: {published}\n"
        "tags:\n"
        f"{tag_block}\n"
        "---\n"
        f"{body}\n"
    )


def run_json(args):
    r = subprocess.run([sys.executable, *args], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(f"exit={r.returncode}\nstdout={r.stdout}\nstderr={r.stderr}")
    return json.loads(r.stdout)


class TestCheckDuplicatesMismatch(unittest.TestCase):
    def test_wrong_name_duplicate_is_flagged(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            title = "alice on X: 真正的文章标题"
            body = "这是同一篇正文，被外部同步写成了两个文件名；文件名与标题不一致的副本不应抢占主条目。" * 3
            (d / "alice on X 真正的文章标题.md").write_text(note_text(title, body), encoding="utf-8")
            (d / "0 on X 别的标题.md").write_text(note_text(title, body), encoding="utf-8")
            out = run_json([str(SCRIPTS / "check_duplicates.py"), "--dir", str(d), "--json"])
            self.assertEqual(len(out["pairs"]), 1)
            p = out["pairs"][0]
            self.assertEqual(p["kind"], "exact_duplicate")
            self.assertEqual({m["name"] for m in out["name_title_mismatch"]}, {"0 on X 别的标题.md"})
            flags = {Path(p["a"]).name: p["a_name_title_match"], Path(p["b"]).name: p["b_name_title_match"]}
            self.assertTrue(flags["alice on X 真正的文章标题.md"])
            self.assertFalse(flags["0 on X 别的标题.md"])


class TestAuditInventory(unittest.TestCase):
    def test_inventory_and_coverage_reconciliation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            vault = root / "vault"
            state = root / "state"
            reports = vault / "尽调报告"
            results = state / "results"
            reuse = state / "reuse" / "reuse"
            for p in (reports, results, reuse):
                p.mkdir(parents=True, exist_ok=True)

            long_body = "这是一篇用于测试的剪藏正文，包含足够多的有效字符来通过实质性判断。" * 12
            (vault / "A.md").write_text(note_text("A", long_body), encoding="utf-8")
            (vault / "copy.md").write_text(note_text("copy", long_body), encoding="utf-8")
            (vault / "deferred.md").write_text(note_text("deferred", long_body), encoding="utf-8")
            (vault / "dup.md").write_text(note_text("dup", long_body), encoding="utf-8")
            (vault / "untagged-substantive.md").write_text("## 无标签实质文章\n\n" + long_body, encoding="utf-8")
            (vault / "stub.md").write_text("https://example.com/only-a-link\n", encoding="utf-8")
            (vault / "尽调报告 ｜ 根报告.md").write_text("# root report\n", encoding="utf-8")
            (reports / "尽调报告 ｜ 第一篇.md").write_text("# report for A\n", encoding="utf-8")
            (results / "1.json").write_text('{"idx":"1"}', encoding="utf-8")

            rows = [
                ["1", vault / "A.md", reports / "尽调报告 ｜ 第一篇.md", results / "1.json"],
                ["2", vault / "copy.md", reports / "尽调报告 ｜ copy.md", results / "2.json"],
                ["3", vault / "missing.md", reports / "尽调报告 ｜ missing.md", results / "3.json"],
                ["4", vault / "stub.md", reports / "尽调报告 ｜ stub.md", results / "4.json"],
                ["5", vault / "deferred.md", reports / "尽调报告 ｜ deferred.md", results / "5.json"],
                ["6", vault / "dup.md", reports / "尽调报告 ｜ dup.md", results / "6.json"],
            ]
            rem = state / "remaining.tsv"
            rem.write_text("\n".join("\t".join(map(str, r)) for r in rows) + "\n", encoding="utf-8")
            (reuse / "1.json").write_text(json.dumps({"idx": "1"}), encoding="utf-8")
            (reuse / "7.json").write_text(json.dumps({"idx": "7"}), encoding="utf-8")
            ledger = state / "duplicate-ledger.json"
            ledger.write_text(json.dumps({"duplicateMembers": [{"path": str(vault / "dup.md"), "tracked_idx": "6"}]}), encoding="utf-8")

            out = run_json([
                str(SCRIPTS / "audit_inventory.py"),
                "--vault", str(vault), "--remaining", str(rem), "--reuse-dir", str(reuse),
                "--duplicate-ledger", str(ledger), "--deferred", "5", "--json",
            ])
            s = out["summary"]
            self.assertEqual(s["root_md_total"], 7)
            self.assertEqual(s["root_reports"], 1)
            self.assertEqual(s["subdir_reports"], 1)
            self.assertEqual(s["reports_total"], 2)
            self.assertEqual(s["clippings_tagged"], 4)
            self.assertEqual(s["untagged_substantive"], 1)
            self.assertEqual(s["untagged_stub"], 1)
            self.assertEqual([u["name"] for u in out["untagged_substantive"]], ["untagged-substantive.md"])

            q = out["queue"]
            self.assertEqual(q["queue_rows"], 6)
            self.assertEqual(q["done_rows"], 1)
            self.assertEqual(q["not_done_rows"], 5)
            self.assertEqual(q["pending_clippings"], 3)
            self.assertEqual(q["not_done_missing_note"], ["3"])
            self.assertEqual(q["not_done_non_clipping"], ["4"])

            rc = out["reuse_coverage"]
            self.assertEqual(rc["reuse_docs"], 2)
            self.assertEqual(rc["reuse_docs_in_queue"], 1)
            self.assertEqual(rc["reuse_docs_outside_queue"], 1)
            self.assertEqual(rc["queue_rows_without_reuse"]["total"], 5)
            self.assertEqual(rc["queue_rows_without_reuse"]["breakdown"],
                             {"duplicate_member": 1, "deferred": 1, "missing_note": 1, "non_clipping": 1, "unexplained": 1})
            self.assertEqual(rc["pending_clippings_without_reuse"]["total"], 3)
            self.assertEqual(rc["pending_clippings_without_reuse"]["breakdown"],
                             {"duplicate_member": 1, "deferred": 1, "missing_note": 0, "non_clipping": 0, "unexplained": 1})
            self.assertEqual(rc["actionable_pending"], 1)
            self.assertEqual(rc["covered_actionable"], 0)
            self.assertEqual(rc["missing_actionable"], 1)
            self.assertEqual([x["idx"] for x in rc["missing_actionable_items"]], ["2"])
            self.assertTrue(any("无 clippings 标签" in w for w in out["warnings"]))
            self.assertTrue(any("可执行唯一待办缺复用卡" in w for w in out["warnings"]))


if __name__ == "__main__":
    unittest.main()

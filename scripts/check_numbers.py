#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_numbers.py — 数字复算与口径警告（validation-rules.md §三「数字/统计」行的执行工具）

两个子命令：
  growth    增幅复算：rate = increment / base × 100，与声明值比对
  coverage  覆盖率复算：cov = subset / total × 100，与声明值比对；
            若差异显著（>5 个百分点），输出「分母口径警告」——声明值很可能用了
            作者自定集合作分母（典型坑：子集冒充全量），须在报告中强制披露口径差异

用法：
  python check_numbers.py growth   --base 53159 --increment 16404 --claimed 30.9
  python check_numbers.py coverage --total 53159 --subset 25100 --claimed 92.56
输出为结论级文字，可直接粘进核查矩阵「依据」列。
"""
import argparse
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def cmp(claimed: float | None, computed: float, tol: float = 0.1) -> tuple[bool, str] | None:
    """返回 None（无声明值）或 (是否与声明一致, 说明文字)。"""
    if claimed is None:
        return None
    diff = claimed - computed
    if abs(diff) <= tol:
        return True, f"与声明值 {claimed:.2f}% 一致（差 {abs(diff):.2f} 个百分点，容差 ±{tol}）"
    return False, f"与声明值 {claimed:.2f}% 不一致（差 {diff:+.2f} 个百分点）"


def main() -> None:
    ap = argparse.ArgumentParser(description="数字复算器（增幅/覆盖率+口径警告）")
    sub = ap.add_subparsers(dest="mode", required=True)

    g = sub.add_parser("growth", help="增幅复算：增量÷基数")
    g.add_argument("--base", type=float, required=True, help="基数（如去年总数）")
    g.add_argument("--increment", type=float, required=True, help="增量")
    g.add_argument("--claimed", type=float, help="推文声明的增幅百分比")

    c = sub.add_parser("coverage", help="覆盖率复算：子集÷总数，含分母口径警告")
    c.add_argument("--total", type=float, required=True, help="官方/权威总数（分母基准）")
    c.add_argument("--subset", type=float, required=True, help="作者实际子集数")
    c.add_argument("--claimed", type=float, help="推文声明的覆盖率百分比")

    args = ap.parse_args()

    if args.mode == "growth":
        if args.base == 0:
            raise SystemExit("基数不能为 0")
        rate = args.increment / args.base * 100
        print(f"复算：增量 {args.increment:g} ÷ 基数 {args.base:g} = {rate:.2f}%")
        result = cmp(args.claimed, rate)
        if result is None:
            print("结论：无声明值可比对，仅输出复算结果")
        else:
            ok, msg = result
            print(("结论：" if ok else "结论：❌ ") + msg + ("" if ok else "——数字类声明按 validation-rules §三 判红或复核来源"))
        if args.increment > args.base:
            print("⚠ 增量大于基数，增幅超过 100%——请确认两个数字口径相同（常见于混用『申请数/资助数』）")

    elif args.mode == "coverage":
        if args.total == 0:
            raise SystemExit("总数不能为 0")
        cov = args.subset / args.total * 100
        print(f"复算：子集 {args.subset:g} ÷ 官方总数 {args.total:g} = {cov:.2f}%")
        result = cmp(args.claimed, cov, tol=0.5)
        if result is None:
            print("结论：无声明值可比对，仅输出复算结果")
        elif result[0]:
            print("结论：" + result[1])
        else:
            print("结论：❌ 分母口径警告 ——")
            print(f"  按官方总数复算覆盖率为 {cov:.2f}%，与推文声明值 {args.claimed:.2f}% 相差 {abs(args.claimed - cov):.2f} 个百分点。")
            print("  推文声明的分母极可能是作者自定集合（如『公开检索结果』）而非官方总数：")
            print("  属『子集冒充全量』口径风险，按 validation-rules §三 判黄并强制披露口径差异；")
            print("  若推文进一步声称『可代表全部/全量』，判红。")


if __name__ == "__main__":
    main()

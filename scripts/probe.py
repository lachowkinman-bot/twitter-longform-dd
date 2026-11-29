#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe.py — twitter-longform-dd 主机能力探测（第 0 步运行一次，结果会话内缓存）

声明来源：SKILL.md frontmatter 的 metadata（requires/optional）与 compatibility。
本脚本只做只读探测：环境变量与凭证只查存在性，绝不读取、打印或转存其值。

输出 JSON 字段：
  available        逐项探测结果（键 → 布尔）
  missing_required 缺失的必需项（任一项存在 ⇒ blocking 非空）
  missing_optional 缺失的可选项（每项对应一条降级路径）
  degraded_paths   因缺失而自动降级的路径说明（人类可读）
  blocking         阻止执行的原因与补装指引（仅必需项缺失时非空）
  tier_hint        覆盖度档位提示："C"（端点全部不可达）或 "A/B（由代理结合工具面判定）"
  cached           本次结果是否来自缓存

探测范围：
  bins      requires.anyBins（python3/python）+ optional.bins（curl）—— shutil.which
  env       optional.env（X_COOKIES_FILE/ARCHIVE_API_TOKEN/HTTPS_PROXY/HTTP_PROXY）—— 只查存在性；
            X_COOKIES_FILE 额外校验路径是否指向可读文件（不打印路径内容以外的信息）
  endpoints x.com / web.archive.org / archive.ph —— HEAD 请求，超时 2.5 秒

用法：
  python probe.py                     # 探测（带缓存，TTL 300 秒）
  python probe.py --no-cache          # 强制重新探测
  python probe.py --simulate sim.json # 测试用：注入探测覆盖（如 {"bins":{"curl":false}}）
  python probe.py --json - | python present.py probe -
"""
import argparse
import json
import os
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CACHE_TTL = 300  # 秒；同一会话内不重复探测
REQUIRED_ANY_BINS = ["python3", "python"]
OPTIONAL_BINS = ["curl"]
OPTIONAL_ENV = ["X_COOKIES_FILE", "ARCHIVE_API_TOKEN", "HTTPS_PROXY", "HTTP_PROXY"]
ENDPOINTS = ["https://x.com", "https://web.archive.org", "https://archive.ph"]

DEGRADED_BY_KEY = {
    "bin.curl": "无 curl：静态取证全部依赖主机内置网页抓取工具；两者皆无 → 覆盖度 C。",
    "bin.python3|bin.python": "缺 Python：scripts/ 全部脚本不可运行；复算、日期比对、回测打分退回手工 + 双人复核。",
    "env.X_COOKIES_FILE": "缺 X 登录态：登录墙内全文与作者历史推文不可取证，相关声明降级为「基于用户提供文本」。",
    "env.ARCHIVE_API_TOKEN": "缺 Archive token：仅影响高频快照请求，普通快照可匿名访问（基本无影响）。",
    "env.HTTPS_PROXY/env.HTTP_PROXY": "无代理：部分站点（如部分 .gov.cn）可能不可达，改用权威转述源 + Archive 快照。",
    "endpoint.*": "网络端点不可达：溯源无法进行，覆盖度 C，所有事实声明标「未验证」。",
}

BLOCK_PYTHON = ("缺少 python3/python：scripts/ 全部脚本不可运行。"
                "补装指引：https://www.python.org/downloads/ 或系统包管理器（winget/apt/brew）。"
                "临时降级：规则与模板仍可纯手工使用，复算与指标改手工计算 + 双人复核。")


def http_reachable(url: str, timeout: float = 2.5) -> bool:
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "twitter-longform-dd-probe"})
        urllib.request.urlopen(req, timeout=timeout)
        return True
    except urllib.error.HTTPError:
        return True  # 收到 HTTP 响应即视为可达（含 403/302）
    except Exception:
        return False


def probe() -> dict:
    available: dict[str, bool] = {}
    degraded: list[str] = []

    # bins
    for b in REQUIRED_ANY_BINS:
        available[f"bin.{b}"] = shutil.which(b) is not None
    python_ok = any(available[f"bin.{b}"] for b in REQUIRED_ANY_BINS)
    available["any-bin.python3|python"] = python_ok
    for b in OPTIONAL_BINS:
        available[f"bin.{b}"] = shutil.which(b) is not None

    # env（只查存在性；X_COOKIES_FILE 额外校验指向的文件是否存在——不输出路径内容）
    for name in OPTIONAL_ENV:
        raw = os.environ.get(name)
        present = bool(raw)
        available[f"env.{name}"] = present
        if name == "X_COOKIES_FILE" and present:
            available[f"env.{name}.file_readable"] = Path(raw).is_file()

    # endpoints
    for ep in ENDPOINTS:
        available[f"endpoint.{ep}"] = http_reachable(ep)

    # 缺失汇总
    missing_required = [] if python_ok else ["any-bin:" + "|".join(REQUIRED_ANY_BINS)]
    missing_optional = []
    if not available["bin.curl"]:
        missing_optional.append("bin.curl")
    for name in OPTIONAL_ENV:
        if not available[f"env.{name}"]:
            missing_optional.append(f"env.{name}")

    # 降级路径
    if not python_ok:
        degraded.append(DEGRADED_BY_KEY["bin.python3|bin.python"])
    if not available["bin.curl"]:
        degraded.append(DEGRADED_BY_KEY["bin.curl"])
    for name in OPTIONAL_ENV:
        if not available[f"env.{name}"]:
            key = "env.X_COOKIES_FILE" if name == "X_COOKIES_FILE" else (
                "env.ARCHIVE_API_TOKEN" if name == "ARCHIVE_API_TOKEN" else "env.HTTPS_PROXY/env.HTTP_PROXY")
            degraded.append(DEGRADED_BY_KEY[key])
    endpoints_ok = [ep for ep in ENDPOINTS if available[f"endpoint.{ep}"]]
    degraded = list(dict.fromkeys(degraded))  # 去重保序（HTTPS_PROXY/HTTP_PROXY 同一降级路径）
    if not endpoints_ok:
        degraded.append(DEGRADED_BY_KEY["endpoint.*"])

    # 档位提示
    if not endpoints_ok:
        tier_hint = "C"
    else:
        tier_hint = "A/B（端点可达；由代理结合工具面判定：有浏览器自动化或内置抓取 → A，仅静态 → B）"

    return {
        "available": available,
        "missing_required": missing_required,
        "missing_optional": missing_optional,
        "degraded_paths": degraded,
        "blocking": [BLOCK_PYTHON] if not python_ok else [],
        "tier_hint": tier_hint,
    }


def load_cache(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if time.time() - data.get("_ts", 0) < CACHE_TTL:
            out = dict(data.get("result", {}))
            out["cached"] = True
            return out
    except Exception:
        pass
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="twitter-longform-dd 主机能力探测（只读，凭证不读值）")
    ap.add_argument("--no-cache", action="store_true", help="跳过缓存，强制重新探测")
    ap.add_argument("--simulate", help="测试用：JSON 文件，覆盖探测结果，如 {\"bins\":{\"curl\":false}}")
    ap.add_argument("--json", action="store_true", help="（默认即输出 JSON；保留参数以兼容调用方）")
    args = ap.parse_args()

    cache_path = Path(tempfile.gettempdir()) / "twitter-longform-dd-probe-cache.json"

    if not args.no_cache:
        cached = load_cache(cache_path)
        if cached:
            print(json.dumps(cached, ensure_ascii=False, indent=2))
            return

    result = probe()

    if args.simulate:
        sim = json.loads(Path(args.simulate).read_text(encoding="utf-8"))
        for key, val in (sim.get("bins") or {}).items():
            for k in list(result["available"]):
                if k == f"bin.{key}" or k.startswith(f"bin.{key}|"):
                    result["available"][k] = bool(val)
        for key, val in (sim.get("env") or {}).items():
            result["available"][f"env.{key}"] = bool(val)
        # 依据注入结果重算汇总字段（与 probe() 同规则）
        python_ok = any(result["available"].get(f"bin.{b}", False) for b in REQUIRED_ANY_BINS)
        result["missing_required"] = [] if python_ok else ["any-bin:" + "|".join(REQUIRED_ANY_BINS)]
        result["blocking"] = [BLOCK_PYTHON] if not python_ok else []
        result["missing_optional"] = [k for k in ["bin.curl"] if not result["available"].get(k)]
        result["missing_optional"] += [f"env.{n}" for n in OPTIONAL_ENV if not result["available"].get(f"env.{n}")]
        result["degraded_paths"] = [DEGRADED_BY_KEY["bin.python3|bin.python"]] if not python_ok else []
        if not result["available"].get("bin.curl"):
            result["degraded_paths"].append(DEGRADED_BY_KEY["bin.curl"])
        for name in OPTIONAL_ENV:
            if not result["available"].get(f"env.{name}"):
                key = ("env.X_COOKIES_FILE" if name == "X_COOKIES_FILE"
                       else "env.ARCHIVE_API_TOKEN" if name == "ARCHIVE_API_TOKEN"
                       else "env.HTTPS_PROXY/env.HTTP_PROXY")
                result["degraded_paths"] = list(dict.fromkeys(result["degraded_paths"]))

    result["cached"] = False
    try:
        cache_path.write_text(json.dumps({**result, "_ts": time.time()}, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass  # 缓存失败不影响探测结果
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

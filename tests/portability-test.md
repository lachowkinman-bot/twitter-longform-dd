# 可移植性与降级测试记录（tests/portability-test.md）

> v1.0 升版依据之一。全部测试于 2026-11-29 在 Windows / Git Bash / Python 3.11 环境执行。

## 场景一：可选二进制缺失（模拟 curl 不存在）

- 方法：`probe.py --simulate {"bins":{"curl":false}}`（探测注入测试口）
- 结果：**PASS** —— 输出 `degraded_paths` 含「无 curl：静态取证全部依赖主机内置网页抓取工具；两者皆无 → 覆盖度 C」，`blocking` 为空，不崩溃，报告标注方式明确。

## 场景二：所有必需项缺失（模拟 python3/python 均不存在）

- 方法：`probe.py --simulate {"bins":{"python3":false,"python":false}}`
- 结果：**PASS** —— `blocking` 非空，含补装指引（python.org / winget/apt/brew）与临时降级说明（手工复算 + 双人复核）；未静默跳过。

## 场景三：凭证不可用（X_COOKIES_FILE 未配置）

- 方法：真实主机探测（该变量在本机本就未配置）
- 结果：**PASS** —— `missing_optional` 含 `env.X_COOKIES_FILE`，`degraded_paths` 输出「登录墙内全文与作者历史推文不可取证，相关声明降级为基于用户提供文本」；按凭证边界规则拒绝对应步骤而非空结果，给出"如何启用"（配置 cookies 文件路径环境变量）。

## 场景四：端点可达性（真实探测）

- 结果：**PASS** —— x.com 200（但为应用外壳，全文需 JS/登录，Tier B 预判成立）；web.archive.org 200；NSFC 官方页对 curl **403**（非浏览器 UA 被 WAF 拦截）→ 据此在降级矩阵 Tier B 补「浏览器 UA 重试一次 → 仍 403 改权威转述源 + 快照」路径。

## 附带缺陷修复（测试驱动）

1. `extract_claims.py` 数字边界正则原用 `\w`——Python 中中文属 `\w`，导致「资助69,563」紧邻中文的数字全部漏提取；改为 ASCII 边界后，5 数字/2 URL/1 日期/1 @提及断言全过。
2. `check_numbers.py` `cmp()` 子串判断 bug（"不一致"误入"一致"分支）——重构为返回 `(是否一致, 说明)`。
3. `probe.py` 降级路径去重（HTTPS_PROXY/HTTP_PROXY 同一说明重复两行）。

## 回归

- `dd_eval.py` 对 B2 案例数据重跑：100%/0%/0%/100% PASS，与 v0.1.1 结论一致（脚本化重构未改变判定结论）。
- `check_dates.py` 对 C7 真实日期（发布 2026-11-08 / 截止 2026-09-09）：输出「黄（时效失真，60 天）」，与人工核查结论一致。

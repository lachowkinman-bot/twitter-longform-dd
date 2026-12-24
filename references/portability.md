# 可移植性分级（portability）

本技能的组成部分按跨主机复用能力分三级。探测与降级的操作细节见 `portability-and-environment.md`；本文件只回答"哪些东西拷走就能用，哪些必须在每台主机上重新配置"。

## 完全可移植（复制即用）

- `SKILL.md` 的核心工作流、`references/validation-rules.md` 的红旗标准与交叉验证矩阵、`references/iteration-rules.md` 的迭代规则、`references/operations-cadence.md` 的批量运行节奏——**纯规则与判断逻辑**，不含任何主机假设。
- `references/portability-and-environment.md`、`references/portability.md`（本文件）。
- `assets/` 全部模板（含 CHANGELOG）。
- `examples/` 两案例。
- `scripts/` **12 个** Python 脚本（`probe.py`、`present.py`、`extract_claims.py`、`check_duplicates.py`、`audit_inventory.py`、`check_traceability.py`、`check_reuse.py`、`check_overall.py`、`archive_urls.py`、`check_numbers.py`、`check_dates.py`、`dd_eval.py`）——**仅依赖 Python ≥3.8 标准库**，无第三方包；除 `archive_urls.py`（只生成 URL 字符串）外均为本地计算（`audit_inventory.py` 只读本地文件）。
  注意：复制到新主机后仍需先跑 `scripts/probe.py`（P1 探测 Python 本身），且工具面（浏览器自动化/内置抓取）随宿主而变。

## 需环境适配（可降级，每主机先跑自检）

- **取证工具选择路径**：browser-use / 主机内置抓取 / curl 的优先级与组合——由宿主工具面决定，按降级矩阵调整。
- **网络可达性**：x.com、web.archive.org 及案例相关一手源站点（实测部分 .gov.cn 对非浏览器 UA 返回 403，需 UA 重试或改走公开快照/转述源）；仅访问公开可达内容，不绕过登录墙/付费墙/验证码/访问控制。
- **代理**：`HTTPS_PROXY` 等按主机网络环境配置。

## 主机绑定（不可移植，判断逻辑可复用）

- **不收集平台登录态（合规硬规则）**：本技能不使用 X cookies、登录态文件或浏览器登录 profile；需登录/付费/验证码/访问控制的内容不抓取，仅接受用户主动提供且其有权使用的文本（见 `compliance-and-dmca.md`）。
- **可选 API token / 秘密管理器条目**（`$ARCHIVE_API_TOKEN`、LLM 后端 key 等）：由主机秘密管理器持有，仅用于公开归档与评审/复用后端。
- **代理配置**（`$HTTPS_PROXY` 等）：绑定主机网络环境；遵守当地法律与站点条款。
- 复用方式：降级判断逻辑在规则文件里，跨主机有效；可选凭据本身必须在每台主机上经环境变量/秘密管理器重新提供，技能文件中永远只有 `$VAR_NAME` 占位，不随技能目录复制。

# twitter-longform-dd（推特长文尽调）

[English](README.md) | **简体中文**

> **关键词 / 检索**：X/Twitter longform **fact-check** · **due diligence (DD)** · OSINT source traceability · evidence URL verification · red/yellow/green flags · **reuse-oriented due diligence** · reuse cards · ontology graph · skill distillation · **overall review** · scorecards · calibration · acceptance gates · **corpus inventory & coverage audit** · backend/reviewer credential fallback · re-freeze re-review · Agent Skill（Claude Code / Codex / OpenCode 兼容）
>
> **协议**：**Apache-2.0**（[`LICENSE`](LICENSE) / [`NOTICE`](NOTICE)）；非作者本人分发、修改、再发布或商用，必须在 README、界面或随附文档中**明显注明作者 `lachowkinman-bot` 与仓库链接**并保留 NOTICE 全文。

对推特长文（X 长文、Article、推文串、截图转述）做**可溯源尽调**的技能：拆解事实声明并逐条溯源，交叉验证引用来源、Archive 快照与时间线，复算数字口径，评估账号可信度与传播异常，输出带证据链的验证结论、红旗分级（红/黄/绿）与待补证清单。批量/长期运行时附带去重、交接、定期 review-revision 与溯源 Evals；库达到阶段性全量时可做**全盘复盘**（冻结 manifest、T1–T4 分层评分、校准一致性、H1–H10 验收与 Goal 收口）。

## 版权、DMCA 与平台风控合规（v2.4.0）

本仓库按「降低版权投诉、DMCA（17 U.S.C. §512 / §1201）与平台风控风险」设计。完整政策见 [`COMPLIANCE.md`](COMPLIANCE.md) 与 [`references/compliance-and-dmca.md`](references/compliance-and-dmca.md)（不构成法律意见）。

- **不绕过访问控制**：不提供/不使用 cookies、登录态、浏览器会话、验证码识别、反爬绕过或付费墙绕过。仅使用公开可访问页面（遵守站点条款与 robots.txt）、`web.archive.org` 公开快照，或用户主动提供且有权使用的材料。被登录墙/付费墙/验证码拦截时，记录为 `login` / `access_blocked` / `throttled` / `shell`，请用户提供可用文本或降级为 partial/待补证。
- **不收集平台凭据**：不要求、不采集、不保存平台 cookies、session token 或浏览器 profile；已移除 `X_COOKIES_FILE` 类变量。原文含凭据时只写类型与位置并脱敏。
- **不转载受版权保护的作品**：仓库、示例、评测、报告、复用卡、图谱与 Skill 包只允许来源链接、事实性元数据、**最小必要短引文**（建议 ≤ 原文 5% 且 ≤ 约 50 词/80 字；多段合计不得实质替代原文）与自写摘要/分析；不得保存或再分发全文，不得以「缓存/备份/防删除」为名复制，不得放入真实截图/图片/音视频；含受版权原文的 `grounding.json` 放技能包与仓库之外。
- **署名与许可审核**：保留作者、来源 URL、访问日期；搬运/翻译标 `old_article_republished`，不算独立来源；`commercial_ok` 必须白名单许可 **且** 有 LICENSE 原文证据；copyleft/无许可/许可不明 → `reference_only` / `unknown`。
- **抓取与平台风控**：仅公开页面，遵守 robots.txt、站点条款与 `retryAfter`，默认单路低频有界访问；脚本只做本地计算/校验，不含爬虫或下载器；与 X Corp.、Internet Archive 等平台无隶属、赞助或背书关系。
- **DMCA / 版权投诉**：仓库不含第三方全文、受版权图片或音视频（示例为虚构脱敏，评测夹具为合成）。权利人可通过 GitHub Issues（标题以 `DMCA / Copyright` 开头）或仓库所有者 GitHub 主页联系；我们将在 48 小时内确认，立即移除/替换/脱敏被指内容（必要时下线争议代码）并留痕、通知提交人；如认为误报，可按 GitHub DMCA 流程提交 counter-notice。

## v2.3.0 更新——实战问题沉淀（2026-12-24）

真实批量运行暴露的问题已固化为规则、脚本与回归用例（详见 [`references/field-lessons.md`](references/field-lessons.md)）：

- **语料口径与覆盖诚实性**：用 `scripts/audit_inventory.py` 盘点根目录每个 `.md`（根报告 / `clippings` / 无标签实质文章 / 空壳）；回答「只新增 N 篇」「都完成尽调了吧」时必须区分 **v1 逐条《尽调报告》** 与 **v2 复用尽调卡**，给分母、缺口、例外；无标签实质文件单列披露，不得静默漏掉。
- **外部同步是「活的」**：处理途中文件可能被补全、改名或改标签（错名副本变真文章、0 字节变完整文章、无标签变 `clippings`）。每次收口/答复前重新扫描；ledger 变化时重走 S0 → apply → prep → wave → 许可/图谱/evals 与完整再冻结链。
- **错名副本会抢主条目**：未 tracked 且无人工判定的重复组，优先文件名与 frontmatter title 一致的成员为主条目；有人工判定组保持原选主；`check_duplicates.py` 增加 `name_title_mismatch` 警示。
- **apply 后二次扫描**：`--apply` 首次摘要的 `newUnique` 可能仍是入队前值；必须二次 `dedupe-scan --json` 确认 `newUnique=0`。
- **凭据/模型失败是环境失败**：401/密钥过期/配额耗尽/CLI 空输出不得写成 PASS 或来源失败；保留零提交 FAIL 记录，回退可用后端（fresh-context CLI free 模型；prompt 文件放工作区内、`-f` 在位置参数之后），记录 backend switch；独立评审同法回退并重新绑定报告 sha256。
- **再冻结链**：ledger 变化会使旧报告与旧独立评审失效——重建 manifest → scorecards → 报告 → `verify_overall` → fresh-context 独立评审 → `goal-manifest` → 从磁盘派生的状态快照 → heartbeat → review-revision → `verify-goal`。验证器的硬编码例外名单改为从 `known-missing-notes.json` + `verify-state --json` 派生。

## 安装

复制整个目录到技能根目录之一：

```bash
# 用户级（所有项目可用）
cp -r twitter-longform-dd ~/.agents/skills/
# 或项目级
cp -r twitter-longform-dd <项目>/.agents/skills/
```

## 使用

技能由 description 自动触发；也可显式调用 `/twitter-longform-dd <推文链接或材料>`。

核心工作流七步：**材料接收与建档（含主机自检与去重初筛）→ 声明拆解 → 来源溯源 → 跨源交叉验证 → 账号与传播分析 → 红旗分级 → 输出结论**。批量/长期运行（持续新增剪藏、需要交接与复盘）另读 `references/operations-cadence.md`；语料/覆盖口径问题读 `references/field-lessons.md`。

## 结构

```
SKILL.md                       # 主工作流 + 主机要求与可移植性声明 + 降级路由（精简版）
references/
  validation-rules.md          # 验证对象五类 / 证据源八项 / 交叉验证矩阵 / 红旗分级 / 典型坑 / 反例边界
  compliance-and-dmca.md       # 新增 v2.4.0：版权/DMCA/风控红线、不绕过访问控制、短引文限制、许可审核、投诉响应
  field-lessons.md             # v2.3.0：实战问题与解决方法（语料口径、外部同步、错名副本、后端回退、再冻结）
  reuse-v2-workflow.md         # 复用导向尽调 v2：S0–S9 流水线 / reuse-v1 契约 / 许可红线 / 本体图谱 / 互补组合 / Skill 蒸馏与 A/B 门槛
  overall-review.md            # 全盘复盘与 Goal 收口：冻结 manifest / T1–T4 分层 / scorecards / 校准 / H1–H10 / 负样本 / 独立评审 / 再冻结
  iteration-rules.md           # 迭代规则（触发 T1–T7 / 指标基线 / 变更流程 / 版本回滚 / 节奏）
  operations-cadence.md        # 批量/长期运行节奏：去重入队、交接、review-revision、溯源 Evals、技能迭代
  portability-and-environment.md  # 能力探测 / 三档降级矩阵 / 凭证边界 / 后端回退 / 可移植性分级
  portability.md               # 可移植性四级分级（完全可移植 / 需适配 / 主机绑定）
assets/                        # 模板 + CHANGELOG（v0.1 → v2.3.0 全记录）
examples/                      # 失败案例（口径偷换漏检）+ 成功案例（快照揭穿时间线矛盾）
scripts/                       # 12 个纯标准库 Python 脚本（只读、无第三方包）
evals/                         # golden / baseline-fail / traceability / reuse / overall golden+fail 用例、场景、unittest 回归
LICENSE / NOTICE               # Apache-2.0 全文；作者署名与非作者分发/商用署名要求
COMPLIANCE.md                  # 中英双语版权 / DMCA / 平台风控合规政策与投诉响应流程
tests/portability-test.md      # 降级测试与回归记录
```

## 脚本（Python ≥3.8，仅标准库）

| 脚本 | 作用 |
| --- | --- |
| `probe.py` | 主机能力探测 → JSON（available / missing_required / degraded_paths / blocking / tier_hint），缓存 300 秒 |
| `present.py` | 上游 JSON → 紧凑摘要（压缩进上下文的 token） |
| `extract_claims.py` | 推文文本机械预提取：URL / 数字 / 日期 / @提及 |
| `check_duplicates.py` | 重复/旧文新发/实质更新初筛；标记 `name_title_mismatch` 错名副本 |
| `audit_inventory.py` | **新增**：语料盘点与覆盖口径体检——根 `.md` 分类（报告 / clippings / 无标签实质 / 空壳）、可选 remaining/reuse/ledger 覆盖对账、例外分类、warnings |
| `check_traceability.py` | claim→证据→URL 访问→quote 溯源评估：决定性裁定无访问成功 URL+quote 即硬违规（exit 1） |
| `check_reuse.py` | 复用导向 v2 校验：reuse-v1/triage-v1 字段与许可红线（commercial_ok 必白名单+LICENSE 原文证据）、source_spans、ontology 无悬挂；`--dir/--triage-dir/--bundle` |
| `check_overall.py` | 全盘复盘五件产物不变量校验：分层/去重对账（严格模式验磁盘 sha256）、scorecard 覆盖与真值语义、营销占比复算、分布合计、校准复算与 grade_distribution 数值、evidence_refs 结构/解析、H1–H10/rubric/负样本/抽检、独立评审哈希绑定、报告章节与披露；`--dir/--bundle` |
| `archive_urls.py` | 生成 Archive / 缓存快照查询 URL |
| `check_numbers.py` | 增幅复算（growth）+ 覆盖率复算与**分母口径警告**（coverage） |
| `check_dates.py` | 时间线三时点机械比对（时序倒挂 → 红 / 截止日已过 → 黄） |
| `dd_eval.py` | 回测打分器：命中率 / 误报率 / 漏报率 / 溯源完整率对照基线（`--json` 机读输出） |

## 评测

改规则/脚本/本文前先跑 `evals/README.md` 中的命令：`cases-golden.json` 应全部达标，`cases-baseline-fail.json` 应越界；`cases-traceability-golden.json` 应退出 0，`cases-traceability-fail.json` 应退出 1；`cases-reuse-golden.json` 应退出 0，`cases-reuse-fail.json` 应退出 1；`cases-overall-golden.json` 应 `BUNDLE_OK`，`cases-overall-fail.json` 中每个负样本都必须被抓到；`python -m unittest discover -s evals -p "test_*.py"` 通过；`python -m compileall -q scripts` 通过。

## 可移植性

在陌生主机先运行 `python3 scripts/probe.py`：缺 Python → `blocking` + 补装指引；缺 curl/浏览器自动化 → 按 SKILL.md 降级矩阵运行并标注覆盖度（A 全能力 / B 静态取证 / C 纯文本分析）。仅可选凭据经环境变量或主机秘密管理器提供（可选 `$ARCHIVE_API_TOKEN`、代理、LLM 后端 key）；**不要求、不采集、不保存任何平台登录态/cookies**，技能文件中不含任何凭证值；登录墙/付费墙/验证码内容不绕过，请用户提供文本或降级为 partial。LLM/评审凭据 401 或过期属于环境失败：保留零提交 FAIL 记录，并按 `references/portability-and-environment.md` §七回退。

## 版本

当前 **v2.4.0**（2026-12-24）：版权/DMCA/风控合规加固——新增 `COMPLIANCE.md` 与 `references/compliance-and-dmca.md`；移除平台登录态/cookies 支持（`X_COOKIES_FILE` 从 SKILL metadata、`probe.py`、自检清单与可移植性文档移除）；默认归档端点/脚本移除第三方 `archive.ph`；限制为公开页面、`web.archive.org` 公开快照与用户主动提供材料；新增最小必要短引文限制、禁止全文/再分发、许可审核、平台风控护栏与 48 小时投诉下架流程；新增合规场景 B8/M6 与双语 README 合规章节；无既有判定/阈值变更。

- **v2.3.0**（2026-12-24）：实战问题沉淀版——新增 `scripts/audit_inventory.py`、`check_duplicates.py` 错名副本标记、`references/field-lessons.md`；同步更新 `references/operations-cadence.md`、`overall-review.md`、`portability-and-environment.md`、`reuse-v2-workflow.md`、`validation-rules.md`；新增场景 S7/B7/M5 与 2 项 unittest 回归；中英文 README 双语（主页英文 + 中文版链接）；无既有判定/阈值变更。
- **v2.2.1**（2026-12-23）：`check_overall.py` 严格模式关闭剩余可绕过点（独立评审文件强制、v1_claim 缺失即失败、qa 目录按台账解析）。
- **v2.2.0**（2026-12-23）：`check_overall.py` 独立复算增强（严格路径/sha256、evidence_refs 解析、T3 语义反转、校准分布数值复算、主题门禁必选、通用披露标记、独立评审哈希绑定、负样本期望错误码硬校验）。
- **v2.1.x**（2026-12-22–23）：全盘复盘与 Goal 收口集成（`references/overall-review.md`、`scripts/check_overall.py`、overall golden/fail）、包路径卫生、版本一致性收敛。
- **v2.0.x**（2026-12-18）：复用导向尽调 v2（`check_reuse.py`、`reuse-v2-workflow.md`、reuse evals）、Apache-2.0 LICENSE/NOTICE 与署名要求。
- 此前：v1.3.x 批量运行维护与溯源评估；v1.2.x 重复/旧文新发；v1.1.x evals 扩至 18 条；v1.0.1 访问失败加固；v1.0 验证版。全记录见 `assets/CHANGELOG.md`。

## 许可与署名（Apache-2.0）

- 本仓库依 **Apache License, Version 2.0** 授权：见 [`LICENSE`](LICENSE) 与 [`NOTICE`](NOTICE)；仓库：https://github.com/lachowkinman-bot/twitter-longform-dd 。
- **非作者本人（含公司、组织、机构或个人）分发、修改、再发布或商业使用**：必须在 README、产品界面、服务说明或随附文档中**明显注明出处、作者署名 `lachowkinman-bot` 与仓库链接**，并保留 `NOTICE` 全文。仅写 "Apache-2.0" 或「开源授权」不足以满足要求。
  - 建议格式：`Based on twitter-longform-dd by lachowkinman-bot (https://github.com/lachowkinman-bot/twitter-longform-dd)` 或「本产品基于 lachowkinman-bot 的 twitter-longform-dd 开发」。
- 由 `longform-to-skill` v1.4.7（Apache-2.0，lachowkinman-bot，https://github.com/lachowkinman-bot/longform-to-skill ）生成的衍生技能须同时保留其 NOTICE 全文；源文章默认版权保护（复用卡 `reference_only` / `unknown_needs_check`，不自动授予商用）。

## 纪律

- 每条"证实/证伪"必须附**实际访问成功**的 URL，禁止编造或凭记忆断言。
- 观点、玩梗、明确标注的推测不判真假。
- 绝不修改用户提供的原文材料，只新建输出文件。
- 批量/长期运行必须保留交接、去重台账与定期复盘记录；已知失败不静默改成 PASS。
- 覆盖率/完成度也是声明：必须写清产物类型（v1 报告 vs v2 复用卡）、分母、缺口、例外与无标签实质文件。
- 版权/DMCA/平台合规：不绕过访问控制、不收集 cookies/登录态、不转载全文或大段原文，仅最小必要短引文并署名；示例与评测夹具必须虚构脱敏或合成；遵守站点条款、robots.txt 与限流。

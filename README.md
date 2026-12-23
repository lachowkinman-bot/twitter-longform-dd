# twitter-longform-dd

> **关键词 / 检索**：X/Twitter longform **fact-check** · **due diligence (DD)** · OSINT source traceability · evidence URL verification · red/yellow/green flags · **reuse-oriented due diligence** · reuse cards · ontology graph · skill distillation · **overall review** · scorecards · calibration · acceptance gates · Agent Skill（Claude Code / Codex / OpenCode 兼容）
> **协议**：**Apache-2.0**（[`LICENSE`](LICENSE) / [`NOTICE`](NOTICE)）；非作者本人分发、修改、再发布或商用，必须在 README、界面或随附文档中**明显注明作者 `lachowkinman-bot` 与仓库链接**并保留 NOTICE 全文。

对推特长文（X 长文、Article、推文串、截图转述）做**可溯源尽调**的技能：拆解事实声明并逐条溯源，交叉验证引用来源、Archive 快照与时间线，复算数字口径，评估账号可信度与传播异常，输出带证据链的验证结论、红旗分级（红/黄/绿）与待补证清单。批量/长期运行时附带去重、交接、定期 review-revision 与溯源 Evals；库达到阶段性全量时可做**全盘复盘**（冻结 manifest、T1–T4 分层评分、校准一致性、H1–H10 验收与 Goal 收口）。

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

核心工作流七步：**材料接收与建档（含主机自检与去重初筛）→ 声明拆解 → 来源溯源 → 跨源交叉验证 → 账号与传播分析 → 红旗分级 → 输出结论**。批量/长期运行（持续新增剪藏、需要交接与复盘）另读 `references/operations-cadence.md`。

## 结构

```
SKILL.md                       # 主工作流 + 主机要求与可移植性声明 + 降级路由（精简版）
references/
  validation-rules.md          # 验证对象五类 / 证据源八项 / 交叉验证矩阵 / 红旗分级 / 典型坑 / 反例边界
  reuse-v2-workflow.md         # 复用导向尽调 v2：S0–S9 流水线 / reuse-v1 契约 / 许可红线 / 本体图谱 / 互补组合 / Skill 蒸馏与 A/B 门槛
  overall-review.md            # 全盘复盘与 Goal 收口：冻结 manifest / T1–T4 分层 / scorecards / 校准 / H1–H10 / 负样本 / 独立评审 / 再冻结
  iteration-rules.md           # 迭代规则（触发 T1–T7 / 指标基线 / 变更流程 / 版本回滚 / 节奏）
  operations-cadence.md        # 批量/长期运行节奏：去重入队、交接、review-revision、溯源 Evals、技能迭代
  portability-and-environment.md  # 能力探测 / 三档降级矩阵 / 凭证边界 / 可移植性分级
  portability.md               # 可移植性四级分级（完全可移植 / 需适配 / 主机绑定）
assets/                        # 模板 + CHANGELOG（v0.1 → v2.2.0 全记录）
examples/                      # 失败案例（口径偷换漏检）+ 成功案例（快照揭穿时间线矛盾）
scripts/                       # 11 个纯标准库 Python 脚本（只读、无第三方包）
evals/                         # golden / baseline-fail / traceability / reuse / overall golden+fail 用例、场景与运行说明
LICENSE / NOTICE               # Apache-2.0 全文；作者署名与非作者分发/商用署名要求
tests/portability-test.md      # 降级测试与回归记录
```

## 脚本（Python ≥3.8，仅标准库，全部只读）

| 脚本 | 作用 |
| --- | --- |
| `probe.py` | 主机能力探测 → JSON（available / missing_required / degraded_paths / blocking / tier_hint），缓存 300 秒 |
| `extract_claims.py` | 推文文本机械预提取：URL / 数字 / 日期 / @提及 |
| `archive_urls.py` | 生成 Archive / 缓存快照查询 URL |
| `check_numbers.py` | 增幅复算（growth）+ 覆盖率复算与**分母口径警告**（coverage） |
| `check_dates.py` | 时间线三时点机械比对（时序倒挂 → 红 / 截止日已过 → 黄） |
| `dd_eval.py` | 回测打分器：命中率 / 误报率 / 漏报率 / 溯源完整率对照基线（`--json` 机读输出） |
| `present.py` | 上游 JSON → 紧凑摘要（压缩进上下文的 token） |
| `check_duplicates.py` | 重复/旧文新发/实质更新初筛：精确副本、高相似副本、旧文章新发布、实质更新、待复核 |
| `check_traceability.py` | claim→证据→URL 访问→quote 溯源评估：决定性裁定无访问成功 URL+quote 即硬违规（exit 1） |
| `check_reuse.py` | 复用导向 v2 校验：reuse-v1/triage-v1 字段与许可红线（commercial_ok 必白名单+LICENSE 原文证据）、source_spans、ontology 无悬挂；`--dir/--triage-dir/--bundle` |
| `check_overall.py` | 全盘复盘五件产物不变量校验：分层/去重对账（严格模式验磁盘 sha256）、scorecard 覆盖与真值语义、营销占比复算、分布合计、校准复算与 grade_distribution 数值、evidence_refs 结构/解析、H1–H10/rubric/负样本/抽检、独立评审哈希绑定（若在）、报告章节与披露；`--dir [--strict-paths/--no-strict-paths] [--qa-dir]/--bundle` |

## 评测

改规则/脚本/本文前先跑 `evals/README.md` 中的命令：`cases-golden.json` 应全部达标，`cases-baseline-fail.json` 应越界；`cases-traceability-golden.json` 应退出 0，`cases-traceability-fail.json` 应退出 1；`cases-reuse-golden.json` 应退出 0，`cases-reuse-fail.json` 应退出 1；`cases-overall-golden.json` 应 `BUNDLE_OK`，`cases-overall-fail.json` 中每个负样本都必须被抓到；`python -m compileall -q scripts` 通过。

## 可移植性

在陌生主机先运行 `python3 scripts/probe.py`：缺 Python → `blocking` + 补装指引；缺 curl/浏览器自动化 → 按 SKILL.md 降级矩阵运行并标注覆盖度（A 全能力 / B 静态取证 / C 纯文本分析）。凭证只能经环境变量或主机秘密管理器提供（`$X_COOKIES_FILE`、`$ARCHIVE_API_TOKEN`），技能文件中不含任何凭证值。

## 版本

当前 **v2.2.1**（2026-12-23）：`check_overall.py` 严格模式关闭剩余可绕过点（独立评审文件强制、v1_claim 缺失即失败）；无既有判定/阈值变更。最新发布见 GitHub Releases / tags。

- **v2.2.0**（2026-12-23）：`check_overall.py` 增强（严格路径/sha256、evidence_refs 解析、T3 语义反转、校准分布数值复算、主题门禁必选、通用披露标记、独立评审哈希绑定、负样本期望错误码硬校验）。
- **v2.1.3**（2026-12-23）：版本段与仓库文档一致性收敛；无规则/判定变更。
- **v2.1.2**（2026-12-23）：源码包绝对路径清零（CHANGELOG 不再引用路径字面量）；仅文档。
- **v2.1.1**（2026-12-23）：全盘复盘评测夹具路径卫生（相对路径）+ README 版本说明修正；无规则/判定变更。
- **v2.1.0**（2026-12-22）：全盘复盘与 Goal 收口集成——新增 `references/overall-review.md`（冻结 manifest / T1–T4 分层 / scorecards / 校准 / H1–H10 / 9 项负样本 / fresh-context 独立评审 / 漂移再冻结 / 不变量式 Goal 验收器）与 `scripts/check_overall.py`（五件产物确定性不变量校验，`--dir/--bundle`）、`evals/cases-overall-{golden,fail}.json`（golden 1/1；fail 9/9 全部捕获，覆盖漏报告、重复计两次、UNASSESSED 写虚假、高档无外部证据、营销比例算错、高档无步骤依据、结论无引用、分布合计≠N、主题支撑<3）；SKILL.md description 增全盘复盘触发词与脚本/参考条目。v1 判定与阈值未改。

- **v2.0.1**（2026-12-18）：许可/署名与可检索性同步——新增 `LICENSE`（Apache-2.0）与 `NOTICE`（非作者分发/商用须明显署名 `lachowkinman-bot` 与仓库链接）、SKILL.md 增 `license: Apache-2.0` 与中英文检索/触发描述、README/仓库 description/topics 同步；无规则/判定变更。
- **v2.0.0**（2026-12-18）：复用导向尽调 v2 集成——`check_reuse.py`（reuse-v1/triage-v1 确定性校验与许可红线）、`references/reuse-v2-workflow.md`（S0–S9 流水线 / 本体图谱 / 互补组合 / Skill 蒸馏与 A/B 门槛）、`evals/cases-reuse-{golden,fail}.json`；v1 判定与阈值未改。
- 此前：v1.3.1 修正 Windows compileall 文档命令；v1.3.0 批量/长期运行规范（operations-cadence）+ 溯源评估器 `check_traceability.py` 与评测用例；v1.2.0 重复/旧文新发；v1.1.1 evals 扩至 18 条；v1.1.0 渐进披露与 evals 建集；v1.0.1 访问失败加固；v1.0 验证版。全记录见 `assets/CHANGELOG.md`。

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

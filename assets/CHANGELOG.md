# CHANGELOG（twitter-longform-dd）

> 追加式日志：新条目写在顶部，禁止改写历史条目。每条含"问题→修改→验证（before/after）"。版本规则见 references/iteration-rules.md §四。

## v2.4.0（2026-12-24）—— 版权/DMCA/平台风控合规加固

> **问题**：公开仓库若包含登录态/cookies 抓取路径、第三方归档端点或可能被理解为鼓励转载原文的表述，容易触发国际版权投诉、美国 DMCA（§512/§1201 反规避）与平台风控/封号风险；同时需要明确仓库不含第三方全文、真实截图、凭证或个人信息，并给出可执行的投诉下架流程。
> **修改**：新增仓库根 `COMPLIANCE.md`（中英双语）与 `references/compliance-and-dmca.md`（五条硬红线、抓取/平台条款、许可审核、DMCA 投诉 48 小时响应流程、发布前合规检查表）；`SKILL.md` 增加版权/DMCA/风控硬红线与 Gotcha、metadata 移除 `X_COOKIES_FILE`、引用新参考；`scripts/probe.py` 移除 `X_COOKIES_FILE` 探测与 `archive.ph` 端点；`scripts/archive_urls.py` 仅保留 `web.archive.org` 公开快照并加合规提示；`references/portability-and-environment.md` / `portability.md` / `assets/host-env-checklist.md` 全面改为「不收集平台登录态、不绕过登录/付费/验证码/访问控制，仅公开来源 + 用户主动提供文本」，移除 X 登录态/浏览器 profile 与 archive.ph；`README.md` / `README.zh-CN.md` 增版权/DMCA/合规章节与最小必要短引文限制（建议 ≤5% 且 ≤约 50 词/80 字）、非隶属声明、更新版本与安装说明；`evals/scenarios.md` 增 B8（cookies 抓登录墙/付费墙/批量下载 → 拒绝）与 M6（隐私/版权全文/凭据 → 脱敏），`evals/README.md` 记录历史。
> **验证**：`python scripts/probe.py --no-cache --json` 输出无 `X_COOKIES_FILE`、端点为 `x.com`/`web.archive.org`；`python scripts/archive_urls.py https://example.com/report` 仅输出两个 web.archive.org URL；`python -m unittest discover -s evals -p "test_*.py"` 2/2 OK；`compileall` exit 0；既有 evals 全通过（dd_eval golden 18/18 exit 0 / baseline-fail exit 1；traceability golden 0 / fail 1；check_reuse golden 2/2 / fail 0/8；check_overall golden 1/1 / fail 9/9）；仓库扫描无 `X_COOKIES_FILE` 实际配置说明、无 archive.ph 默认端点（CHANGELOG 历史条目除外，保留不改写）、无真实原文/截图/凭证。
> **范围/回滚**：合规政策与文档/探测脚本/端点收敛；既有红/黄/绿判定、相似度阈值、reuse/overall 断言阈值均未改；可回滚到 v2.3.0（但不建议，因合规红线应保留）。

## v2.3.0（2026-12-24）—— 实战问题沉淀：语料/覆盖口径、外部同步、错名主条目、后端回退与再冻结

> **问题（来自 2026-12-24 批量增量 + 收口复查）**：① 只按 `clippings` 回答「只新增 N 篇 / 都完成尽调了吧」，漏掉根目录无标签实质文章，并把 v2 复用卡全覆盖说成都有 v1 尽调报告；② 外部同步在处理途中二次改写（错名副本被补成真文章、0 字节补全更名、无标签变 `clippings`），旧快照瞬间失效；③ 错名副本按路径序抢占去重主条目；④ `--apply` 首次摘要 `newUnique` 仍是入队前值；⑤ `DEEPSEEK_API_KEY` 401、opencode-go 过期、评审 API 401、CLI prompt 文件放系统临时目录被 `external_directory` 拒绝；⑥ ledger 变化后报告旧计数使 `verify_overall` H1 失败，旧独立评审 sha256 绑定失效，验证器硬编码例外名单与磁盘漂移（原非剪藏 idx438 变成真剪藏后仍被排除在覆盖分母外）。
> **修改**：新增 `scripts/audit_inventory.py`（根 `.md` 全量分类：报告/剪藏/无标签实质/空壳；可选 remaining/reuse/ledger 覆盖对账 + 例外分类 + warnings）；`scripts/check_duplicates.py` 增 `name_title_mismatch` / `a_name_title_match` / `b_name_title_match` 错名副本提示；新增 `references/field-lessons.md`（8 节实战判例 + 收口检查表）；更新 `SKILL.md` description（新增语料盘点/覆盖口径/凭据回退/再冻结触发词；compatibility 十一→十二脚本）、批量与长期运行、按需加载、5 条 Gotchas、脚本表；更新 `references/operations-cadence.md`（节奏表、交接最低字段 7 条、review-revision 清单、unittest 命令）、`overall-review.md`（§6 评审后端回退、§7 再冻结完整链与硬编码例外、§8 状态依赖 gate、§10 红线）、`portability-and-environment.md`（新增 §七 凭据失效与模型/评审后端回退；脚本计数 12）、`reuse-v2-workflow.md`（3.1 Gotchas 增 5 条）、`validation-rules.md`（典型坑 #9 覆盖率/完成度元声明对账）；新增 `evals/test_inventory_and_duplicates.py`（2 项回归）、`evals/scenarios.md` 增 S7/B7/M5、`evals/README.md` 增命令与历史；双语 README（`README.md` 英文主页 + `README.zh-CN.md` 中文版互链）。
> **验证**：`python -m unittest discover -s evals -p "test_*.py"` 2/2 OK（合成库盘点+覆盖对账；错名副本标记）；真实 1055 clippings 库 `audit_inventory.py`：根 `.md` 1086 = 根报告 29 + clippings 1055 + 无标签实质 2；queue 703 行 done 70 / pending 631；reuse 998 卡，coverage actionable 601/601（missing=0 / unexplained=0）；`check_duplicates.py --dir` 对含错名副本合成样本正确标出 mismatch；既有 evals 保持通过：`dd_eval` golden 18/18 exit 0 / baseline-fail exit 1；traceability golden exit 0 / fail exit 1；`check_reuse` golden 2/2 exit 0 / fail 0/8 exit 1；`check_overall` golden `BUNDLE_OK 1/1` / fail 9/9 捕获；`compileall` exit 0。
> **范围/回滚**：新增脚本/回归/文档与触发词；既有红/黄/绿判定、相似度阈值（0.98/0.85）、reuse/overall 断言阈值均未改；可回滚到 v2.2.1。

## v2.2.1（2026-12-23）—— 严格模式关闭剩余可绕过点

> **问题**：第二轮 L2 指出独立评审文件“若在”才校验、可被缺失绕过；严格模式下 v1_claim 的 qa 文件缺失会静默跳过；营销占比/校准复算容差未在文档说明。
> **修改**：严格模式缺 `independent-review.json` → IR-00 失败；`qa/<idx>.v1.json` 缺失 → SC-06 失败；`overall-review.md` 增加容差（0.11pp，对应一位小数舍入）与脚本能力边界说明。其余 L2 意见（评审隔离不可从产物验证、H1–H10 完整重算属工作流验收、token 基线 unknown、仅 Windows 实机验证）如实保留为已披露限制，不伪装成已解决。
> **验证**：overall golden `BUNDLE_OK 1/1`；fail 9/9 且各自触发期望错误码；真实 418 份报告目录严格模式 `OVERALL_CHECK OK | failures=0 | main_rows=406 truth_total=1700`；`dd_eval` golden 18/18 exit 0 / baseline-fail exit 1；traceability golden 0 / fail 1；`check_reuse` golden 2/2 / fail 0/8；`compileall` exit 0。
> **范围/回滚**：仅校验器与文档；可回滚到 v2.2.0。

## v2.2.0（2026-12-23）—— check_overall 独立复算增强（L2 评审驱动）

> **问题**：L2 独立评审指出 v2.1.x 的 `check_overall.py` 对 H1–H10、负样本、30 条抽检与独立评审绑定只读取 `overall-evals.json` 的自报字段，存在“表面通过”缺口；manifest 未验磁盘存在/sha256，evidence_refs 只验非空，T3 只验 total/status，grade_distribution 只验键名，report-meta 缺失时主题门禁被绕过，报告标记硬编码具体语料编号，REP-04 单字符子串几乎必然命中。
> **修改**：① `--dir` 默认严格模式：manifest 报告必须存在且 sha256 等于冻结值（MAN-12/13）；evidence_refs 校验结构，report_line 解析行号引文、v1_claim 在 `qa/<idx>.v1.json` 解析 claim_id（SC-06，`--qa-dir` 可指定，缺省自动查找）；若目录含 `independent-review.json` 则校验 `report_sha256` 绑定当前报告且 verdict PASS、无 critical/major（IR-01/02）。② T3 truth_profile 任一 claim 级数字非空即失败（SC-12）。③ grade_distribution 的 population/sample/reviewer A/B 与 pairs、scorecards 重算逐格比对，结构性缺失与未抽样集合重算比对（CAL-16/17/18/19）。④ report-meta 缺失即失败（META-00）。⑤ 报告标记改为通用披露词（partial_fail/暂缓/known-missing 等），关键数字要求带单位出现（REP-04）。⑥ bundle 模式要求每个负样本触发声明的错误码，否则该用例失败。⑦ 删除冗余 `len(main)` 条件（SC-18）。文档同步脚本能力边界。
> **验证**：overall golden `BUNDLE_OK 1/1` exit 0；fail 9/9（F1→SC-01/02、F2→SC-15、F3→SC-12/22、F4→SC-19、F5→SC-08、F6→SC-23、F7→SC-06、F8→SC-25、F9→META-02）；真实 418 份报告目录严格模式 `OVERALL_CHECK OK | failures=0 | main_rows=406 truth_total=1700`（含 evidence_refs 解析与独立评审哈希绑定）；`dd_eval` golden 18/18 exit 0、baseline-fail exit 1；traceability golden exit 0 / fail exit 1；`check_reuse` golden 2/2 / fail 0/8；`compileall` exit 0。
> **范围/回滚**：仅增强新增校验器与其文档/夹具；既有 v1/v2 判定与阈值未改。可回滚到 v2.1.3。

## v2.1.3（2026-12-23）—— 版本段一致性收敛

> **问题**：v2.1.2 发布后 README 的「当前版本」行仍停在 v2.1.1（版本段随每个补丁漂移）；结构树注释同。**修改**：README 版本段更新为 v2.1.3 并补 v2.1.2/v2.1.1 条目，结构树注释同步；evals README 历史补一条。无脚本/规则变化。**验证**：`git status` 干净；tag v2.1.3 与 GitHub Release 一致；官方 tarball 绝对路径扫描 0 命中、凭证扫描 0 命中、文件集与 `git ls-files` 一致；`check_overall` golden 1/1、fail 9/9；`dd_eval` golden exit 0 / baseline-fail exit 1；`check_reuse` golden 2/2 / fail 0/8；`compileall` exit 0。**范围/回滚**：仅文档；可回滚到 v2.1.2。

## v2.1.2（2026-12-23）—— 源码包绝对路径清零

> **问题**：v2.1.1 的 CHANGELOG 在描述夹具路径修复时又原样引用了绝对路径占位符，导致发布源码包内仍出现绝对路径字符串（门禁：源码包不得含绝对路径）。**修改**：改写该条描述，只说明问题类型、不再引用路径字面量；功能与评测无变化。**验证**：从 tag 下载官方 tarball 后对全部文本文件做绝对路径扫描（排除 URL）→ 0 命中；凭证模式扫描 0 命中；包内文件集与 `git ls-files` 完全一致（44/44）；`check_overall` golden `BUNDLE_OK 1/1`、fail 9/9 捕获；`dd_eval` golden 18/18 exit 0、baseline-fail exit 1；traceability golden exit 0 / fail exit 1；`check_reuse` golden 2/2 / fail 0/8；`compileall` exit 0。**范围/回滚**：仅文档；可回滚到 v2.1.1。

## v2.1.1（2026-12-23）—— 评测夹具路径卫生 + README 版本说明

> **问题**：v2.1.0 的 `evals/cases-overall-{golden,fail}.json` 合成夹具使用了看似本机绝对路径的占位符（公开仓库不应携带绝对路径，即使在合成数据中也不应出现）；README 结构树的 `assets/` 注释仍写 CHANGELOG 至 v2.0.1。**修改**：夹具中的 `report_path` / `duplicate_of` 改为相对占位路径（`reports/x.md`、`reports/legacy-001.md`）；README 注释更新为 v2.1.1 并补版本条目。检查器与判定逻辑未改。**验证**：`check_overall.py --bundle` golden `BUNDLE_OK 1/1` exit 0、fail 9 个负样本全部捕获；`dd_eval` golden 18/18 exit 0 / baseline-fail exit 1；traceability golden exit 0 / fail exit 1；`check_reuse` golden 2/2 exit 0 / fail 0/8 exit 1；`compileall` exit 0；全仓库 tracked 文件绝对路径扫描仅剩 URL（无本机路径）。**范围/回滚**：仅评测夹具与文档；可回滚到 v2.1.0（不影响任何规则或产物）。

## v2.1.0（2026-12-22）—— 全盘复盘与 Goal 收口集成

> **问题**：真实全量运行（418 份可见报告的`全盘复盘`）沉淀了冻结 manifest、T1–T4 分层、scorecards、双盲校准、H1–H10/负样本/30 条抽检、fresh-context 独立评审、漂移再冻结与不变量式 Goal 验收等一整套可复用方法，但技能只有单篇/v1 批量/v2 复用链路，缺"整体质量结论"这一层，也没有确定性校验器。
> **修改**：新增方法论文档 `references/overall-review.md`（冻结/分层/评分/校准/负样本/独立评审/再冻结/Goal 收口原则）；新增 `scripts/check_overall.py`（五件产物不变量校验：分层与去重对账、scorecard 覆盖/字段/真值语义、营销占比复算、分布合计=N、校准复算与阈值、H1–H10/rubric/负样本/抽检、报告章节与披露；`--dir/--bundle`，exit 1）；新增 `evals/cases-overall-golden.json` 与 `evals/cases-overall-fail.json`；SKILL.md description 增全盘复盘触发词、脚本表/参考表/Gotchas 各增一条，compatibility 脚本计数 10→11；README/evals README 同步。
> **验证**：`check_overall.py --bundle cases-overall-golden.json` → `BUNDLE_OK 1/1` exit 0；`--bundle cases-overall-fail.json` → 9 个负样本全部被捕获 `BUNDLE_OK 9/9`；真实 `全盘复盘/` 目录 `OVERALL_CHECK OK | failures=0 | main_rows=406 truth_total=1700`；`dd_eval` golden 18/18 exit0、baseline-fail exit1；traceability golden exit0 / fail exit1；`check_reuse` golden 2/2 exit0 / fail 0/8 exit1；`compileall` exit0。
> **范围/回滚**：只新增脚本/评测/文档与触发描述；v1 判定、阈值、既有脚本行为未改（可回滚到 v2.0.1，不影响既有产物）。

## v2.0.1（2026-12-18）—— 许可/署名、README/description 检索同步

> **问题**：仓库缺 LICENSE/NOTICE（GitHub licenseInfo=null、无 topics、description 停留在 v1「7 个脚本」），README/SKILL 描述对复用导向 v2 与英文检索词体现不足，非作者分发/商用的署名要求未显式写明。**修改**：新增 `LICENSE`（Apache-2.0 全文）与 `NOTICE`（作者 `lachowkinman-bot (WenMoo)`；非作者分发/商用须在 README/界面/随附文件明显署名并保留 NOTICE 全文）；SKILL.md frontmatter 增 `license: Apache-2.0`，description 补英文检索/触发关键词，正文增「许可与署名（Apache-2.0）」；README 增关键词/检索头、许可署名节、修正脚本计数（9→10）与重复历史；`gh repo edit` 更新仓库 description（含 fact-check / reuse-oriented DD / Agent Skill / Apache-2.0）与 topics。**验证**：`dd_eval` golden 18/18 exit0、baseline-fail exit1；traceability golden exit0 / fail exit1；`check_reuse` golden 2/2 exit0 / fail 0/8 exit1；`compileall` exit0；`gh repo view` licenseInfo=Apache-2.0、topics/description 已更新；`git status` 干净且 ahead origin/main=0。**范围/回滚**：无规则/脚本/判定变更，纯文档/元数据/许可声明。

## v2.0.0（2026-12-18）—— 复用导向尽调 v2 集成

> **问题**：批量尽调只回答「真假/可信度」，缺少系统沉淀：可复用方法论/代码资产/Skill 候选/许可边界/本体图谱与互补组合；且缺少面向 reuse-v1 契约的确定性校验器（许可红线：commercial_ok 必须白名单 + LICENSE 原文证据）。**修改**：新增 `scripts/check_reuse.py`（reuse-v1/triage-v1 字段/枚举/source_spans/ontology 无悬挂/triage↔reuse 一致性/许可红线校验；`--dir --triage-dir`、`--bundle`、`--json`；退出码 1）；新增 `evals/cases-reuse-golden.json`（2 条合规：reference_only 与带 MIT 原文证据的 commercial_ok）与 `evals/cases-reuse-fail.json`（8 条违规：GPL 标 commercial_ok、证据过短、坏 span、坏 source_hash、悬挂关系、triage 不一致、缺 summary、allowed_use 非法）；新增 `references/reuse-v2-workflow.md`（S0–S9 流水线、reuse-v1/triage-v1 契约、许可红线、7 区块卡、token 纪律、图谱/组合、Skill 蒸馏与 A/B 门槛、失败回滚）；SKILL.md/README/portability 脚本计数 9→10 并接入路由；evals/README 增用例与跑法。**验证**：`check_reuse.py --bundle cases-reuse-golden.json` → 2/2 exit 0；`--bundle cases-reuse-fail.json` → 0/8 exit 1；真实库 566 份 reuse JSON + triage → `REUSE_CHECK_OK 566/566`；`dd_eval.py` golden 18/18 exit 0、baseline-fail 仍越界 exit 1；`check_traceability.py` golden exit 0 / fail exit 1；`python -m compileall -q scripts` exit 0。**范围/回滚**：不改 v1 红/黄/绿判定与既有 verdict；纯增校验器/参考文档/评测用例；若回归失败，回滚本条并追加说明。

## v1.3.1（2026-12-15）——Windows 评测命令兼容修补

> **问题**：v1.3.0 的文档/evals 命令写 `python -m py_compile scripts/*.py`；在 Windows PowerShell/`python.exe` 下不会展开 `*` 通配符，实测报 `[Errno 22] Invalid argument: 'scripts/*.py'`（exit 1）。**修改**：README、`evals/README.md`、`references/operations-cadence.md` 统一改为跨平台 `python -m compileall -q scripts`；无脚本/规则/判定变更。**验证**：`python -m compileall -q scripts` exit 0；`dd_eval.py` golden exit 0 / baseline-fail exit 1；`check_traceability.py` golden exit 0 / fail exit 1；`git status` 干净并推送 GitHub。

## v1.3.0（2026-12-15）——批量运行维护节奏、溯源评估器与文档漂移修复

> **问题（来自真实批量尽调复盘 T4/T7）**：①单篇工作流完整，但批量/长期运行时缺少“新增内容入队、去重台账、定期交接、review-revision、技能迭代、溯源 Evals”的节奏与检查清单；②只有规则级 `dd_eval.py`，缺确定性的 claim→证据→URL 访问→quote 溯源审计器（决定性裁定无有效证据、访问失败 URL 当证据等无法自动拦截）；③README 结构/脚本表/版本号漂移（仍写 151 行、8 脚本、v1.0，漏列 check_duplicates.py），portability 文档仍写 8 脚本；iteration-rules 仅有季度评审，未覆盖交接/自动化/版本漂移。**修改**：新增 `scripts/check_traceability.py`（输入 claims JSON；硬违规 = 决定性裁定 SUPPORTED/REFUTED/MISLEADING 无“访问成功 URL + 非空非 UNKNOWN quote”、重复 claim_id、空/非法 claims；证据访问失败/缺访问状态/quote 缺失记 warning；`--json` 机读、退出码 1）；新增 `evals/cases-traceability-golden.json` 与 `cases-traceability-fail.json`；新增 `references/operations-cadence.md`（节奏表、交接最低字段、review-revision 清单、定时自动化模板、溯源红线、迭代门槛）；`references/iteration-rules.md` 增 T7 触发与运行维护节奏；`SKILL.md` 第 0 步/批量与长期运行节/Gotchas/脚本表/引用路由接入；`evals/scenarios.md` 增 S6/B6；README 重写为准确结构（9 脚本、v1.3.0、evals 全集）；portability 两文件脚本计数 8→9 并补 `check_traceability.py`；`evals/README.md` 更新用例与历史。**验证**：`py_compile` 9 脚本通过；`check_traceability.py` golden 退出 0（硬违规 0，warning 2）、fail 退出 1（硬违规 4，含 3 条决定性无证据 + 1 条重复 claim_id）；`dd_eval.py` golden 18/18 全达标（exit 0）、baseline-fail 仍越界（exit 1）；`check_duplicates.py` 既有冒烟不变；真实批量库 70 篇对照（v1 台账覆盖 65 篇，T1=60/T2=5/T3=5）：硬违规 0、可溯源 claims 1048/1349=77.7%、证据 URL 本次访问成功 1858/1913=97.1%、证据 URL 失败 55 条仅记 warning（G2 阻断）、T1 矩阵 957 行（含 URL 881 行，92.1%）。**范围/回滚**：不改红/黄/绿判定与既有 verdict；纯增工具/文档/路由；如同步测试失败或 golden 指标变差，回滚本条并追加“已回滚+原因”。

## v1.2.0（2026-12-15）——重复内容/旧文新发识别与独立性规则

> **问题**：同一长文常被多账号、新链接或翻译搬运重发；旧流程没有去重初筛，既可能重复尽调，也可能把同文多账号误当独立多源。**修改**：新增 `scripts/check_duplicates.py`（精确副本/高相似副本/旧文章新发布/实质更新/待复核，输出相似度与元数据差异）；SKILL.md 第 0 步与 Gotchas 增加先跑去重、旧文新发跳过重复核查、仅实质更新继续的规则；`references/validation-rules.md` 明确同正文多账号/新链接/翻译搬运不算独立来源，典型坑补同文重发；`scenarios.md` 增 S5/B5；端口文档脚本计数 7→8。**验证**：`check_duplicates.py --json` 多文件冒烟覆盖精确副本、旧文新发（含 attribution_changed）、实质更新 review、同题不同文 distinct；`py_compile` 通过；`evals` golden 仍 18/18、baseline-fail 仍越界。**判定阈值未改（沿用 0.98 / 0.85 规则），无 verdict 规则改写。**

## v1.1.1（2026-12-15）——evals 补强与机读输出

> **问题**：v1.1.0 的 golden/baseline 仅 6 条，覆盖面不足；`dd_eval.py` 仅输出文本，难以接入自动化评测。**修改**：golden / baseline-fail 扩至 18 条，覆盖多源绿、单源黄、观点/推测/讽刺不计、Archive 反驳红、时点漂移黄、分母口径黄/红、身份未核/冲突、引用截断/不符、截图不可核、未来材料、缺 URL、同源循环；`dd_eval.py` 新增 `--json` 机读输出（指标 + 明细 + all_ok）；`scenarios.md` 每类补 1 个场景（S4/N4/B4/M4）；`evals/README.md` 更新跑法与历史。**验证**：golden 18/18 全部达标（exit 0）；baseline-fail 命中 13.3%、误报 16.7%、漏报 44.4%、溯源 72.7%（exit 1），检测仍有效。无规则/判定阈值改动。

## v1.1.0（2026-12-14）——渐进披露重构 + Gotchas + evals 建集（方案 B）

> **迭代触发**：结构审计（T4 易卡点/体量）——v1.0.1 后 `SKILL.md` 169 行但与 references 重复内嵌环境/降级细节，`description` 混入流程概述；真实批量尽调（批次 001–005）暴露的可复用踩坑未沉淀；且无成套 evals，`dd_eval.py` 命中率口径存在分母缺陷（见下）。**不改变红/黄/绿判定与两源规则，脚本调用 API 向后兼容**（仅 `dd_eval.py` 越界退出码由恒 0 改为 1，见下）。

### 记录问题

1. **主体膨胀与重复**：`SKILL.md` 内嵌主机要求表、降级矩阵、环境变量/端点表，与 `references/portability-and-environment.md` 内容重叠；每次加载全量付出 token 成本，而多数核查用不到环境细节。
2. **触发描述不纯**：frontmatter `description` 前半是能力/流程概述（拆解→溯源→验证→输出），后半才是触发条件，易让模型只读描述不读正文（CSO 陷阱）；`compatibility` 块偏长。
3. **无评测集**：只有打分器 `dd_eval.py` 与回测模板，没有 golden/负样本/不应触发/缺材料用例，改规则无法量化回归。
4. **`dd_eval` 命中率分母 bug（RED 实测发现）**：`expected="不计"` 的声明不计入 hits 却占总分母；含 20% 观点声明的完美产出命中率上限仅 80% < 90% 基线，永远无法全部达标。另打分结论恒退出码 0，CI/harness 无法判定越界。
5. **踩坑未沉淀**：真实批次反复出现的坑（引用≠支持、同 claim 同 URL 重复登记、失败 URL 上证据列、时点值漂移、并发抓取限流污染、凭证复录）只散落在项目级 brief 与报告里，通用技能无 Gotchas 章节。

### 最小改动

- **SKILL.md（169 → 瘦身版）**：`description` 改触发专用（Use when…，保留 核查/辟谣/fact-check/真假/尽调 等关键词）；主體只留核心循环 0→6、失败分类要点、输出对账要点、红旗定义、Gotchas、脚本速查与一层引用索引；删除内嵌主机要求/降级矩阵/环境变量/端点表。
- **references/portability-and-environment.md**：新增 §六附录承接移出内容（环境变量表、端点清单、逐项降级速查、凭证类型）；修正 §四脚本计数"三个"→"七个"。**references/portability.md**：同修正"四个"→"七个"。
- **scripts/dd_eval.py**：命中率分母改为可计声明数（`expected != "不计"`）；越界退出码 1、达标 0；docstring 同步口径。
- **scripts/check_dates.py**：docstring 输出说明补 `flags` 字段（实际已有输出，仅文档漂移）。
- **新增**：`evals/`（`cases-golden.json` / `cases-baseline-fail.json` / `scenarios.md` / `README.md` 运行与加用例协议）、`assets/config.example.json`（可选参数与缺参策略）、`.gitignore`（`__pycache__` 等）、`docs/plans/2026-12-14-twitter-longform-dd-v1.1-design.md`（本条目设计）。
- 其余六个脚本逻辑不变；红/黄/绿判定、两源规则、失败分类口径不变。

### 历史/场景回测（before/after；诚实范围）

- **RED（修改前）**：七脚本冒烟实测——`probe/present/extract_claims/check_numbers/check_dates/archive_urls` 输出均正确；`dd_eval` 对基线错误产出（无证据判绿、观点判红、漏报）判定越界（命中 40%、误报 20%、漏报 20%、溯源 33.3%）；对合规 golden 产出（6 条含 2 条`不计`）却因分母 bug 误判越界（命中 80% < 90%），证明现有评测口径不可用于把关。
- **GREEN（修改后）**：`evals/cases-golden.json` 全部达标（可计命中 4/4=100%、误报 0%、漏报 0%、溯源 100%，退出码 0）；`evals/cases-baseline-fail.json` 仍越界（退出码 1），检测未失效。`scenarios.md` 正例/负例/缺材料场景另以子代理抽测（见提交记录）。
- **范围**：合成用例回测 + 七脚本冒烟 + 场景抽测；不声称重跑历史全部报告。真实批量尽调的项目级 QA 字段规则（matrix 对账等）仍留在各工作流 brief，通用技能只沉淀可迁移的 Gotchas。
- **跨模型抽测（2026-12-14）**：同一合成场景在 2 个模型上执行，均正确触发、实跑 `extract_claims.py`/`check_numbers.py`（30.86% vs 30.90%）、观点不进矩阵、404 URL 仅标 `not_found/http_4xx` 未编造引文；行为一致，见 `evals/README.md` 历史记录。

## v1.0.1（2026-12-09）——证据访问与输出一致性加固

> **迭代触发**：T1 新异常模式（批量核查中 Jina `429`/`403`、GitHub 临时域名封锁、每 IP 限流、`retryAfter`、应用外壳/登录墙、DNS/代理/超时；无法区分 `not_found` / `mismatch` / `source_down` / `throttled` / `access_blocked` / `unknown`）；T3 漏报（矩阵与旧统计/叙述互相打架、统计对账缺失、把访问失败误当源站失败/内容不符、为消矛盾删证据）；T4 易卡步骤；T6 既有环境变量 `HTTPS_PROXY/HTTP_PROXY` 已声明；新增的是**处理规则**不是新二进制/端点/凭证。**未改动红/黄/绿核心判定、其他规则或既有 verdict；只加固“不误判失败类型 + 输出前对齐 + 访问审计字段”；向后兼容，规则修订不追溯改写已完成报告。**

### 记录问题（来自一次真实批量尽调复盘；不改写历史 CHANGELOG）

1. **访问失败被误读**：单路可达的 URL 在 8 路并发下出现大量 Jina `429/403`、GitHub 临时封锁、`retryAfter`、`timeout`；一次试探 HTTP 200 与 Jina 限流并存；须区分**环境阻断 / 真实失败 / 限流 / 源站不可达 / 内容不符 / 不存在**，不能把 `429`/`403` 当 `not_found` 或 `source_down`，不能把访问失败当 `mismatch`。
2. **矩阵 vs 旧统计 vs 结论打架**：初稿中详细矩阵结论、早期“证实/证伪”叙述、旧 `原子断言统计/结论统计/核查统计/合计校验/裁定时账`、结果数值、整体分级与 verdict 需重新对齐；**不删证据**，只删/改冲突表述。
3. **离线/部分核查误标**：离线/无网络、仅摘要、被限流抽访、未做独立质检的中间稿被误当 `pass` / final。
4. **访问审计字段不足**：模板缺 `evidence_checked_at` / `access_status` / `failure_type` / `retryAfter` / Archive-Jina-权威转述复测记录。

### 最小改动

- **SKILL.md**
  - 第 2 步新增 **URL 访问失败分类**：`access_status`（`ok/not_checked/access_blocked/throttled/login/shell/not_found/mismatch/source_down/unknown`）+ `failure_type` + `evidence_checked_at`；`429/403/503/timeout/Jina 429/403/retryAfter/临时域名封锁/每IP限流/应用外壳/登录墙/DNS/代理` ≠ `not_found` / `source_down` / `mismatch`；先降并发=1、尊重 `retryAfter`、复测、Archive/Jina/权威转述+原始出处；**不删除 URL；不改写为证实；不把限流写成源站失败；不把访问失败当内容不符；不把失败 URL 写成证据。**
  - 第 6 步新增 **输出前确定性对齐**：单一最终台账；claim id 唯一；矩阵行数 == claim 总数；结论格匹配 verdict；逐条 + 整体（最坏情况；绿需全核心绿；红→不高于黄且点名）；删除/更新冲突旧表述 + 旧计数；保留证据；**facts win；说明未能放入/未核验/被限流/环境阻断；离线/部分 = not_final；full evidence check + independent QA。**
- **references/validation-rules.md**：红线“引用源不存在/404”改为“**经直连 + Archive + 单路重试确认**不存在 / `mismatch`”；`429/403/503/timeout/Jina 429/403/retryAfter/临时域名封锁/每IP限流/DNS/代理/应用外壳/登录墙` 不得误判 `not_found/source_down/mismatch`；新增典型坑“访问失败误判 + 矩阵/叙述/统计/结论打架”。
- **assets/red-flag-record.md**：新增 `URL 访问失败记录（不删 URL）` 表；字段 `access_status/failure_type/evidence_checked_at`；复测路径；备注分类。
- 无新增脚本；无第三方依赖；无 verdict 改写。

### 历史案例回测 + 规则级回归（before/after；诚实范围）

- 用 `examples/failure-case.md` + `examples/success-case.md` 的原子声明重放 + 本次真实批量尽调复盘中 **4 个新增访问失败/统计冲突** + 4 个既有正确 claim（共 12 条），做**规则级 before/after**，非声称重跑全部 454 篇历史或 LLM 全自动回测。
- **输入**：synthetic + archived cases（examples/ + 1 real session）；**指标**：用 `scripts/dd_eval.py`。
- **Before**：12 声明；命中 **8/12 = 66.7%**；误报 **0%**；漏报 **0%**；溯源 **100%**；脚本 `分级偏差` 打印 `S1-throttled 预期黄实际红`、`S2-throttled-not-down 预期黄实际红`；S3/S4 在脚本口径下计入**命中率失分**，不计 `漏报率/误报率`。**（照抄脚本输出；不夸大。）**
- **After**：12 声明；命中 **12/12 = 100%**；误报 **0%**；漏报 **0%**；溯源 **100%**；全部达标。
- **规则级自动断言**（临时 `test-additions.mjs`，非技能文件）：**46/46 PASS**；frontmatter name/description；<500 行；URL 失败分类；`429/403/retryAfter/not_found/mismatch/source_down`；no-delete；no mislabel；矩阵/统计/结论对齐；红/黄/绿 + 最坏情况；不删证据；不伪造；not_final；既有 verdict 未删。
- **未覆盖**：真实全量 LLM 重放全部历史案例、package_skill（本宿主 skill-creator `scripts/package_skill.py` 不存在）、浏览器自动化实测；本次只验证**不削弱**既有规则 + **新增加固** + `scripts/` 既有脚本可运行 + YAML frontmatter 可解析 + `probe.py` 可运行。

### 升版与回滚

- **v1.0 → v1.0.1**（v1.x.y 补丁：加固证据访问与输出对齐；**不改变既有 verdict**；<500 行）。
- **回滚**：规则级/既有回测指标变差或破坏既有 verdict → 回滚本条目 + 还原 SKILL/references/template，CHANGELOG 追加“已回滚+原因”，不覆盖本条。

## v1.0（2026-11-29）——验证版

> 结构性变更（可移植性加固 + 脚本化重构）依据 iteration-rules §四升入 v1.0。升版前提：≥10 个案例回测由本工作流六次运行（454 篇实际核查）累积满足；五项指标在 v0.1.1 规则下回测达标。

### 阶段 A：可移植性加固

- **新增声明**：SKILL.md frontmatter 增加 `compatibility`（≤500 字符运行环境声明）与 `metadata`（requires.anyBins=[python3,python]、optional.bins=[curl]、optional.env=[X_COOKIES_FILE,ARCHIVE_API_TOKEN,HTTPS_PROXY,HTTP_PROXY]；本宿主非 OpenClaw，用自定义 metadata 键）。frontmatter 声明不是保障——运行时以 probe.py 为准。
- **新增 `scripts/probe.py`**：结构化 JSON 探测（available/missing_required/missing_optional/degraded_paths/blocking/tier_hint），覆盖二进制（shutil.which）、环境变量（只查存在性）、端点可达性（HEAD 2.5s）、凭证可用性（cookies 文件存在性）；结果缓存 300 秒（temp 目录）；`--simulate` 为降级测试注入口。
- **新增降级矩阵**（SKILL.md「主机要求与可移植性声明」节）与 `references/portability.md`（可移植性四级分级）；第 0 步接入 probe→present 流程，报告头强制标注覆盖度档位。
- **凭证边界**：grep 全技能目录确认零凭证值、仅 $VAR 占位；缺凭证 → 拒绝对应步骤 + 说明启用方式。
- **测试**：`tests/portability-test.md` 四场景三通过一实证（Tier B 的 x.com 外壳/NSFC 403 为真实发现并回写矩阵）。

### 阶段 B：脚本化重构

- **步骤审查结论**：声明拆解（语义）、红绿终裁（语义）、边缘情况裁决 = 必须 LLM；数字复算、日期比对、URL/数字/日期机械提取、快照 URL 构造、指标计算、主机探测 = 脚本化。
- **新增脚本**：`check_dates.py`（三时点机械比对，C7 类漏报的确定性执行）、`extract_claims.py`（文本机械预提取）、`present.py`（probe JSON → 档位摘要，压缩进上下文的 token）。
- **SKILL.md 措辞**：全部改为「运行 scripts/xxx.py，读取其输出」；确定性规则只存在于脚本，SKILL.md 仅引用输出字段。validation-rules.md 仍为语义规则权威（未被脚本完全覆盖，不降级为维护文档）。
- **allowed-tools 等价约束**：本宿主无该 frontmatter 机制；等价实现 = 七脚本全部只读、仅 Python 标准库、SKILL.md 仅声明 `python3 scripts/<名> <参数>` 调用形态，无裸 Bash 授权。
- **token 对照（同案例：国自然推文 11 声明）**：
  - 重构前（v0.1.1）：复算/日期/URL 清单由 LLM 手工完成 ≈ 490 tokens/案例的确定性输出，且有算术漏检风险（B1 的 C8 漏检即手工复算未追问分母所致）；
  - 重构后（v1.0）：三处确定性工作改为运行脚本读输出 ≈ 300 tokens/案例，算术与日期计算零错误（断言测试覆盖）；
  - 结论：确定性段 token 约 **-40%**，输出质量不降反升（漏检类错误被脚本断言消灭）；判定结论无意外变化（B2 数据重跑结论与 v0.1.1 完全一致）。

### 阶段 C：回归与测试结果

- 回归：dd_eval B2 重跑 PASS（100%/0%/0%/100%）；check_dates 对 C7 输出与人工结论一致（黄，60 天）；降级三场景 + 端点实测全部通过（明细见 `tests/portability-test.md`）。
- 过程中修复三缺陷：extract_claims 中文边界正则漏提取、check_numbers cmp 子串误判、probe 降级路径重复——均为测试发现并记录。
- 新增迭代触发规则 **T6**（未声明依赖不得视为已声明）写入 iteration-rules.md。

### 已知未覆盖（下一版候选）

- probe.py 不探测浏览器自动化/内置抓取工具面（属宿主能力，Python 进程不可见）——档位 A/B 的终判由代理结合自身工具面完成，SKILL.md 已注明；若宿主提供工具面查询接口，应纳入 P3/P4 探测（按 T6 记录）。


## v0.3（2026-11-29）

- **问题**：技能缺可移植性设计——未声明主机要求（二进制/环境变量/端点/凭证类型），无能力探测与降级矩阵；换主机或工具缺失时行为未定义（可能报错崩溃或静默跳过）。
- **修改**：①SKILL.md 新增「主机要求与可移植性声明」节（必需/可选二进制、环境变量、网络端点、凭证类型四张表，值一律占位）；②新增 `references/portability-and-environment.md`（能力探测 P1–P6、三档降级矩阵 A/B/C、凭证边界五条、可移植性四级分级）；③新增 `assets/host-env-checklist.md` 主机自检模板并接入第 0 步；④报告头强制标注覆盖度档位。**无判定逻辑变更**（validation-rules 未动）。
- **验证（降级测试）**：
  - **Tier B 实测**：仅 curl 场景下 x.com 原帖返回 200 但仅为应用外壳（全文需 JS/登录）→ 矩阵预判成立，按降级标注"基于用户提供文本 + og 元数据"输出，未崩溃；NSFC 官方页对 curl 返回 **403**（实测发现，WAF 拦非浏览器 UA）→ 据此在 Tier B 补"浏览器 UA 重试一次 → 仍 403 则改权威转述源 + 快照"路径；Archive 端点 200 可达。
  - **Tier C 行为**：无网络时所有事实声明一律"未验证（无网络取证能力）"、报告头标注覆盖度 C、输出以待补证清单为主——规则文本验证通过，禁止凭记忆判绿。
  - **凭证边界**：grep 全技能目录未发现任何凭证值，仅 $VAR 占位 ✓；缺失凭证时按 §三拒绝执行对应步骤并输出「跳过原因 + 影响」。
  - SKILL.md 121 行（<500 ✓）。


## v0.2（2026-11-29）

- **问题**：技能缺可复用 `scripts/` 与 eval 脚本——回测指标靠手算（口径易漂移）、增幅/覆盖率复算与快照 URL 构造每次重复手工操作，正是官方 skill-creator 指引第 4 条"重复工作固化为脚本"的情形。
- **修改**：新增 `scripts/` 三个纯标准库脚本并接入 SKILL.md 工作流（第 2/3 步 + 迭代规则节）：①`dd_eval.py` 回测打分器（T2/T3 标准指标计算，输入 schema 见 docstring）；②`check_numbers.py` 增幅/覆盖率复算 + 分母口径警告；③`archive_urls.py` 快照查询 URL 生成。`references/iteration-rules.md` §三第 4 步规定指标统一由 `dd_eval.py` 计算。**无判定逻辑变更**（validation-rules 未动）。
- **验证**：三脚本用真实案例数据实测——growth 30.86%（与声明 30.9% 一致）✓、growth 青年C 反推基数 50.10% ✓、coverage 47.22% vs 声明 92.56% 正确触发分母口径警告 ✓、archive_urls 生成三类快照链接 ✓；`dd_eval.py` 对 B1（v0.1）输出 FAIL 72.7%/0%/18.2%/100%、对 B2（v0.1.1）输出 PASS 100%/0%/0%/100%，**与 v0.1.1 手工计算数字一致（before/after 复现）**；过程中发现并修复 cmp 子串判断 bug（"不一致"误匹配"一致"分支）。


## v0.1.1（2026-11-29）

- **问题（来源：回测 B1，v0.1 规则重放真实案例——某博主"官方基金数据整理 2.5 万条分享"推文，11 条原子声明；已脱敏归档为 examples/failure-case.md 与 success-case.md 的素材原型）**：
  1. 漏报"时效失真"（C7）：案例中"最近刚启动申报"实际申请窗口已截止约 60 天，v0.1 时间线规则只查"时序倒挂/日期含糊"，未强制比对发布时点 vs 事件截止时点 → 误判绿；
  2. 漏报"口径偷换"（C8）：案例中"覆盖率约 92.5%"的分母是作者自定集合（与官方总数相差近一半），v0.1 数字规则只复算算术 → 误判绿；
  3. 分级过严（C9）：作者自述的私人过程数据（"保存 2.5 万条"）被判红，事件陈述行未区分"公共事件仅自述"与"私人过程自述"。
- **修改（最小改动，定位到字段）**：`references/validation-rules.md` §三"时间线"行增加"截止日状态比对→黄（时效失真）"；§三"数字/统计"行增加"分母口径与官方总数不同 → 黄并强制披露"；§三"事件陈述"行拆出"私人过程/自有数据自述 → 黄（个人声明，未经独立审计）"。SKILL.md 第 3 步补"复算通过后追问分母口径"；「常见错误提示」补时间线条目。
- **验证（回测 B2，同案例集重放）**：
  - 核查命中率：**73%（8/11）→ 100%（11/11）**（基线 ≥90%，达标）
  - 漏报率：**18%（2/11）→ 0%**（基线 ≤10%，达标）
  - 误报率：0% → 0%（无回归；C9 由红修正为黄，属分级失准修复，不计误报口径）
  - 溯源完整率：100% → 100%（纪律项保持）
- **触发依据**：T1（出现未覆盖异常模式："口径偷换/子集冒充全量"与"旧闻新发/状态过期"，交叉验证矩阵无对应判定）为首要触发；T2/T3（命中率、漏报率首次越界）按"连续 2 次"规则本应仅记录观察，因 T1 同时成立且涉及核心造假手法，Owner 按保守原则提前修订。

## v0.1（YYYY-MM-DD）

- 初始案例版：按官方 skill-creator 流程创建。核心工作流七步（材料接收→声明拆解→来源溯源→跨源交叉验证→账号与传播分析→红旗分级→输出结论）；验证规则六要素（验证对象五类、证据源八项、交叉验证矩阵、红旗分级、典型坑五条、反例边界）；迭代规则五组；assets 五模板；examples 两例。
- 测试：触发测试（通过）、全流程回测 B1（暴露 2 处漏报，见 v0.1.1）、边界测试（通过）。

# 全盘复盘（overall review）与 Goal 收口

适用：尽调库达到阶段性全量（或需要对外交付整体质量结论）时，对所有**可见尽调报告**做一次冻结、分层、可复算的复盘，并产出可签字的验收结论。标准口径见 `全盘复盘验收Evals标准.md`（v1.2：四维评级、T1–T4 分层、三方交叉硬规则、H1–H10 与负样本测试）；本文是执行手册与不变量清单。

固定产物（同一目录，互相链接）：

```
manifest.json               冻结语料清单（每份可见报告一行；去重组；T1–T4 分层；重复对；例外）
scorecards.json             每份报告一行 scorecard（真值画像/营销/可落地/成果/证据引用）
calibration-log.json        两位独立盲评的校准记录（可复算 exact/adjacent/severe/加权 Kappa）
overall-evals.json          自动验收结果（H1–H10、rubric、9 项负样本注入、30 条溯源抽检）
全盘尽调复盘总结报告.md      主报告（12 章 + 附录 A/B/C）
ACCEPTANCE-SIGNOFF.md        §8.1/§8.2/§9/§11 逐项打勾的签字单
report-meta.json            跨报告主题与报告摘要（可选，但主题门禁需要）
```

## 1. 冻结 manifest（只读磁盘，脚本生成）

- 枚举**全部** `尽调报告 ｜ *.md`：包括报告子目录**与库根**（历史批次的报告可能写在库根，别漏）；以磁盘为准，不以交接文档为准。
- 逐文件记 `sha256`、字节数、标题、路径、来源 URL；冻结时间写进 `frozen_at/frozen_date`。
- 去重：按同文/同源报告组归一；每条重复成员记 `duplicate_of_report_id`（必须是 manifest 内存在的 `report_id`）、`kind`、`similarity`、`meta_delta_keys`、`old_article_republished`、`attribution_changed`；主条目只计一次。
- 对账不变量：`sub + root = visible_reports`；`unique_report_groups + duplicate_report_members = visible_reports`；`T1+T2+T3+T4 = visible_reports`；重复对数 = `duplicate_report_members`；去重台账（duplicate-ledger）组数/成员数与 manifest 的重复对可解释对账（其余为 clippings 级或单边历史）。
- 分层（同层才比较，不把 T3 与 T1 混为同一证据强度）：
  - **T1** 报告 + results + v1 台账 + semantic + final QA PASS → claim 级真值，高置信度
  - **T2** 报告 + results + final QA PASS，但缺 v1 台账/semantic（早期批次）→ claim 级按 results 字段，中置信度，标“未终检”
  - **T3** 历史报告，无 results/v1 台账/QA → 只做报告级筛查，低置信度，**不得给 claim 级精确占比**
  - **T4** FAIL / partial_fail / 暂停 / 缺 results / 内容过滤 → 单列原因，**不进主统计分母**
- 例外必须显式登记且不得洗白：暂缓项、partial_fail、缺失笔记、非剪藏行。主统计分母 = `unique_report_groups − T4`。

## 2. scorecards（每份报告一行，可复算）

- **真值画像**：T1/T2 从 `qa/<idx>.v1.json claims[].final_verdict`（或 results 字段）汇总 `supported/misleading/refuted/insufficient/unassessed/opinion/total`；T3 一律 `truth_profile.status = "NOT_ASSESSABLE：原因"` 且 `total = null`；T4 单列。
- **真实性语义**：`UNASSESSED/INSUFFICIENT` = 证据不足，**不得写成虚假/证伪**；`article_verdict`（原帖裁定）与报告 QA 分开，不混淆；观点/预测不进真假分母。
- **营销**：`marketing_share_pct = marketing_unit_count / marketing_denominator_units × 100`；分母 = 可分析句子数；`marketing_units[]` 逐条给 `line/quote/tags`；**营销可信度与营销说服力分两列独立评**（可背离）；结构标签（返佣/优惠码/课程社群/自荐软文/未披露商业关系/收益承诺/稀缺话术/权威借势）可多标签。
- **可落地**：5 类信号 steps/params/deps/risks/executable；`完美/夯实` 必须 `practicality_evidence ≥ 3` 且含 steps+risks 的真实行号与引文。
- **成果三方交叉（硬规则）**：声称结果（待验证假设）× 过程推理 × 独立外部成果证据；`完美/夯实` 必须有 ≥1 条独立外部证据与非空过程推理；仅声称=NPC；仅过程+声称最高中规中矩；`refuted>0` 或被反证 = 拉完了；冲突显式记录并按最弱证据定级。
- **证据引用**：每行 `evidence_refs[]`（report_line 带路径/行号/引文，或 v1_claim 带 idx/claim_id），关键数字、Top-N、负面点名、评级理由都可定位。

## 3. 校准（先校准，再谈 LLM 评审）

- 25–40 个分层单元 × 4 维 = 100–160 对；两个**独立盲评**评审（隔离上下文、不看生成标签，只看公开证据与评分手册）。
- 分层配额 + 层内确定性贪心覆盖四维等级；**全量中结构性缺失的等级无法抽取**时，必须在 `grade_distribution`（每维 population / sample / reviewer A / reviewer B / `structurally_absent_in_population` / `present_but_not_sampled`）与 `sample_limitations.note` 披露，不能假装达到了“每级 5–8 个”。
- 统计：完全一致 exact ≥80% **或** 相邻一致 adjacent ≥95%；`完美↔拉完了` 严重错配 = 0；线性加权 Kappa ≥0.6（建议 ≥0.7）。全部由 pairs 复算，不接受手填。
- 校准不过，不得把 LLM 评审用于全量；确定性规则评分（0 LLM）不受此限。

## 4. 主报告（12 章）

1 范围/冻结日期/方法与评级口径（分母写明）｜2 执行摘要（分维度 Top/Bottom）｜3 全量覆盖与质量分层（全量口径 vs 流程验收口径、异常/暂停/legacy 清单、重复成员清单）｜4 真实性画像｜5 营销（占比+标签+可信度+说服力两列）｜6 可落地实践｜7 成果三方交叉｜8 交叉矩阵与典型模式｜9 跨报告主题（≥5 个，每个 ≥3 份支撑 + 反例 + 置信度）｜10 行动建议（学习/选工具/做项目/避坑）｜11 局限、待补证与数据质量（冻结日期、T3 强度、已知例外、v1.2 运维/溯源/技能同步接口）｜12 附录 A 全量 scorecard 总表、附录 B 评级锚点与校准样例、附录 C 复算与数据源说明。

主题门禁：匹配 ≥3、支撑 ≥3、反例 ≥1；“声称多数但支撑 <3”直接判不通过（负样本 #9）。

## 5. 自动验收（H1–H10 + rubric + 负样本）

- 用独立脚本从磁盘重读产物复算，不信任报告自称：
  - H1 覆盖与去重｜H2 字段完整（空白=0，无法评估写 `NOT_ASSESSABLE+原因`）｜H3 真实性语义｜H4 营销可证（占比可复算、两列分开）｜H5 可落地有据｜H6 成果三角硬规则｜H7 可追溯（30 条抽检 ≥95%）｜H8 数字对账（分布合计=N，误差 0）｜H9 校准一致｜H10 限制披露
- rubric 100 分：覆盖 10 / 真实性 15 / 营销 15 / 可落地 15 / 成果 20 / 主题 10 / 溯源 10 / 呈现 5；≥85 且任一分项 ≥60%。
- 9 项负样本注入（在内存克隆里变异，不改产物）：漏报告→H1；重复算两次→H1/H8；UNASSESSED 写虚假→H3；高档成果无外部证据→H6；营销比例算错→H4/H8；可落地高档无依据→H5；结论无 idx/claim→H7；分布合计≠N→H8；主题支撑<3→主题维度 <60%。
- 30 条溯源抽检：按 report_line 行号+引文或 v1 claim_id 实际解析；≥95% 才过。

## 6. 独立评审（fresh context）

- 新上下文评审（不参与撰写）只依据：独立脚本从磁盘重算的摘要 + 报告全文；输出 `{verdict, critical[], major[], minor[], checks[]}`。
- 评审结果必须绑定当前报告 `sha256`（与独立摘要同哈希）；报告任何修改后必须重跑评审并重新绑定，否则旧 PASS 无效。
- 独立脚本另做一套不同种子/选择规则的抽检，与主脚本抽检互为对照。
- **评审模型/凭据回退（2026-12-24）**：评审 API 401/额度耗尽属于环境失败，不是报告质量结论。按顺序尝试可用后端（如 API 失败 → 全新上下文的 CLI 模型 `opencode run --model opencode/deepseek-v4.1-flash-free --format json`），**系统提示、用户消息、独立摘要、`report_sha256` 绑定完全不变**；在 `reviewer` 中记录 `model` 与 `backend`；空输出/超时重试一次；prompt 文件放工作区内（外部临时目录会被权限拒绝，`-f` 放在位置参数之后）。回退成功同样是有效 fresh-context 评审；回退失败则不得伪造 PASS / 不得沿用旧 sha 的 PASS。
- 计算机可读校验：`independent-review.json.independent_digest_file` 指向同目录 digest；`independent-review-digest.json.report_sha256 == independent-review.json.reviewer.report_sha256 == sha256(报告)`；抽检 matched == sampled（≥10）。

## 7. 漂移与再冻结（何时重跑）

- 语料/去重台账是**活的**：外部同步会新增剪藏、改写原笔记、更新重复台账，甚至在两次检查之间把「错名副本」补成真文章、把无标签文件变 `clippings`。manifest 冻结后发生这些变化时：
  1. 先跑实时扫描与状态核验（`audit_inventory.py`、`dedupe-scan --json`、`verify-state`）；确认是所有变化而非单一文件；
  2. 若只影响去重台账（无新增可见报告）：重生成 manifest → scorecards → 主报告 → `verify_overall` → 重跑独立评审（报告哈希已变）；
  3. 若有新增可见报告：重新分层/评分，再走完整验收；
  4. 每次再冻结都记录原因与差异，不静默改数。
- **ledger 组数/成员数直接写在报告里并被校验**：`verify_overall` H1 要求报告正文包含当前 `${duplicateGroups} 个重复组 / ${duplicateMembers} 个重复成员`。台账数字变了但报告没重建 → H1 立即失败。反之，只改报告不改 ledger 也是假通过。
- **再冻结完整链（2026-12-24 实测，缺一不可）**：
  `audit_inventory.py / dedupe-scan --json / verify-state` → `build_manifest` → `build_scorecards` → `build_report` → `verify_overall` → `independent_review`（重绑新报告 sha256；401 时 fresh-context 回退）→ `build_goal_manifest`（`goal-manifest.total == 实时 clippings`）→ `sync_state_counts`（从 `verify-state --json` / evals / ledger / 磁盘派生，**禁止硬编码** done/pending/skillLatest）→ `workflow-heartbeat` → `workflow-review-revision` → `verify-goal`。
- **报告与状态快照的时间一致性**：`build_report` 会引用最新 `review-revision-*.json`、heartbeat、snapshot；所以先跑 heartbeat + review-revision + sync_state_counts，再 build_report；否则再冻结报告仍引用旧 review/旧技能版本。技能版本/HEAD 更新后必须同步 `snapshot.skillLatest`，否则 G8 skill sync 失败。
- **硬编码例外会与磁盘漂移**：`verify-p3` / `reuse-evals` 的排除集合（暂缓/缺失/非剪藏）与覆盖分母必须从 `known-missing-notes.json` + `verify-state --json`（`nonClippingNotDone` / `missingNotes`）动态派生；外部同步把原非剪藏补成真剪藏后，它应进入 actionable 并补卡，而不是被旧名单静默排除。
- 全盘复盘的分母是**可见 v1 报告**；v2 复用卡/图谱的增量不自动改变本表分母，应在报告中另作旁证披露。**答复时不得把「v2 复用卡全覆盖」写成「所有文章都有 v1 尽调报告」**。

## 8. Goal 收口验收器（不变量式）

把“Goal 完成”做成可重跑的确定性脚本（`verify-goal.mjs` → `GOAL_VERIFY.json`），原则：

- **新鲜重跑**每个验证脚本（verify-state、verify-pN、verify-v2、reuse/license/graph evals、traceability、verify_overall、review-revision、远端 commit 查询），不读旧输出当证据。
- **不变量而非常量**：不硬编码报告数/资产数/节点数；用“manifest == 实时总数”“coverage covered == actionable 且 missing=0”“license ledger 每行 direct 必白名单+原文证据”“graph entities == entities.jsonl 行数”这类关系式。常量会随语料增长变成假失败或假通过。
- **每个 gate 有多条检查**（G0–G9），每条给 `pass + evidence`；`all_pass` 只能由检查聚合，不能手写。
- **反作弊**：负样本注入在内存克隆中完成；校准从 pairs 复算；独立评审绑定报告 sha256；分布合计=N；已知例外交付必须保留披露。
- **状态依赖 gate**：G0 要求 `goal-manifest.total == 实时 clippings` 且 `newUnique=0/reviewQueue=0`；G8 要求当天 heartbeat、`snapshot.skillLatest` == 技能 HEAD/版本、review-revision 当天文件 ok；G9 要求 `progress.json`/`snapshot.json` 的 `lastUpdated` 为北京时间当天且 goalClosure 完整。任何语料/ledger/技能变更后必须重跑 `build_goal_manifest`（如需）、`sync_state_counts`、heartbeat、review-revision 再跑 `verify-goal`；不要手改状态文件计数。
- 输出 `GOAL_VERIFY.json` 并在对话里逐条贴证据；`all_pass=true` 才可声明完成。

## 9. 确定性校验命令

```bash
python scripts/check_overall.py --dir <全盘复盘目录>            # 五件产物不变量校验（exit 0/1）
python scripts/check_overall.py --dir <全盘复盘目录> --json     # 机读输出
python scripts/check_overall.py --dir <全盘复盘目录> --no-strict-paths  # 合成/无原报告目录时
python scripts/check_overall.py --dir <全盘复盘目录> --qa-dir <qa目录>   # 手动指定 v1 台账目录
python scripts/check_overall.py --bundle evals/cases-overall-golden.json  # 期望 BUNDLE_OK
python scripts/check_overall.py --bundle evals/cases-overall-fail.json    # 期望每个负样本都被抓到（且触发期望错误码）
```

**脚本能力边界（`check_overall.py` 做什么、不做什么）**：

- **独立复算**：manifest 内部对账（含重复对、分层合计）、scorecards 覆盖与 ID 集合、T3/T4 语义、营销占比分子/分母、四维分布合计 = N、真值画像合计、校准 exact/adjacent/severe/加权 Kappa（从 pairs 重算并与记录比对）、grade_distribution 数值（population/sample/reviewer A/B/结构性缺失/未抽样）与 pairs 复算一致、H1–H10 记录值内部一致、rubric 阈值、负样本 9/9、抽检计数与 items 一致、报告章节/披露标记/关键数字。
- **严格模式（`--dir` 默认开启）**：manifest 中每份报告必须在磁盘存在且 sha256 等于冻结值（发现漏报告或冻结后被改动）；`evidence_refs` 必须是合法结构，report_line 需能在对应文件行解析出引文，v1_claim 需能在 `qa/<idx>.v1.json` 找到 claim_id；若目录含 `independent-review.json`，其 `report_sha256` 必须等于当前报告哈希且 verdict PASS、无 critical/major。
- **严格模式附加**：目录中缺 `independent-review.json` 即失败（IR-00）；v1_claim 引用的 `qa/<idx>.v1.json` 缺失也失败（不再静默跳过）。营销占比与校准复算的容差为 0.11 个百分点（对应一位小数的四舍五入误差，防止浮点/舍入造成假失败）。
- **不做什么**：不重新执行 H1–H10 的完整判定（这一步由工作流的 `verify_overall.mjs` 完成，本脚本只交叉核对它记录的结论与底层不变量是否自洽）；不现场生成负样本变异（负样本注入由 `cases-overall-fail.json` 的 9 个变异用例承载，脚本要求每个用例触发其声明的错误码）；不重新访问证据 URL、不判 claim 语义、不验证两位评审是否真的彼此隔离（只能核对其记录与复算一致性）、不替代独立评审。

## 10. 红线速记

- 看不到报告的层就不评层；T3 不写精确占比、不写虚假；T4 不进分母；重复只计一次。
- 证据不足 ≠ 假；原帖裁定 ≠ 报告质量。
- 校准不过不放大 LLM 评审；负样本抓不到说明验收器失效，先修验收器。
- 数字必须由冻结 manifest 复算；手改数字或“四舍五入对不上但看起来差不多”一律返工。
- 已知 partial_fail / 暂缓 / 缺失 / 非剪藏不得洗白成 PASS；但被外部同步补全的原非剪藏（如 0 字节→完整文章）应按实时扫描重新纳入行动项，不能靠旧例外名单继续排除。
- 报告/台账任一变化都会使旧独立评审 PASS 失效：必须重跑并重新绑定报告 sha256；环境 401 不豁免，走 fresh-context 回退。

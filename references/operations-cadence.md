# 运行维护与定期复盘（operations-cadence）

适用：批量、长期、多批次或多模型接力的核查任务（持续有新剪藏入库、需要交接、需要复盘与迭代）。单篇一次性核查只需 `SKILL.md` 核心循环 0→6；本文件定义长期运行不漂移的最小节奏。

## 一、节奏表

| 周期 / 触发 | 必做动作 | 产物 / 命令 |
| --- | --- | --- |
| 每篇 / 新内容入库 | 先跑 `check_duplicates.py`：同正文仅元数据变化 →「旧文章新发布」不重复全量核查；同文多账号/新链接/翻译搬运不算独立多源；有新增数字/章节的 `update_review` 或 0.85–0.98 边界进复核，不自动跳过 | `scripts/check_duplicates.py`；Duplicate Ledger / Review Queue |
| 每批开始前 | **先做语料盘点**：`audit_inventory.py` 看根 `.md` 全量构成（报告 / clippings / 无标签实质 / 空壳）；再实时去重扫描；**只有唯一新内容入队**（追加进任务队列并先备份，旧行逐字保留），入队后**二次扫描确认 `newUnique=0`**；重跑 golden/baseline evals | `scripts/audit_inventory.py`；`scripts/check_duplicates.py`（含 `name_title_mismatch` 错名警示）；`evals/README.md` 命令 |
| 每批收口 | **收口/答复前再实时扫一次**（外部同步是活的，文件可能被补全/改名/改标签）；刷新交接快照（计数、批次状态、已知失败、去重摘要、评审链接）；状态核验（基线零改动、半写 JSON=0）；跑溯源评估与工作流 Evals；已知失败/partial_fail 不得改成 PASS；**覆盖声明写清产物类型**（v1 报告 vs v2 复用卡）、分母与例外，无标签实质文章单列披露 | `audit_inventory.py`；`check_traceability.py` / 项目级 traceability evals；`references/field-lessons.md` |
| 每日（定时） | **交接心跳**：状态 + 基线 + 半写 + 实时去重新增扫描 → 更新交接文件的心跳区块与日志；不修改报告/结果/原笔记 | 见 §四 自动化模板 |
| 每周（定时） | **review-revision**：按 §三清单审计；修复文档漂移；系统性卡点触发 T1–T7；把结论写入复盘记录 | 见 §三、§五 |
| 每月（定时） | **技能迭代复盘**：对照 T1–T7、最近案例与 evals；先加用例/场景再改规则或脚本；回测通过后升版并 commit/push | `iteration-rules.md` §三；`scripts/dd_eval.py`；`assets/CHANGELOG.md` |
| 每季度首周 | 季度评审（T5）：逐条检视规则保留/修订/合并/废弃，结论写入 CHANGELOG | `references/iteration-rules.md` |
| 阶段性全量 / 对外交付时 | **全盘复盘**：冻结 manifest（含库根报告）→ T1–T4 分层 → scorecards → 双盲校准 → 12 章报告 → H1–H10/负样本/30 条抽检 → fresh-context 独立评审（绑定报告 sha256）；去重台账或语料变化后按再冻结流程重跑 | `references/overall-review.md`；`scripts/check_overall.py --dir <dir>` |

## 二、交接最低字段（缺一即交接不完整）

1. 任务队列行数、已完成数、未完成数、暂停项与已知失败（含失败原因，不隐藏）。
2. 当前批次/索引状态（in_progress / completed / partial_fail）。
3. 基线核验（`changed=0`、`missing=0`）、半写 JSON 数。
4. 去重摘要：clippings 总数、tracked、legacy 覆盖、`newUnique`、重复成员/复核队列、旧文新发数；以及**根目录 `.md` 构成**（报告 / clippings / 无标签实质 / 空壳——`audit_inventory.py`）。
5. **产物覆盖口径**：v1 报告覆盖（当前流程唯一 + legacy）与 v2 复用卡覆盖（actionable 分母、covered/missing、例外分类：deferred / duplicate_member / missing_note / non_clipping / unexplained=0）；无标签实质文件清单与用户决定（纳入/忽略）；不得用一类产物冒充另一类。
6. 最新复评链接：溯源评估、review-revision 报告、技能版本与提交号、定时自动化登记；有 backend/reviewer 回退或 hash sync 时列留痕文件。
7. 红线：原笔记绝不改/移/删；每条证实/证伪必须有本次实际访问成功 URL；失败 URL 不写成证据；不把限流当源站失败；BLOCKED 不改写成 SUPPORTED。

## 三、review-revision 检查清单（每周至少一次，或每 2–3 批一次）

- [ ] **状态**：队列计数与磁盘一致；基线零改动；无半写 JSON；可见报告计数可解释。
- [ ] **回归**：脚本测试全绿（`dd_eval` golden 全部达标、baseline-fail 仍越界；`python -m compileall -q scripts`）。
- [ ] **新增与去重**：`audit_inventory.py` 已跑（无标签实质文件已披露/决定）；实时扫描 `newUnique=0`（或有新增已入队并备份）；content-index 与 clippings 总数一致；重复组均有 ledger 记录；`check_duplicates.py` 无未处理的错名副本警示；apply 后二次扫描幂等。
- [ ] **交接一致性**：交接文件里的行数/完成数/待办数/报告数/去重摘要与实际一致；无残留的旧批次 paused 文本、旧日期、旧 Evals 版本。
- [ ] **产物覆盖**：v1 报告 vs v2 复用卡分开写；`coverage.missing=0`、`unexplained=0`；例外（deferred/missing_note/non_clipping）有登记且来自磁盘派生（不是硬编码名单）。
- [ ] **QA 例外**：已知 fail/partial_fail 有登记，不静默改 PASS；新增 fail 必须当场定位。
- [ ] **溯源评估**：决定性裁定（SUPPORTED/REFUTED/MISLEADING）硬违规 = 0；证据 URL 访问失败均走 G2 阻断/人工复核 warning；旧格式报告按层分开，不混入高精度统计。
- [ ] **技能同步**：技能仓库工作区干净、无未推送提交；技能版本/提交号与工作流快照同步（`snapshot.skillLatest`）。
- [ ] **自动化**：交接心跳、每周 review-revision、每月技能迭代 3 个定时任务均在册且上次运行成功。
- [ ] **再冻结**：若语料/ledger 变化：manifest/scorecards/report/verify_overall/独立评审（重绑 sha256）/goal-manifest/状态快照/heartbeat/verify-goal 全链已重跑；报告内无损留痕（backend switch、hash sync）。
- [ ] **文档**：规则/标准/复盘报告互链有效；过期数字与旧版本号已清理。

## 四、定时自动化最小配置（若宿主支持定时任务）

| 任务 | 建议触发 | 动作 |
| --- | --- | --- |
| 每日交接心跳 | 每天 08:45（本地时区） | 运行只读状态核验 + 实时去重扫描；写心跳 JSON/日志并更新交接文件 `AUTO-HEARTBEAT` 区块；异常时标红 |
| 每周 review-revision | 每周一 09:00 | 按 §三清单运行；修复文档漂移；系统性卡点按 T1–T7 进入迭代 |
| 每月技能迭代复盘 | 每月 1 日 10:00 | 跑 evals、检查最近案例重复卡点、更新 SKILL/references/evals/CHANGELOG 并提交推送 |

定时任务不可用时必须退化：每批收口仍执行 §二交接 + §三清单，并在复盘记录写明“定时不可用”的补偿日期与执行人；不得以“等定时任务”为由跳过交接或复盘。

## 五、溯源评估（Traceability Evals）红线

- 每条 **SUPPORTED / REFUTED / MISLEADING** 必须有至少一条「本次实际访问成功 URL + 非空且非 `UNKNOWN` 的 quote」证据。
- 访问失败 URL（`throttled`/`access_blocked`/`not_found`/`source_down`/`mismatch`/`login`/`shell`/`unknown`）只进失败记录与待补证，不得当作证实/证伪证据；对应 claim 必须 G2 阻断或人工复核。
- 同一 claim 的多条证据不得用同一 URL 重复登记凑多源；矩阵行数、claim id 与结论必须一一对应。
- 用 `scripts/check_traceability.py <claims.json>` 做确定性审计：硬违规退出码 1；非决定性 claim 无证据、证据 URL 不可达、quote 缺失等计入 warning。改规则后必须同时跑 `evals/cases-traceability-golden.json`（期望退出 0）与 `evals/cases-traceability-fail.json`（期望退出 1）。

## 六、技能迭代的最低门槛

1. 触发：满足 `references/iteration-rules.md` T1–T7 任一条件（含定期复盘发现的交接/自动化/版本漂移）。
2. 先证据后改动：把失败场景/字段定位写入复盘记录，能加自动用例就先加用例（golden 或 traceability/fail case）。
3. 最小改动 + 回测：`evals/` golden 全达标、baseline-fail 仍越界、traceability golden/fail 退出码符合预期；`python -m unittest discover -s evals -p "test_*.py"` 通过（`audit_inventory` / `check_duplicates` 回归）；`python -m compileall -q scripts` 通过。
4. 升版：CHANGELOG 追加“问题→修改→验证（before/after）”；commit 并 push；工作流快照写入技能版本/提交号。
5. 无证据不制造改动：复盘可以得出“本次零变更”结论，但必须留痕。

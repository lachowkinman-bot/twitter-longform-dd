# 实战问题与解决方法沉淀（field lessons）

> 来源：2026-12-24 批量增量 + 收口复查（真实语料两波外部同步）。全部问题已固化为规则、脚本或回归用例；遇到同类信号先查本文件，再按链接落到 `operations-cadence.md` / `overall-review.md` / `reuse-v2-workflow.md` / `portability-and-environment.md`。

## 1. 语料口径：只数 clippings 会漏掉「语料外文章」

- **症状**：被问「只新增 N 篇？其他不重复文章都完成尽调并输出报告了吧？」时，只按 `tags: clippings` 回答。实际根目录还有无标签 `.md`；并且「完成」混着两种产物：v1 逐条核查《尽调报告》与 v2 复用尽调卡。
- **根因**：根目录 `.md` = 报告文件 + clippings + 无标签文件；工作流只处理带 `clippings` 标签的剪藏。无标签的实质文章（人工保存/其他工具生成）不会被扫描、不会被报告，静默消失。
- **解决**：回答「新增/完成/覆盖」前先跑 `scripts/audit_inventory.py`：
  ```bash
  python scripts/audit_inventory.py --vault <库根> --remaining <remaining.tsv> \
    --reuse-dir <reuse/reuse> --duplicate-ledger <duplicate-ledger.json> --deferred <暂缓idx>
  ```
  输出：根 `.md` 构成（根报告 / clippings / 无标签实质 / 无标签空壳）、队列 done/notDone/pending_clippings、复用卡覆盖率与 `unexplained`、`warnings`。
- **答复纪律（必须同时满足）**：
  1. **新增 N 篇** = 文件增量 − 重复副本（每份重复说明去向）；唯一新增入队后二次扫描 `newUnique=0`；不要把空壳/仅链接文件算成文章。
  2. **完成/覆盖必须带产物类型**：v1《尽调报告》≠ v2 复用尽调卡，禁止用「复用卡全覆盖」冒充「都有尽调报告」。
  3. **无标签实质文章单列披露**（文件名、大小、发现时间），问用户是否纳入；不得默默算作已覆盖。
  4. **例外逐项列**：`deferred`（暂缓）/ `duplicate_member`（重复成员由主条目承接）/ `missing_note`（已登记缺失）/ `non_clipping`（空壳/仅链接历史行）/ `unexplained`（必须为 0）。
- **真实判例（2026-12-24 最终口径）**：根目录 1086 个 `.md` = 根报告 29 + clippings 1055 + 无标签实质 2（AgentMore、Manus，语料外）；clippings 1055 = 唯一内容 998 + 重复成员 57；v2 复用卡 998 张覆盖 actionable **601/601**（missing=0）；v1 可见报告 418 篇只覆盖约 396 篇唯一 clippings（69 当前流程唯一 + 327 legacy），其余 601 篇只有 v2 复用卡、没有 v1 逐条核查报告。

## 2. 外部同步是「活的」：结论必须带时点，收口前再扫一次

- **症状**：当天上午已入队 15 篇 + 完成全盘再冻结，复查时发现 18:58–19:05 外部同步又改写了 6 个文件：3 份错名副本被补成各自真实文章、0 字节文件补全并更名、无标签旧文变成带 `clippings` 的完整文章。clippings 1053→1055、`newUnique` 0→4、`duplicateMembers` 60→57、`groups` 58→56。
- **根因**：外部同步（剪藏插件/云端）与尽调流程并发；任何「已冻结」「已完成」都会瞬间过期。旧快照不能作为当前事实。
- **解决**：任何交付/答复/commit/verify 前重跑 `audit_inventory.py` + `dedupe-scan --json` + `verify-state`；发现 changed 就重新走 S0→apply→prep→wave→license→graph→evals→（若 ledger 变化）再冻结链；答复中写明「截至 <时间> 实时扫描」。新增的「无标签旧行变真剪藏」要补 prep/卡（如 idx438），并把原缺失/更名旧行登记 `known-missing-notes.json`（如 idx433 supersededBy 699）。

## 3. 错名副本会抢占主条目：主条目选择优先「文件名与 title 一致」

- **症状**：同一正文被同步成多个文件名（个别文件名来自另一篇文章，如 `木渡川…Orca…md` 正文是 yan5xu 文章）。只按路径序选主条目会让错名副本成为 primary 进入 `remaining.tsv`，后续报告/索引标题全错。
- **解决**：`dedupe-scan.mjs` 选主条目时，**未 tracked 且组内无人工判定**的重复组优先文件名与 frontmatter title 一致的成员（`filenameTitleMatch`，有 `s0-manual-decisions.json` 判定的组保持历史选主，避免打乱裁定）。`scripts/check_duplicates.py` 输出 `name_title_mismatch` / `a_name_title_match` / `b_name_title_match` 供 S0 复核。阈值（0.98/0.85）不变；入队后核对 `remaining.tsv` 新行文件名。回归见 `dedupe-scan.test.mjs` 2 项（总 87/87）。

## 4. 入队后必须二次扫描确认幂等

- **症状**：`--apply` 首次打印的 `summary.newUnique` 仍是入队前值（15 / 4），而 `tracked` 已增加；容易误判「还有残留未入队」。
- **解决**：以第二次 `dedupe-scan --json` 的 `newUnique=0` 为准；核对 `remaining.tsv` 行数 = 旧行数 + appended 数、备份文件存在、appended idx 与预期一致。首次 apply 摘要的 `newUnique` 只作入队前快照，不作残余判断。

## 5. 凭据/模型失败 ≠ 内容失败：后端回退与空提交

- **症状**：`DEEPSEEK_API_KEY` 401 invalid、opencode-go `api_key_expired`；批量波次 3 次尝试都失败、零提交、$0；独立评审 API 401。
- **解决**：
  - 401/配额/超时是**环境失败**，不是源站失败、不是文章质量问题；记录失败原因，不写成 PASS、不产生半写文件。
  - 回退到可用后端：`opencode run --model opencode/deepseek-v4.1-flash-free --format json`（2026-12-24 实测可用；成本 $0），用同一批 ids 开新 wave 重跑，并在 runlog/run-manifest 记录 backend switch（日期/原因/from→to/模型/成本）。
  - CLI 细节：消息作为位置参数放前，`-f <prompt文件>` 放后（yargs 数组参数顺序）；**prompt 文件必须放工作区内**（系统临时目录会触发 external_directory 权限拒绝）；空输出/超时重试一次再换后端。
  - 独立评审同样可回退：同一 `sys/userMsg`、同一 digest、同一报告 sha256 绑定，记录 `reviewer.model` 与 `backend`；环境失败不改变裁定标准。
  - 失败尝试保留在 `waves.jsonl` 作 FAIL 记录；验证 `rollback dry-run` 证明失败波次零泄露（`committed>0` 的 FAIL = 0）。

## 6. 台账变化 → 再冻结链；报告里的旧计数会让 H1 直接失败

- **症状**：duplicate-ledger 从 58 组/60 成员变为 56 组/57 成员（外部同步把 3 份副本改成真文章），而全盘复盘报告文字仍是旧组数/成员数 → `verify_overall` H1 `ledgerOk=false`；报告改后旧独立评审的 sha256 绑定失效。
- **解决**：完整再冻结链（缺一不可）：
  `build_manifest → build_scorecards → build_report → verify_overall → independent_review（报告 sha256 重新绑定）→ build_goal_manifest（goal-manifest.total == 实时 clippings）→ sync_state_counts（从 verify-state --json / evals / ledger / 磁盘派生，禁止硬编码）→ heartbeat → review-revision → verify-goal`。
  报告与状态快照必须引用最终 review-revision / heartbeat；`snapshot.skillLatest` 必须等于技能仓库当前版本与 HEAD（否则 G8 skill sync 失败）。
- **硬编码例外是雷**：`verify-p3` / `reuse-evals` 曾把例外集合写成 `['2','644','433','438']`。外部同步把 idx438 变成真剪藏后，它仍被排除在覆盖分母外（actionable 600 而非 601）。改为从 `known-missing-notes.json` + `verify-state --json`（`nonClippingNotDone` / `missingNotes`）+ `deferred` 派生，验证器才与磁盘一致。

## 7. 历史哈希同步（外部改写已处理原笔记）

- **症状**：外部同步改写已产出复用卡的原笔记（如 idx698 4993→4845 chars）；prep 重建后 `reuse-validate` 报 `source_hash does not equal prep sha256`。
- **解决**：对比当时 wave prompt 里的 pack 与重建 `prep/<idx>.pack.md` 逐行；若仅 header 的 sha256/chars 变、选行正文逐字一致 → 同步 `reuse/<idx>.json.source_hash` 为新 prep sha → 写 `idx<idx>_hash_sync.json` 留痕（old/new/lines/chars/compare/note）→ 重跑 render/index/graph/evals/verify。判定不变，不静默改数。

## 8. 收口前一句话检查表

- [ ] `audit_inventory.py`：根 `.md` 构成、无标签实质、pending clippings、覆盖与 `unexplained=0`
- [ ] `dedupe-scan --json`：`newUnique=0`、`reviewQueue=0`，摘要与 remaining/ledger 一致
- [ ] apply 后二次扫描幂等；备份与 appended idx 记录在案
- [ ] prep 覆盖 = clippings 总数；`over_budget=0`
- [ ] wave：FAIL 尝试零提交；backend switch / empty-output 重试有留痕
- [ ] license：`unknown_queue=0`、`misjudge=0`；graph/ontology 0 dangling/secret
- [ ] tests + dd_eval/traceability/reuse/overall evals + verify-pN/verify-state
- [ ] ledger 变化 → 再冻结链 + 独立评审重绑 + goal-manifest + state sync + verify-goal
- [ ] 答复中：时间点、产物类型（v1 报告 vs v2 卡）、分母、缺口、无标签实质文章披露

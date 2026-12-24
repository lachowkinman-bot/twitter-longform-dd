# 复用导向尽调 v2（reuse-oriented DD）工作流参考

> 本文件是 twitter-longform-dd 的 **v2 复用导向扩展**：在原有「真假核查（v1）」之外，把同一批 X 长文编译为可检索、可溯源、可复用的资产。
> 与 v1 的关系：v1 文本/报告/results/qa **不被覆盖**；v2 产物落在独立目录（`reuse/`），由确定性脚本 + 少量 LLM 语义分析组成。
> 本技能包只带 v2 的规则参考与确定性校验器 `scripts/check_reuse.py`；完整流水线脚本在尽调工作目录的 `reuse/*.mjs`（同源实现，见各条注释）。

## 1. 流水线 S0–S9

| 阶段 | 做什么 | 确定性 / LLM | 产物与门禁 |
| --- | --- | --- | --- |
| S0 入队审核 | 新剪藏先去重（`check_duplicates.py` / 工作目录 `dedupe-scan.mjs`），人工审核后才进入 `remaining.tsv` 追加 | 确定性 | 备份 + 幂等追加；未审不自动入队 |
| S1 预处理 | 每篇原文压缩为 `prep/<key>.json` + `prep/<key>.pack.md`（保留行号、候选句、URL、代码、数字） | 确定性（0 LLM） | prep-pack ≤4000 tokens；显式 `[TRUNCATED]` 标记；双预算（≤45% 原文字符） |
| S2 URL 缓存 | 从 prep 收集候选 URL 入库，后续按需抓取并缓存 | 确定性（0 LLM） | `cache/candidates.json`；同 URL 有效期内不重复抓取 |
| S3 许可审计 | LICENSE 白名单 + 证据校验；不确定 → `reference_only` / `unknown_needs_check` | 确定性（0 LLM） | `license/license-ledger.jsonl`；`commercial_ok` 必须白名单 + LICENSE 原文证据，误判必须为 0 |
| S4 分流 Triage | 读 prep-pack 判断内容类型、复用价值（0–5）、Skill 候选、验证深度 | 低成本 LLM（≤1 次） | `triage/<idx>.json`（triage-v1） |
| S5 复用分析 | 抽方法 / 代码资产 / 应用蓝图 / Skill 候选 / 可复用逻辑 / 本体实体与关系 / 未核项 | LLM（标准模式合计 ≤2 次/篇） | `reuse/<idx>.json`（reuse-v1）；每项带 `source_spans` 或 `evidence_refs` |
| S6 复用卡 + 总览 | 脚本渲染 7 区块复用卡与索引/dashboard | 确定性（0 LLM） | `reuse-card/<idx>.md` 7 区块 100%；`index/reuse-index.md|json` + `reuse-dashboard.html` |
| S7 Skill 蒸馏 | 仅对 `longform_to_skill=run` 且通过许可/价值门槛的候选，用 `longform-to-skill` v1.4.7 编译 | LLM 填骨架 + 确定性三闸门 | 三闸门 exit 0（lint / ground-check / license-scan）+ A/B 达标 + NOTICE/署名；受版权原文 grounding 放包外 |
| S8 图谱/组合 | 本体实体/关系合并去重、schema 校验、查询 golden、互补组合（LLM 仅验证 top K） | 脚本为主 | `graph/{entities,edges}.jsonl`、`graph.json`、`combinations.json`；schema/溯源 100%；每条组合有证据与缺口 |
| S9 复盘/运维 | token ledger 汇总、reuse/license/graph evals、心跳与 review-revision | 确定性（0 LLM） | `REVIEW_OK`；回归不退化；质量/token 指标入周报 |

## 2. 契约要点（reuse-v1 / triage-v1）

- `triage`：`content_type` ∈ methodology|code|skill|opinion|soft_ad|news|list|tool_release|report|other；`reuse_value` 0–5；`skill_candidate` ∈ high|medium|low|none；`priority` 1–5；`depth` ∈ standard|deep|skill；`candidate_items` ≤6；`uncertain`；`reason`。
- `reuse` 顶层：`idx, schema_version="reuse-v1", source_hash="sha256:<64hex>", triage{value_score,skill_candidate,depth}, summary{one_liner,verification_status,risk_flags}, methods[], code_assets[], app_blueprints[], skill_candidates[], reusable_logic[], combinations[], ontology{entities[],relations[]}, unverified[]`。
- 溯源：每个 method / reusable_logic 至少 1 条 `source_spans`（`L12` 或 `L12-L20`，a≤b 且不超原文行数）；无证据写 `unverified`，**不得编造**。
- 许可红线（硬）：
  1. 文章正文默认受版权保护；`allowed_use` 默认 `reference_only`，不确定写 `unknown_needs_check`。
  2. `commercial_use: "commercial_ok"` 必须同时满足：license ∈ 白名单 `MIT / Apache-2.0 / BSD-2-Clause / BSD-3-Clause / ISC / Unlicense / CC0-1.0`，且 `license_evidence` 为已核 LICENSE 原文的实质证据（含“未核/NOASSERTION/unknown”一律判违规）。
  3. GPL/AGPL/LGPL、无 LICENSE、许可不明 → 只能 `reference_only`；文章称 MIT 但未见 LICENSE 原文 → `commercial_use: "unknown"`。
  4. Skill 产物不得照抄原文大段措辞（`license-scan` 逐字重合 ≤5%）；受版权原文的 `grounding.json` 放技能包外、不随技能分发；保留 `longform-to-skill` Apache-2.0 NOTICE/署名。
- token 纪律：prep-pack ≤4k tokens；单篇分析输出 JSON ≤2.5k tokens；标准模式 ≤2 次 LLM 调用/篇；确定性阶段（S0–S3、S6、S8、S9）LLM calls = 0；每批写 `telemetry/token-ledger.jsonl`（idx, stage, schema_version, model, input_chars, output_chars, llm_calls, result, decision…）。
- 复用卡 7 区块：一眼看懂 / 可复用方法论 / 代码资产与应用蓝图 / Skill 候选 / 可复用逻辑 / 未核与风险 / 来源与许可。

## 3. 确定性校验器：`scripts/check_reuse.py`

```bash
# 校验真实复用卡（可带配对 triage）
python scripts/check_reuse.py --dir <reuse_dir> --triage-dir <triage_dir> [--json]
# 评测用例包（golden 应全部 valid；fail 应有违规）
python scripts/check_reuse.py --bundle evals/cases-reuse-golden.json   # 期望 exit 0
python scripts/check_reuse.py --bundle evals/cases-reuse-fail.json     # 期望 exit 1
```

检查内容：顶层字段完整性（不允许未声明字段）、枚举/模式、`source_hash`、`source_spans` 格式、method/reusable_logic 非空证据、ontology 实体/关系枚举与无悬挂引用、triage↔reuse 一致性、许可红线（`commercial_ok` 白名单 + 实质证据）。
说明：这是轻量确定性闸门，与工作目录 `reuse-validate.mjs` 的完整 JSON-Schema 校验互补；不是完整 JSON Schema 实现。

## 3.1 批处理实操 Gotchas（实战沉淀）

- **`--ids` 必须逗号分隔**（如 `--ids 71,72`）：多数批量运行器只取该参数后的第一个值，空格分隔的 `--ids 71 72` 只处理 71，且波次输出仍可能显示 ok。每次跑完必须核对波次 JSON 的 `ids` 数组与预期条目一致。
- **错名副本/主条目选择（2026-12-24）**：同一正文可能被外部同步写成多个文件名（个别文件名来自另一篇文章）。未 tracked 且组内无人工作判定的重复组，选主条目应优先「文件名与 frontmatter title 一致」的成员；有 `s0-manual-decisions.json` 判定的组保持历史选主。`check_duplicates.py` 输出 `name_title_mismatch` 与 `a/b_name_title_match` 供 S0 核对；入队后核对 `remaining.tsv` 新行文件名。阈值 0.98/0.85 不变。
- **`--apply` 后必须二次扫描**：首次 `--apply` 打印的 `summary.newUnique` 可能仍是入队前值（例如 15/4），而 `tracked` 已增加。判断是否有残留以第二次 `dedupe-scan --json` 的 `newUnique=0` 为准；同时核对 remaining 行数 = 旧 + appended、备份文件、appended idx。
- **外部同步是活的**：处理/收口期间文件可能被补全/更名/改标签（错名副本变成真文章、0 字节变成完整文章、无标签变成 `clippings`）。S0 与收口前都要再跑 `audit_inventory.py` + `dedupe-scan --json`；已入队的历史非剪藏行变成真剪藏时要补 prep/卡，旧路径缺失登记 `known-missing-notes.json`；已产卡的笔记被改写要做 hash sync（对比旧 prompt pack 逐行，只变 header sha/chars 才同步 `source_hash` 并留痕 `idx<hash>_hash_sync.json`）。
- **后端/凭据失效不是内容失败（2026-12-24）**：直连 API 401 / CLI 凭据过期时，保留 FAIL 空提交记录、停波、换可用后端（如 `opencode run --model opencode/deepseek-v4.1-flash-free`）用新 wave 号重跑；prompt 文件放工作区内、`-f` 放在位置参数后；记录 backend switch（见 `portability-and-environment.md` §七）。独立评审与许可 API 同法处理。
- **验证器例外不要硬编码**：暂缓/缺失/非剪藏名单与覆盖分母从 `known-missing-notes.json` + `verify-state --json` 动态派生；外部同步把原非剪藏补成真剪藏后要进入 actionable 并补卡（否则 coverage 分母偏小）。
- **S0 审核先分同一文件 vs 他文重复**：索引里同路径的 `new_pending` 条目只是同一份尚未入队的文件，不是与别的文章的重复；真正的重复判定看他文同 `source_url/title/published` 或正文相似度。
- **外部同步会改写已处理原笔记**：prep 重建后若 `source_hash` 失配，先对比运行时 prompt 的 pack 正文与重建 pack 是否逐行一致；一致则只同步 reuse JSON 的 `source_hash` 并重渲染，同时留痕（旧/新哈希、行数、字符数、对比结论），不得静默改判定。
- **波次后全链复验**：每波后至少 `reuse-validate --all`、`reuse-evals`、`license-evals`、`graph-evals`；新增代码资产若 `unknown_queue>0`，先逐条读 LICENSE 原文核验，不得默认 commercial_ok。

## 4. 图谱与组合（S8）

- 节点/边记录必须符合 `ontology-v1` 记录契约：稳定 ID、`schema_version="ontology-v1"`、`provenance{idx, source_url, span, evidence_refs(≥1)}`、`allowed_use`、`confidence`、`updated_at`；不把原文全文/凭证放进图。
- 确定性检查：schema 100% 通过；无悬挂/孤立边；每个 idx 可回指 `reuse/<idx>.json`；`no secrets`。
- 查询 golden 必须全过（实体/类型/搜索/许可/邻居/组合/缺失路径）；图谱可确定性重建（同输入同输出）。
- 互补组合：基于共享 Topic/Problem/UseCase、跨来源 requires/depends_on 互补、共享依赖、蒸馏 Skill 共享主题生成候选；**LLM 只验证 top K**；全部组合必须带证据（边/文档 ID）与缺口说明；`allowed_use=reference_only`。

## 5. Skill 蒸馏（S7）与 A/B 门槛

- 只蒸馏 `longform_to_skill=run`、`scope_warning=false`、triage `skill_candidate=high`、`reuse_value≥4`、`priority≤2` 的候选；vendor `longform-to-skill` v1.4.7 代码**不得修改**，适配器只编排。
- 路线仲裁：脚本路由 `confidence=low`/`scopeWarning` 时必须读前 2 个切片人工仲裁，并在报告写明「脚本路由 / 裁决 / 依据」。
- 三道闸门全部 exit 0：`lint-skill.mjs`（结构、frontmatter、死文件）、`ground-check.mjs`（claims 词法溯源，span 必须落在单个 chunk 内且 term 原文命中）、`license-scan.mjs`（逐字重合 ≤5%）。
- A/B 门槛（协议）：`pass_rate delta > 0`；盲评相对增益 ≥15%（否则触发冗余预警需重构）；触发召回 ≥80%；误触发 = 0。A/B 必须双组隔离（with_skill 挂载技能全文；baseline 只给通用助手提示，不给任何技能/画像线索），盲评比较器只看无标签的 A/B 文本。
- 人工审核：首批 3–5 个 Skill 生成复核包（`REVIEW-PACKET.md` + `review-status.json`）；**正式发布/推送技能仓库前必须用户人工签字**。

## 6. 失败模式与回滚

| 现象 | 处理 |
| --- | --- |
| 校验失败 / 悬挂关系 | 不落盘；修 LLM 输出或补 schema 数据后重试；已落盘条目可通过波次回滚脚本按 wave 清理（只删该波、不覆盖旧报告） |
| commercial_ok 无原文证据 | 一律降为 `reference_only` / `unknown_needs_check` 并进 license unknown 队列；绝不为了让报告好看而标 commercial_ok |
| prep-pack 超预算 | 截断并标 `[TRUNCATED]`，用 `--lines` 做有界补充阅读，不读全文 |
| A/B 未达标 | 先修测试题面（不得泄露技能术语/触发短语），再改一处技能文本（如明确「先问后给」输出契约），保留迭代报告并重跑 |
| 免费模型额度耗尽 | 切换可用模型前记录 `run-manifest.json`（模型/理由/参数/脚本哈希），继续用 token-ledger 记录调用与成本 |
| 图谱/组合回归 | 加 golden/负样本 fixture，修规则后确定性重建；不改阈值掩盖 |

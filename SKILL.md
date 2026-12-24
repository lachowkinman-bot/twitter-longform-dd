---
name: twitter-longform-dd
description: Use when 用户要核查推特/X 长文、推文串或截图转述是否属实、造假或夸大（fact-check、辟谣求证、来源溯源、作者身份与传播异常）；发来推文链接/截图要求判断真假、可信度或"尽调"时适用；纯观点、玩梗、讽刺不判真假。批量/长期运行、复用导向尽调（方法论/代码资产/Skill 候选/许可/本体图谱/组合）、全盘复盘（分层评分/校准/H1–H10/Goal 收口）、语料盘点与覆盖口径对账（新增/重复/无标签文件，v1报告 vs v2复用卡）或模型/评审凭据失效回退与再冻结亦适用。English: X/Twitter longform fact-check & reuse-oriented due diligence (evidence traceability, red/yellow/green flags, reuse cards, ontology graph, skill distillation, overall review, corpus coverage audit, backend/reviewer fallback, re-freeze re-review; Apache-2.0; attribution required for non-author distribution or commercial use).
license: Apache-2.0
compatibility: >-
  必需 Python ≥3.8（scripts/ 十二脚本均为标准库实现，无第三方包）。可选 curl、浏览器自动化、代理与登录态，
  缺失时按 references/portability-and-environment.md 降级；运行时以 scripts/probe.py 探测为准。
metadata:
  requires:
    bins: []
    anyBins: ["python3", "python"]
    env: []
  optional:
    bins: ["curl"]
    env: ["ARCHIVE_API_TOKEN", "HTTPS_PROXY", "HTTP_PROXY"]
---

# 推特长文尽调（twitter-longform-dd）

对推特长文做可溯源的事实核查：每条"证实/证伪"必须有实际访问过的 URL 支撑，查不到就写"无法证实"。观点不判真假，只认事实与数据。

## 边界与纪律

- **适用**：X 长文（Article）、推文串、带转述的截图、"某博主说 X 是否属实"类请求。**不适用**：翻译/润色/写代码等非核查任务，不要套用本流程。
- **适用（v2 复用扩展）**：在真假核查之外，也支持复用导向尽调（抽取可复用方法论/代码资产/Skill 候选/许可边界/本体图谱与互补组合）；细则见 `references/reuse-v2-workflow.md`，确定性校验用 `scripts/check_reuse.py`。
- **适用（全盘复盘扩展）**：库达到阶段性全量或要交付整体质量结论时，做冻结、分层（T1–T4）、可复算的全盘复盘与 Goal 收口；细则见 `references/overall-review.md`，确定性校验用 `scripts/check_overall.py`。
- **不进矩阵**：satire/玩梗、纯观点（"我觉得""用惯了真舒服"）、作者明确标注的推测/想象——只记入可信度观察，不判红绿。
- **纪律**：①绝不修改用户原文，只新建输出文件；②禁编造 URL 或凭记忆断言，每条结论附实际访问成功的链接；③剥离情绪，只认数据。实时事件结论标注"核查时点 = <日期>"。
- **版权/DMCA/风控合规（硬红线，细则见 `references/compliance-and-dmca.md` 与仓库 `COMPLIANCE.md`）**：仅用公开可访问页面、web.archive.org 公开快照、或用户主动提供且有权使用的材料；**不绕过登录墙/付费墙/验证码/访问控制，不要求/不收集 cookies 或平台登录态**；不批量爬取、遵守 robots/站点条款/`retryAfter`；报告/复用卡/图谱/仓库只含来源链接+事实性元数据+**最小必要短引文**+自写分析，不转载全文/大段原文/真实图片音视频，受版权 grounding 放包外；凭据脱敏只写类型与位置；与 X Corp./Archive 无隶属关系；收到版权投诉按 `COMPLIANCE.md` 48 小时内下架处置。
- **参数**：无特殊偏好时用 `assets/config.example.json` 默认值；影响结论的参数（输出语言、是否查 Archive、严格度）缺失时先问用户一次，问不到用默认并在报告头注明。

## 核心循环（0→6；每步先跑脚本，语义判断由你补）

### 0 建档
先运行 `scripts/probe.py`，经 `scripts/present.py probe <文件或->` 压缩为档位摘要贴进报告头，填 `assets/host-env-checklist.md`；`blocking` 非空则停脚本化步骤按补装指引处理（档位/降级细节见 `references/portability-and-environment.md`）。收四类输入：推文本体（链接/截图/粘贴文本，截图必须看图核字）、作者账号、传播数据、用户具体问题。材料不全就按现有材料做，并在待补证清单列缺口。若提供多篇/多账号文本或同一文章的新链接，先运行 `scripts/check_duplicates.py`：同正文仅元数据变化 → 标「旧文章新发布」、引用原核查不重复全量核查；有新增事实才按更新处理；重复正文不得当独立来源。**批量/多篇/长期运行**（新剪藏持续入库、需要交接或复盘）同时读 `references/operations-cadence.md`：仅唯一新内容入队、重复只记台账；按该文件节奏做交接、review-revision 与溯源 Evals。

### 1 拆解
运行 `scripts/extract_claims.py --file <原文文本>` 拿 URL/数字/日期/@提及清单，再语义归类为原子声明（数字/统计、事件陈述、引用转述、因果推断、身份自述），填 `assets/claim-decomposition.md`。一句多数字拆多条（如增量、增幅各一条）；观点句、情绪句不进表。

### 2 溯源
每条事实声明找一手证据（官方通告、原始论文/报告、被引用方原页）；引用链接必须点进去确认是"同一件事"——**引用源存在 ≠ 支持该声明**。运行 `scripts/archive_urls.py <url>` 查快照与改动史。
每 URL 记录 `evidence_checked_at`、`access_status`（`ok`/`not_found`/`access_blocked`/`throttled`/`login`/`shell`/`source_down`/`unknown`）、`failure_type`（`http_4xx`/`http_5xx`/`rate_limit`/`timeout`/`dns`/`tls`/`login_wall`/`app_shell`/`mismatch`/`other`）。

- `429`/`403`/`503`/`timeout`/Jina 限流/登录墙/应用壳只能记 `throttled`/`access_blocked`/`login`/`shell`；**不等于** `source_down`/`not_found`，也不等于"内容与转述不符"。判"原文不存在/404/源站失败"须直连 + Archive + 单路重试（+原站搜索）确认。
- 失败先降并发为 1 重试、尊重 `retryAfter`；可改走 Archive/权威转述。**不删 URL 绕过、不把失败写成证据、不把限流写成源站失败、不把访问失败当作转述不符。**`access_blocked`/`throttled`/`unknown` 的 claim 只能存疑或按其他证据着色。

### 3 验证
每条核心声明至少两独立来源（官方原文 + 权威转述，或两个互不引用的独立方）。**进入本步前必读 `references/validation-rules.md`** 的交叉验证矩阵（分级口径以其为准）。数字必跑 `scripts/check_numbers.py`（`growth`/`coverage`，含分母口径警告）、时间必跑 `scripts/check_dates.py`（三时点比对），不要手算；脚本 JSON 结论直接进矩阵，语义解读（是否故意包装）由你补写。复算通过后追问分母：官方总数还是作者自定集合，口径不同必须披露。

### 4 账号与传播
身份自述找独立佐证（机构官网、同名账号、公开记录），查不到写"未经独立证实"（不算造假也不算背书）。文末导流记利益相关性，有返佣证据才升级"利益输送"。传播异常查粉丝/阅读失配、空壳转发、同一文案多账号分发；无时间序列时标"快照值，无法判断买量"。

### 5 红旗分级
**红** = 核心事实无法交叉验证或与一手来源直接矛盾；**黄** = 单源可证但有异常（时间线矛盾、口径含糊、自述无佐证）；**绿** = 多源一致且可溯源。整体取最坏：任一核心声明为红 → 整体至少黄并点名该条。细则见 `references/validation-rules.md`。

### 6 输出与对账
产出：①核查报告（矩阵：声明｜归类｜结论｜置信度｜证据 URL，＋账号可信度＋传播异常＋红旗分级＋待补证清单，格式对齐 `assets/red-flag-record.md`）；②给用户的三句话结论（数据可靠性、内容性质：信息转述/软广引流/真假掺半、使用建议）。文件名 `<原推文标识>-尽调报告.md`，只新建不写原有文件。
输出前确定性对账：

- **唯一台账**：以 claim id + 最终 verdict + 证据 URL + 访问时间/状态为准，不沿用初稿数字，结论不得与证据矛盾。
- **矩阵对账**：claim id 唯一；矩阵行数 == 可判真伪 claim 总数；逐行结论与台账一致；逐条红/黄/绿汇总与"取最坏"一致（整体绿要求全部核心声明为绿）。
- **清冲突旧表述**：草稿中与最终 verdict 不符的"证实/证伪"、旧计数、旧红旗必须改成最终台账；不为消矛盾删证据、不伪造、不编造 URL。
- **口径说明**：写明"早期叙述中的证实/证伪仅记录字面或官方观察，不是最终裁定；最终结论、统计与分级以证据矩阵 + 规则台账为准"。
- 离线/部分核查标 `partial`/`not_final`/`access_blocked`；证据访问检查 + 矩阵对账 + 独立质检全过才可 `pass`。格式容不下证据时 facts win，说明哪些 URL/claim 未放入及原因。

## 批量与长期运行（按需）

- **新内容与去重**：每批开始前先跑 `audit_inventory.py` 盘点根目录 `.md` 构成（报告 / clippings / 无标签实质 / 空壳），再跑 `check_duplicates.py`；只有唯一新内容进待办（追加前备份、旧行不动）；重复/旧文新发记 Duplicate Ledger 不占队列；`update_review` 与 0.85–0.98 边界进复核队列，不自动跳过；入队后**二次扫描确认 `newUnique=0`**。
- **语料口径与覆盖声明**：回答「只新增 N 篇」「其他不重复文章都完成尽调了吗」前必须用 `audit_inventory.py` 对账：分清 **v1《尽调报告》** 与 **v2 复用尽调卡** 两类产物、分母/缺口/例外（暂缓/重复成员/缺失/空壳）；无标签实质 `.md` 单列披露并问用户是否纳入；不得用复用卡全覆盖冒充都有 v1 报告；收口/答复前再实时扫一次（外部同步会补全/改名/改标签）。细则与真实判例见 `references/field-lessons.md`。
- **交接与定期复盘**：按 `references/operations-cadence.md` 维护交接最低字段，并设每日交接心跳、每周 review-revision、每月技能迭代复盘；定时不可用时按该文件降级补偿，不得跳过。
- **溯源 Evals**：用 `scripts/check_traceability.py` 审计 claim→证据→URL 访问→quote 链；决定性裁定（SUPPORTED/REFUTED/MISLEADING）无“访问成功 URL + 非空 quote”即硬违规（退出码 1）；证据 URL 访问失败只进 warning 并由 G2 阻断，不能当作证实/证伪依据。
- **全盘复盘**：语料阶段性全量后按 `references/overall-review.md` 冻结 manifest（含库根报告）+ 分层 + scorecards + 校准 + 12 章报告 + H1–H10/负样本/抽检 + 独立评审；用 `scripts/check_overall.py` 做确定性不变量校验。去重台账/语料变化后按再冻结流程重跑，不静默改数。

## 按需加载（一层引用，不预载全部）

- `references/compliance-and-dmca.md`——取证/输出/发布前必读：版权与 DMCA 红线、不绕过访问控制、短引文与全文禁止、许可审核、抓取与平台风控、投诉响应流程与检查表（配套仓库根 `COMPLIANCE.md`）。
- `references/field-lessons.md`——批量/收口/答复「新增/完成/覆盖」前必读：语料口径与无标签文件、外部同步二次改写、错名副本主条目、apply 二次扫描、401 后端回退、ledger 再冻结链、hash sync 的真实判例与检查表。
- `references/validation-rules.md`——第 2/3 步前必读：五类对象、八类证据源、交叉验证矩阵、分级细则、反例边界。
- `references/operations-cadence.md`——批量/长期运行、交接、定期 review-revision 与技能迭代复盘时必读：节奏表、交接最低字段、检查清单、定时任务模板、溯源 Evals 红线。
- `references/reuse-v2-workflow.md`——做复用导向尽调 v2（S0–S9：prep-pack/triage/reuse/7 区块复用卡/本体图谱/互补组合/Skill 蒸馏/许可红线/token 纪律）时必读。
- `references/overall-review.md`——做全盘复盘/整体验收/Goal 收口时必读：冻结 manifest、T1–T4 分层、scorecards、校准、H1–H10/rubric/负样本、独立评审、漂移再冻结、不变量式验收器。
- `references/portability-and-environment.md`——第 0 步或遇降级时读：探测 P1–P6、三档覆盖度、逐项降级速查、环境变量与端点清单、凭证边界。
- `references/portability.md`——迁移/换主机时读：哪些可复制、哪些必须每主机重配。
- `references/iteration-rules.md`——出现未覆盖异常、回测越界、卡点或季度评审时读；指标统一跑 `scripts/dd_eval.py`，禁手算。
- `assets/claim-decomposition.md`、`evidence-checklist.md`、`red-flag-record.md`、`backtest-record.md`、`host-env-checklist.md`、`config.example.json`——模板与参数示例，直接复制使用。
- `examples/failure-case.md`、`examples/success-case.md`——动手前先读，对齐详略与格式。
- `evals/README.md`——改规则/脚本/本文前先跑评测；`evals/scenarios.md` 为触发、负样本与缺材料场景。

## Gotchas（实战踩坑，违反即返工）

- **引用 ≠ 支持**：点进引用源核对同一主体/时间/数字/结论；只证明链接存在不算证实。
- **配图 ≠ 证据**：截图可裁剪摆拍，AI 插画不构成证据；须回原帖/media 对照，图中数字无口径无来源时只记存疑。
- **时点值会漂移**：星数/用户数/粉丝/价格标注核查日与发帖日；历史时点值无快照不得当现值证实。
- **同 URL 只登记一条证据**：同一 claim 同一 URL 的多段引文合并进一条 `quote`；同页方向冲突（支持+反驳并存）须在报告说明，不靠重复登记凑多源。
- **失败 URL 不上证据列**：访问失败只能进失败分类/待补证记录（域名+路径+分类），不得写成已访问证据，也不得静默删除。
- **并发抓取污染**：批量查 URL 单路串行；限流伪失败先降并发重试，不把限流当源站失败。
- **先复算后追问口径**：增幅/覆盖率/合计先跑脚本对账，再问分母是谁；子集冒充全量、算术不符单独点名。
- **旧闻新发先看时间**：必跑 `check_dates.py` 比三时点；时效失真先标黄，再谈内容真假。
- **凭证脱敏**：原文含账号/密码/cookie/token/订阅链接/服务器密钥时，报告与数据文件只描述类型与位置，绝不复录原值。
- **重复/旧文新发先检**：多账号或新链接同文先跑 `scripts/check_duplicates.py`；同正文换 URL/时间/作者只标「旧文章新发布」并跳过重复核查，不算独立多源；仅新增数字/事实/章节的 `update_review` 才按实质更新继续核查，边界不自动跳过。
- **批量运行靠节奏**：单篇靠 0→6；批量/长期运行必须按 `references/operations-cadence.md` 做交接、每日心跳、每周 review-revision、每月技能迭代复盘；交接数字必须与磁盘实测一致，已知 partial_fail 不得写成 PASS；溯源硬违规 = 0 才可收口。
- **复用导向 v2 红线**：文章默认版权保护，`commercial_ok` 只认白名单 + LICENSE 原文证据（文章称 MIT 但未见 LICENSE 原文 → `unknown`）；受版权原文的 `grounding.json` 放技能包外、不随技能分发；复用卡每项要有 `source_spans`，无证据写 `unverified`；Skill 蒸馏误触 A/B 门槛先修测试题面再改技能；改校验规则先跑 `check_reuse.py --bundle` golden/fail。
- **版权/DMCA/平台风控红线**：不碰登录墙/付费墙/验证码/访问控制（无 cookies/登录态变量；被拦只能 `login`/`access_blocked`/`throttled`/`shell` 并请用户提供有权文本或降级）；不批量爬取/不绕限流；报告、复用卡、图谱、示例、评测与仓库只含短引文（最小必要，建议 ≤5% 且 ≤约 50 词/80 字）+ 来源署名 + 自写分析，不存全文/真实图片音视频，不以缓存/备份名义复制；凭据只记类型与位置；示例与夹具必须虚构脱敏/合成；收到版权投诉按 `COMPLIANCE.md` 立即下架并留痕。
- **全盘复盘红线**：重复报告只计主条目一次；T3 只做报告级筛查，truth 必须 `NOT_ASSESSABLE`，不写精确占比、不写成虚假；T4 异常不进主统计分母；校准未达标不得把 LLM 评审用于全量；分布合计必须 = N；报告改过就要重跑独立评审（绑定报告 sha256）。改校验规则先跑 `check_overall.py --bundle` golden/fail。
- **覆盖率/完成度是元声明，也要对账**：根目录 `.md` 不只是 clippings（还有根报告、无标签实质文章、空壳）；「只新增 N 篇」= 文件增量 − 重复副本，「都完成尽调」必须分 v1 逐条报告与 v2 复用卡说清分母/缺口/例外并披露无标签实质文件；不要只数 clippings 就下结论（`audit_inventory.py`；见 `references/field-lessons.md` §1）。
- **外部同步是活的，收口/答复前再扫一次**：外部同步可能在处理途中改写已入队原笔记（错名副本被补成真文章、0 字节变完整文章、无标签变 `clippings`）。任何「已完成/已冻结/只新增 N 篇」的结论前重跑 `audit_inventory.py` + `dedupe-scan --json` + `verify-state`；有变化就重走 S0→apply→prep→wave→license/graph/evals→（ledger 变化时）再冻结链；已产卡笔记被改写要做 hash sync（只变 header 才同步 `source_hash` 并留痕）。
- **错名副本会抢占主条目**：同一正文多个文件名时，未 tracked 且无人工判定的重复组优先「文件名与 frontmatter title 一致」的成员为主条目（人工判定组保持原选主），入队后核对 `remaining.tsv` 新行文件名；`check_duplicates.py` 的 `name_title_mismatch` 可预警，别只按路径序。
- **`--apply` 之后必须二次扫描**：首次 apply 摘要的 `newUnique` 可能仍是入队前值（15/4），以第二次扫描 `newUnique=0` + 队列行数 = 旧+appended 为准；备份与 appended idx 入交接。
- **凭据/模型失败不是内容失败**：401/额度/超时/空输出属于环境失败，停波并保留 FAIL 空提交（不写 PASS、不留半写）；可回退可用后端（如 `opencode run --model opencode/deepseek-v4.1-flash-free`）用同批 ids 新 wave 重跑并留痕 backend switch——prompt 文件放工作区内、`-f` 在位置参数后、空输出重试一次；独立评审同法回退且保持报告 sha256 绑定。**改台账后旧报告/旧 PASS 失效**：ledger 组数/成员数变化→重建 manifest/scorecards/报告/verify_overall→重跑独立评审并重绑 sha256→刷新 goal-manifest 与状态快照（从磁盘派生，禁止硬编码）→heartbeat→review-revision→verify-goal（详见 `references/overall-review.md` §7）。

## 可复用脚本（scripts/）

运行脚本并读取输出，不要重建其逻辑；参数与输入 schema 看各脚本 docstring/`--help`。均 Python 标准库、只读、路径相对脚本自身目录、调用形态统一 `python3 scripts/<名> <参数>`（Windows 无 python3 时用 python）。

| 脚本 | 用在哪步 | 作用 |
| --- | --- | --- |
| `scripts/probe.py` | 0 启动 | 主机能力探测 → 结构化 JSON（档位/降级/blocking）；`--simulate` 供降级测试 |
| `scripts/present.py` | 0 启动后 | 把 probe JSON 压缩为档位摘要，省上下文 |
| `scripts/extract_claims.py` | 1 拆解 | 机械提取 URL/数字/日期/@提及 → JSON，LLM 只做语义归类 |
| `scripts/check_duplicates.py` | 0/1 拆解前 | 多篇同文比对：精确副本/高相似副本/旧文章新发布/实质更新/待复核，输出相似度与元数据差异（只初筛）；并标记文件名与 frontmatter title 不一致（`name_title_mismatch`）提示错名副本 |
| `scripts/audit_inventory.py` | 0/批量开始与收口/覆盖率答复 | 语料盘点与覆盖口径体检：根 `.md` 构成（根报告 / clippings / 无标签实质 / 空壳）、可选 remaining 队列 done/pending、reuse 卡覆盖对账与例外分类（duplicate/deferred/missing_note/non_clipping/unexplained）、warnings；只读 |
| `scripts/check_traceability.py` | 输出/批量收口/复盘 | claim→证据→URL 访问→quote 溯源评估：决定性裁定无访问成功 URL+quote 即硬违规（exit 1）；证据不可达/缺访问状态/缺 quote 记 warning |
| `scripts/check_reuse.py` | v2 复用收口/评测 | reuse-v1/triage-v1 确定性校验：字段/枚举/source_spans/ontology 无悬挂/triage↔reuse 一致性/许可红线（commercial_ok 必白名单+原文证据）；`--dir --triage-dir` / `--bundle`，exit 1 |
| `scripts/check_overall.py` | 全盘复盘收口/评测 | 五件产物不变量校验：manifest 分层/去重对账（严格模式验磁盘存在与 sha256）、scorecard 覆盖/字段/真值语义/营销占比复算/分布合计、evidence_refs 结构（严格模式解析行号引文与 claim_id）、校准复算与 grade_distribution 数值、H1–H10/rubric/负样本/抽检计数、独立评审哈希绑定（若在）、报告章节与披露；`--dir [--strict-paths/--no-strict-paths] [--qa-dir]` / `--bundle`，exit 1 |
| `scripts/archive_urls.py` | 2 溯源 | 为目标链接生成 Archive 快照查询 URL（只生成，不抓取） |
| `scripts/check_numbers.py` | 3 验证 | 增幅/覆盖率复算 + 分母口径警告，防子集冒充全量 |
| `scripts/check_dates.py` | 3 验证 | 三时点机械比对 → JSON + 建议判定，防旧闻新发 |
| `scripts/dd_eval.py` | 评测/迭代 | 逐条声明打分（命中/误报/漏报/溯源完整率）；越界退出码 1 |

## 评测与迭代

改本文、规则或脚本前，先跑 `evals/`：`cases-golden.json` 应全部达标，`cases-baseline-fail.json` 应越界（若不再越界说明检测失效）；触发与负样本场景见 `evals/scenarios.md`。新增异常模式先加用例再改规则，流程与阈值见 `references/iteration-rules.md`。版本变更记入 `assets/CHANGELOG.md`。

## 许可与署名（Apache-2.0）

- 本技能依 **Apache License 2.0** 授权（见仓库 `LICENSE` 与 `NOTICE`；仓库 https://github.com/lachowkinman-bot/twitter-longform-dd ）。版权/DMCA/风控合规声明见仓库 `COMPLIANCE.md` 与 `references/compliance-and-dmca.md`；本技能与 X Corp.、Internet Archive 等平台无隶属或背书关系。
- **非作者本人（公司/组织/个人）分发、修改、再发布或商用**：必须在 README / 产品界面 / 服务说明 / 随附文档中明显注明出处、作者署名与仓库链接，并保留 `NOTICE` 全文；仅写 "Apache-2.0" 或「开源授权」不足以满足要求。建议署名：`Based on twitter-longform-dd by lachowkinman-bot (https://github.com/lachowkinman-bot/twitter-longform-dd)` 或「本产品基于 lachowkinman-bot 的 twitter-longform-dd 开发」。
- 由 `longform-to-skill` v1.4.7（Apache-2.0，lachowkinman-bot）生成的衍生技能须同时保留其 NOTICE 全文；源文章默认版权保护（复用卡仅 `reference_only` / `unknown_needs_check`，不自动授予商用）。

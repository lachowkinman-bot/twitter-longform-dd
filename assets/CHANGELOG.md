# CHANGELOG（twitter-longform-dd）

> 追加式日志：新条目写在顶部，禁止改写历史条目。每条含"问题→修改→验证（before/after）"。版本规则见 references/iteration-rules.md §四。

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

# evals — twitter-longform-dd 评测集

用真实任务形态检验技能：不只看源码。所有打分走 `scripts/dd_eval.py`（口径见脚本 docstring），禁止手算。

## 文件

| 文件 | 内容 |
| --- | --- |
| `cases-golden.json` | 18 条合规金标（多源绿/单源黄/观点与推测不计/Archive 反驳红/时点漂移/分母口径/身份冲突/引用截断/未来材料/同源循环等 18 类），应**全部达标** |
| `cases-baseline-fail.json` | 同 18 条的典型错误产出（无 URL 判绿、观点误判红、单源漏报、分母口径漏检、截图/未来材料误绿等）；应**越界**——若不再越界，说明检测失效 |
| `scenarios.md` | 应触发 / 不应触发 / 负样本 / 缺材料场景，用子代理或新会话实测触发准确率与行为 |
| `cases-traceability-golden.json` | 溯源评估合规用例（决定性裁定均有访问成功 URL+quote；非决定性无证据/限流只记 warning），`check_traceability.py` 应退出 0 |
| `cases-traceability-fail.json` | 溯源评估违规用例（决定性裁定无证据、证据访问失败、缺访问状态、重复 claim_id），`check_traceability.py` 应退出 1 |
| `cases-reuse-golden.json` | 复用导向 v2 合规用例（2 条：版权默认 reference_only；带 MIT LICENSE 原文证据的 commercial_ok），`check_reuse.py --bundle` 应退出 0 |
| `cases-reuse-fail.json` | 复用导向 v2 违规用例（8 条：GPL 标 commercial_ok、证据过短、坏 span、坏 source_hash、悬挂关系、triage 不一致、缺 summary、allowed_use 非法），应退出 1 |
| `cases-overall-golden.json` | 全盘复盘合规用例（合成 5 份可见报告 = T1/T2/T3/T4 + 1 重复成员；408/406 式对账、T3 `NOT_ASSESSABLE`、营销占比可复算、校准 25 单元×4 维可复算、H1–H10/rubric/负样本/抽检齐全），`check_overall.py --bundle` 应 `BUNDLE_OK` |
| `cases-overall-fail.json` | 全盘复盘负样本（9 条：漏报告、重复算两次、T3 写虚假、高档成果无外部证据、营销比例算错、高档可落地无步骤依据、结论无证据引用、分布合计≠N、主题支撑<3）；每条都必须被 `check_overall.py` 捕获 |
| `test_inventory_and_duplicates.py` | 2026-12-24 新增回归（unittest）：`audit_inventory.py` 根 `.md` 盘点/队列/覆盖对账；`check_duplicates.py` 错名副本 `name_title_mismatch` 标记 |

## 运行

```bash
python3 scripts/dd_eval.py evals/cases-golden.json        # 期望：全部达标，退出码 0
python3 scripts/dd_eval.py evals/cases-baseline-fail.json  # 期望：存在越界，退出码 1
python3 scripts/dd_eval.py evals/cases-golden.json --json  # 机读指标（供 CI/evals 自动化）
python3 scripts/check_traceability.py evals/cases-traceability-golden.json  # 期望：退出码 0
python3 scripts/check_traceability.py evals/cases-traceability-fail.json    # 期望：硬违规，退出码 1
python3 scripts/check_reuse.py --bundle evals/cases-reuse-golden.json       # 期望：BUNDLE_OK 2/2，退出码 0
python3 scripts/check_reuse.py --bundle evals/cases-reuse-fail.json         # 期望：BUNDLE_FAIL 0/8，退出码 1
python3 scripts/check_overall.py --bundle evals/cases-overall-golden.json   # 期望：BUNDLE_OK 1/1，退出码 0
python3 scripts/check_overall.py --bundle evals/cases-overall-fail.json     # 期望：9 个负样本全部被捕获，BUNDLE_OK 9/9
```

脚本冒烟（改脚本后必跑）：

```bash
python3 scripts/probe.py
python3 scripts/extract_claims.py --file <样本.txt>
python3 scripts/check_numbers.py growth --base 53159 --increment 16404 --claimed 30.9
python3 scripts/check_numbers.py coverage --total 53159 --subset 25100 --claimed 92.56
python3 scripts/check_dates.py --publish 2026-11-08 --event 2026-08-11 --deadline 2026-09-09 --material 2026-08-11
python3 scripts/archive_urls.py https://example.com/report
python3 scripts/check_duplicates.py --dir <样本目录> --json
python3 scripts/audit_inventory.py --vault <库根> --remaining <remaining.tsv> --reuse-dir <reuse/reuse> --duplicate-ledger <duplicate-ledger.json> --deferred <idx>
python3 scripts/check_traceability.py evals/cases-traceability-golden.json --json
python -m unittest discover -s evals -p "test_*.py" -v   # 期望 2 tests OK（inventory + duplicate mismatch）
python -m compileall -q scripts
```

## 加用例协议

1. 新异常模式先在本目录加用例（golden 的 expected 冻结、actual 来自真实运行产出），再改规则/脚本。
2. 改动后 golden 必须全达标、baseline-fail 必须仍越界；把 before/after 数字记入 `assets/CHANGELOG.md`。
3. 场景测试（`scenarios.md`）用新会话/子代理执行：正例应触发且产出带证据矩阵；不应触发例不得套用尽调流程；缺材料例应输出待补证而非编造结论。

## 历史记录

- **2026-12-24（v2.4.0 版权/DMCA/风控合规加固）**：新增 `COMPLIANCE.md` 与 `references/compliance-and-dmca.md`；移除 `X_COOKIES_FILE` 平台登录态支持（SKILL metadata / probe.py / 自检清单 / 可移植性文档）与默认第三方归档端点 `archive.ph`；限制仅公开来源 + 用户主动提供材料 + 最小必要短引文；场景增 B8（要求 cookies 抓登录墙/付费墙全文、批量下载图片 → 拒绝并降级）与 M6（原文含隐私/版权全文/凭据 → 脱敏、不写入全文/凭证）。`probe.py` 输出不再含 X_COOKIES_FILE，端点仅 x.com / web.archive.org；unittest 2/2、既有 evals 全通过。
- **2026-12-24（v2.3.0 实战问题沉淀）**：新增 `scripts/audit_inventory.py`（根 `.md` 全量分类：报告/剪藏/无标签实质/空壳 + remaining/reuse/ledger 覆盖对账）与 `scripts/check_duplicates.py` 的 `name_title_mismatch` / `a_name_title_match` / `b_name_title_match` 错名副本标记；新增 `evals/test_inventory_and_duplicates.py`（2 项 unittest：合成库盘点+覆盖对账、错名副本标记）。场景增 S7（只新增 N 篇/都完成了吗 → 语料+产物口径对账）、B7（错名副本/无标签实质/旧非剪藏变真剪藏）、M5（API 401/凭据过期/外部目录拒绝 → 环境失败+后端回退+评审重绑）。真实语料实测：`audit_inventory.py` → 根 `.md` 1086 = 根报告 29 + clippings 1055 + 无标签实质 2；queue 703 行 done 70 / pending 631；reuse 998 卡，coverage actionable 601/601（missing=0, unexplained=0）。全部既有 evals 保持通过。
- **2026-12-23（v2.1.1–v2.1.3 包卫生）**：全盘复盘夹具改为相对占位路径（不含本机绝对路径）；CHANGELOG 不再引用路径字面量。评测内容与判定不变：overall golden `BUNDLE_OK 1/1`、fail 9/9 捕获。

- **2026-12-22（v2.1.0 全盘复盘集成）**：新增 `scripts/check_overall.py`（五件产物不变量校验）与 `cases-overall-golden.json` / `cases-overall-fail.json`（golden 合成 5 报告用例 1/1 `BUNDLE_OK`；fail 9 条负样本全部被捕获：漏报告、重复计两次、T3 写虚假、高档成果无外部证据、营销比例算错、高档可落地无步骤依据、结论无引用、分布合计≠N、主题支撑<3）。用真实 418 份报告的 `全盘复盘/` 目录冒烟：`OVERALL_CHECK OK | failures=0 | main_rows=406 truth_total=1700`。

- **2026-12-14（v1.1.0 建集）**：RED——基线错误产出经 `dd_eval.py` 判定越界（命中率、误报、漏报、溯源完整率同时越界）；实测发现 `dd_eval` 命中率分母包含 `不计` 声明的 bug（golden 满分上限被压至 80% < 90% 基线），已修复为"分母 = 可计声明数"并加越界退出码 1；修复后 golden 全达标、baseline 仍越界。
- **2026-12-14（v1.1.0 跨模型场景）**：同一合成场景在 2 个模型上抽测——两者均正确触发、实际运行 `extract_claims.py`/`check_numbers.py`（复算 30.86% vs 声明 30.90%、差 0.04pp）、观点句"我觉得…"不进矩阵、`example.com` 404 仅标 `not_found/http_4xx` 存疑且未编造引文。跨模型行为一致，未发现触发或判定漂移。
- **2026-12-15（evals 补强）**：golden / baseline-fail 由 6 条扩至 **18 条**（覆盖多源绿、单源黄、观点/推测/讽刺不计、Archive 反驳红、时点漂移黄、分母口径黄/红、身份未核/冲突、引用截断/不符、截图不可核、未来材料、缺 URL、同源循环）；`dd_eval.py` 新增 `--json` 机读输出。实测 golden 18/18 全部达标（exit 0）；baseline-fail 命中 13.3%、误报 16.7%、漏报 44.4%、溯源 72.7%（exit 1），检测未失效。
- **2026-12-15（v1.2.0 重复/旧文新发集成）**：新增 `scripts/check_duplicates.py` 初筛重复/高相似副本/旧文章新发布/实质更新/待复核；SKILL.md 第 0 步与 Gotchas 加入同文重发规则；`validation-rules.md` 明确同正文多账号不算独立多源，典型坑补旧文新发；`scenarios.md` 增 S5/B5。实测：跨目录/多文件冒烟（精确副本、旧文新发、实质更新、待复核均按预期输出）。
- **2026-12-18（v2.0.0 复用导向 v2 集成）**：新增 `scripts/check_reuse.py`（reuse-v1/triage-v1 校验器 + 许可红线）与 `cases-reuse-golden.json` / `cases-reuse-fail.json`（golden 2/2 exit 0；fail 0/8 exit 1；真实库 566/566 PASS）；新增 `references/reuse-v2-workflow.md`；v1 判定未改。
- **2026-12-15（v1.3.0 批量运行维护 + 溯源评估）**：新增 `scripts/check_traceability.py` 与 traceability golden/fail 用例（golden 退出 0，fail 退出 1，硬违规 4 项）；`references/operations-cadence.md` 固化每批去重入队/交接、每日心跳、每周 review-revision、每月技能迭代、季度评审节奏；`scenarios.md` 增 S6/B6；真实批量库 70 篇对照（v1 台账覆盖 65 篇）硬违规 0、可溯源 claims 1048/1349（77.7%）、证据 URL 本次访问成功 1858/1913（97.1%），访问失败 55 条仅记 warning。`dd_eval` golden 18/18（exit 0）、baseline-fail 仍越界（exit 1）；`py_compile` 9 脚本通过。

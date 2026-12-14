# evals — twitter-longform-dd 评测集

用真实任务形态检验技能：不只看源码。所有打分走 `scripts/dd_eval.py`（口径见脚本 docstring），禁止手算。

## 文件

| 文件 | 内容 |
| --- | --- |
| `cases-golden.json` | 合规产出的金标 actual（与 expected 一致、绿/红必带证据 URL、观点标 `不计`）；应**全部达标** |
| `cases-baseline-fail.json` | 典型错误产出（无证据判绿、观点误判红、单源冒充多源）；应**越界**——若不再越界，说明检测失效 |
| `scenarios.md` | 应触发 / 不应触发 / 负样本 / 缺材料场景，用子代理或新会话实测触发准确率与行为 |

## 运行

```bash
python3 scripts/dd_eval.py evals/cases-golden.json        # 期望：全部达标，退出码 0
python3 scripts/dd_eval.py evals/cases-baseline-fail.json  # 期望：存在越界，退出码 1
```

脚本冒烟（改脚本后必跑）：

```bash
python3 scripts/probe.py
python3 scripts/extract_claims.py --file <样本.txt>
python3 scripts/check_numbers.py growth --base 53159 --increment 16404 --claimed 30.9
python3 scripts/check_numbers.py coverage --total 53159 --subset 25100 --claimed 92.56
python3 scripts/check_dates.py --publish 2026-11-08 --event 2026-08-11 --deadline 2026-09-09 --material 2026-08-11
python3 scripts/archive_urls.py https://example.com/report
python3 -m py_compile scripts/*.py
```

## 加用例协议

1. 新异常模式先在本目录加用例（golden 的 expected 冻结、actual 来自真实运行产出），再改规则/脚本。
2. 改动后 golden 必须全达标、baseline-fail 必须仍越界；把 before/after 数字记入 `assets/CHANGELOG.md`。
3. 场景测试（`scenarios.md`）用新会话/子代理执行：正例应触发且产出带证据矩阵；不应触发例不得套用尽调流程；缺材料例应输出待补证而非编造结论。

## 历史记录

- **2026-12-14（v1.1.0 建集）**：RED——基线错误产出经 `dd_eval.py` 判定越界（命中率、误报、漏报、溯源完整率同时越界）；实测发现 `dd_eval` 命中率分母包含 `不计` 声明的 bug（golden 满分上限被压至 80% < 90% 基线），已修复为"分母 = 可计声明数"并加越界退出码 1；修复后 golden 全达标、baseline 仍越界。
- **2026-12-14（v1.1.0 跨模型场景）**：同一合成场景在 2 个模型上抽测——两者均正确触发、实际运行 `extract_claims.py`/`check_numbers.py`（复算 30.86% vs 声明 30.90%、差 0.04pp）、观点句"我觉得…"不进矩阵、`example.com` 404 仅标 `not_found/http_4xx` 存疑且未编造引文。跨模型行为一致，未发现触发或判定漂移。

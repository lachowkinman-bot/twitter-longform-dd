# 设计：twitter-longform-dd v1.1 渐进披露重构（2026-12-14）

## 背景与审计（before）

- `SKILL.md` 152 行（v1.0.1 后 169 行）、14.6KB：行数合规，但与 `references/portability-and-environment.md` 重复内嵌主机要求/降级矩阵/环境变量/端点表，主体膨胀。
- frontmatter `description` 混入工作流概述，不符合"只写触发条件"；`compatibility` 偏长。
- 无 `evals/`；`dd_eval.py` 有打分器但无成套用例（正例/负例/不应触发/缺材料全缺），且实测发现命中率分母 bug（含 `不计` 时满分上限 < 基线）。
- 无 Gotchas 章节；真实批次踩坑（重复证据登记、失败 URL 裸写、时点值漂移、并发污染、凭证复录）未沉淀为通用规则。
- `references/portability*.md` 两处脚本计数过期（"三个/四个脚本" vs 实际七个）。

## 方案（已确认 B：渐进披露重构，脚本 API 不变）

1. **SKILL.md 瘦身**：保留核心循环 0→6、失败分类要点、输出对账要点、红旗定义；环境/降级细节移入 `references/portability-and-environment.md` 附录（§六）；description 改触发专用。目标 ≤120 行、一层引用直达全部 references/assets/examples/evals。
2. **脚本修复**：`dd_eval.py` 命中率分母改为可计声明数、越界退出码 1；`check_dates.py` docstring 补 `flags` 字段。其余脚本实测冒烟通过，不改逻辑。
3. **沉淀**：新增 Gotchas（真实批次提炼，ddwork 专属的 QA 字段规则不进通用技能）；新增 `assets/config.example.json`（可选参数，缺参先问一次或默认并注明）。
4. **评测**：新增 `evals/`（golden/baseline-fail 两套 JSON + scenarios.md 场景表 + README 运行协议）；RED 先行（基线越界 + 分母 bug），GREEN 后 golden 全达标；子代理场景抽测。
5. **仓库卫生**：`.gitignore` 排除 `__pycache__`；`CHANGELOG` 记 v1.1.0（问题→修改→验证）。

## 不做（YAGNI）

- 不拆每步独立 reference（跳转变深，与一层引用冲突）。
- 不新增 lint 脚本（行数/引用深度先靠人工 + evals 把关）。
- 不改红/黄/绿判定与两源规则（v1.x 语义不变，仅结构与评测补强）。

## 验证

- `python -m py_compile scripts/*.py`；七脚本冒烟复跑；`dd_eval` golden 退出 0 / baseline-fail 退出 1。
- SKILL.md 行数/字符数、frontmatter 字段、引用深度（grep 一层链接）人工核对。
- 子代理 GREEN 场景抽测：给合成短帖验证"观点不进矩阵、数字跑脚本、结论带证据 URL"。

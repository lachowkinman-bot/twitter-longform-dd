# twitter-longform-dd

对推特长文（X 长文、Article、推文串、截图转述）做**可溯源尽调**的 ZCode 技能：拆解事实声明并逐条溯源，交叉验证引用来源、Archive 快照与时间线，复算数字口径，评估账号可信度与传播异常，输出带证据链的验证结论、红旗分级（红/黄/绿）与待补证清单。

## 安装

复制整个目录到 ZCode 技能根目录之一：

```bash
# 用户级（所有项目可用）
cp -r twitter-longform-dd ~/.agents/skills/
# 或项目级
cp -r twitter-longform-dd <项目>/.agents/skills/
```

## 使用

技能由 description 自动触发；也可显式调用 `/twitter-longform-dd <推文链接或材料>`。

核心工作流七步：**材料接收与建档（含主机自检）→ 声明拆解 → 来源溯源 → 跨源交叉验证 → 账号与传播分析 → 红旗分级 → 输出结论**。

## 结构

```
SKILL.md                       # 主工作流 + 主机要求与可移植性声明 + 降级矩阵（151 行）
references/
  validation-rules.md          # 验证对象五类 / 证据源八项 / 交叉验证矩阵 / 红旗分级 / 典型坑 / 反例边界
  iteration-rules.md           # 迭代规则五组（触发 T1–T6 / 指标基线 / 变更流程 / 版本回滚 / Owner）
  portability-and-environment.md  # 能力探测 / 三档降级矩阵 / 凭证边界 / 可移植性分级
  portability.md               # 可移植性四级分级（完全可移植 / 需适配 / 主机绑定）
assets/                        # 六个模板 + CHANGELOG（v0.1 → v1.0 全记录）
examples/                      # 失败案例（口径偷换漏检）+ 成功案例（快照揭穿时间线矛盾）
scripts/                       # 7 个纯标准库 Python 脚本
tests/portability-test.md      # 降级测试与回归记录
```

## 脚本（Python ≥3.8，仅标准库，全部只读）

| 脚本 | 作用 |
| --- | --- |
| `probe.py` | 主机能力探测 → JSON（available / missing_required / degraded_paths / blocking / tier_hint），缓存 300 秒 |
| `extract_claims.py` | 推文文本机械预提取：URL / 数字 / 日期 / @提及 |
| `archive_urls.py` | 生成 Archive / 缓存快照查询 URL |
| `check_numbers.py` | 增幅复算（growth）+ 覆盖率复算与**分母口径警告**（coverage） |
| `check_dates.py` | 时间线三时点机械比对（时序倒挂 → 红 / 截止日已过 → 黄） |
| `dd_eval.py` | 回测打分器：命中率 / 误报率 / 漏报率 / 溯源完整率对照基线 |
| `present.py` | 上游 JSON → 紧凑摘要（压缩进上下文的 token） |

## 可移植性

在陌生主机先运行 `python3 scripts/probe.py`：缺 Python → `blocking` + 补装指引；缺 curl/浏览器自动化 → 按 SKILL.md 降级矩阵运行并标注覆盖度（A 全能力 / B 静态取证 / C 纯文本分析）。凭证只能经环境变量或主机秘密管理器提供（`$X_COOKIES_FILE`、`$ARCHIVE_API_TOKEN`），技能文件中不含任何凭证值。

## 版本

v1.0（2026-11-29）：验证版。变更全记录见 `assets/CHANGELOG.md`（v0.1 初版 → v0.1.1 回测修订 → v0.2 脚本化 → v0.3 可移植性 → v1.0 加固与重构）。

## 纪律

- 每条"证实/证伪"必须附**实际访问成功**的 URL，禁止编造或凭记忆断言。
- 观点、玩梗、明确标注的推测不判真假。
- 绝不修改用户提供的原文材料，只新建输出文件。

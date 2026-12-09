# 红旗分级记录模板

> 用途：第 5–6 步。给每条声明与整体结论着色，规则见 references/validation-rules.md §四。

```markdown
# 红旗分级：<推文标识>

核查时点：YYYY-MM-DD（实时事件须标注"信息随时间变化"）

## 逐条分级

| 声明# | 摘录 | 结论 | 分级 | 依据（引用 validation-rules §三/§四条目） | 证据 URL |
| --- | --- | --- | --- | --- | --- |
| C1 | "共资助 69,563 项" | 证实 | 🟢 绿 | 两独立源一致（官方原文+权威转述） | <url1> <url2> |
| C2 | "覆盖率约 92.56%" | 口径存疑 | 🟡 黄 | 分母为作者自定集合，与官方总数口径不同（§三数字行） | <url> |
| C3 | "最近刚启动申报" | 时效失真 | 🟡 黄 | 发布日晚于事件截止日约 60 天（§三时间线行） | <url> |
| C4 | "我是 XX 教授" | 未经独立证实 | 🟡 黄 | 机构官网未检索到对应页（§三身份行） | — |

## 整体结论

- **整体分级：🟡 黄**（规则：存在黄级声明且无红级 → 整体最高黄）
- 核心依据：<点名最严重声明，如"C3 时效失真 + C2 口径含糊"）
- 内容性质判定：<信息转述 / 软广引流 / 真假掺半 / 基本可信>
- 待补证清单：
  1. <例：作者学术身份需机构官网二次核实>
  2. <例：分享数据的可获得性需登录验证>

## URL 访问失败记录（不删 URL）

| URL | claim# | evidence_checked_at | access_status | failure_type | 复测/备用源 | 备注（环境阻断 / 真实失败 / 限流 / 内容不符 / 源站失败 / 不存在） |
| --- | --- | --- | --- | --- | --- | --- |
| <url> | C1 | YYYY-MM-DD | `ok` / `not_checked` / `access_blocked` / `throttled` / `login` / `shell` / `not_found` / `mismatch` / `source_down` / `unknown` | `http_4xx` / `http_5xx` / `rate_limit` / `timeout` / `dns` / `tls` / `login_wall` / `app_shell` / `mismatch` / `other` | 单路重试 / Archive / Jina / 权威转述 + 原始出处 / 原站搜索 | <retryAfter / 观察> |

规则：`429`/`403`/超时/Jina 限流 = `throttled` 或 `access_blocked`，**不等于 `not_found` / `source_down` / `mismatch`**；**不删除 URL 绕过；不把失败 URL 改写为已证实；不把限流写成源站失败。**
```

规则速查：红=核心事实无法两源交叉验证或直接矛盾；黄=单源异常/时间线存疑/身份未证实/口径含糊；绿=多源一致+复算无误+时间线自洽。整体结论取最坏情况，任何红 → 整体不得高于黄且必须点名。

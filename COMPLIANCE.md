# Compliance, Copyright & DMCA / 版权、DMCA 与合规

**English** | [简体中文](#简体中文)

This repository contains only rules, original scripts, synthetic/redacted examples and generated templates. It does **not** include third-party article full texts, copyrighted images, audio/video, or credentials. It is **not affiliated with, sponsored by, or endorsed by X Corp., the Internet Archive, or any other platform**. The full policy is in [`references/compliance-and-dmca.md`](references/compliance-and-dmca.md). This is not legal advice.

## English

**Hard red lines**

1. **No access-control bypass** — no cookies/login state, browser sessions, CAPTCHA solving, anti-bot evasion or paywall bypass. Use only publicly accessible pages (consistent with site terms and robots.txt), public web.archive.org snapshots, or material the user actively provides and has the right to use. If blocked by a login wall, paywall, CAPTCHA or 429, record `login` / `access_blocked` / `throttled` / `shell`, ask the user for text they may use, or downgrade to partial / pending verification.
2. **No platform credentials** — the skill does not request, collect or store platform cookies/session tokens; no `X_COOKIES_FILE`-style variables. Credentials accidentally present in source text are redacted (type/location only).
3. **No redistribution of copyrighted works** — repo, examples, evals, reports, reuse cards, graphs and Skill packages contain only source links, factual metadata (title/author/date), **minimal necessary short quotations** for verification/commentary, and original summaries/structured analysis. No full-text copies, no "cache/backup/restore" copies, no real screenshots/images/audio. Quote length should stay within what is necessary for fact-checking/commentary (recommended ≤5% of the source and ≤~50 words / 80 CJK characters; multiple excerpts must not collectively substitute for the original). `grounding.json` and similar files containing copyrighted source text stay outside the skill package and repository.
4. **Attribution & no misrepresentation** — keep author, source URL and access date; do not alter quote context; reposts/translations are marked `old_article_republished` and never counted as independent sources.
5. **Privacy & no harassment** — only public facts relevant to public-interest claims; no doxxing, private data, contact details or credentials in outputs.

**Crawling & platform risk**

- Public pages only; respect `robots.txt`, site terms and `retryAfter`; bounded, low-frequency single-route access; no bulk scraping, no CAPTCHA/limit evasion.
- Scripts are local-computation/validation only; they contain no crawler or downloader.

**License checks (reuse v2 / skill distillation)**

- Source articles are copyrighted by default: `allowed_use` defaults to `reference_only` / `unknown_needs_check`.
- `commercial_ok` requires a permissive whitelist license **and** LICENSE text evidence (URL, sha256, excerpt, checked date); copyleft/no-license/unknown → `reference_only`/`unknown`.
- Skill distillation keeps verbatim overlap ≤5% (`license-scan`), retains upstream NOTICE and attribution; copyrighted grounding stays out of the package.
- Repository code is Apache-2.0 (`LICENSE` / `NOTICE`); non-author distribution/modification/commercial use must credit `lachowkinman-bot` with the repo link and retain the full NOTICE.

**DMCA / copyright takedown**

- The repository intentionally contains no third-party full texts, copyrighted images or media; examples are fictionalized/redacted and eval fixtures are synthetic.
- Rights holders may notify via GitHub Issues (title starting `DMCA / Copyright`) or the repository owner's GitHub profile contact; formal platform notices may also go through GitHub's DMCA process.
- We will acknowledge within 48 hours, promptly remove/replace/redact allegedly infringing material (or take down disputed code if needed), keep a record, and inform the reporter. If a notice is believed mistaken, you may submit a counter-notice through GitHub's DMCA process; disputed content stays offline until resolved.
- Pre-release checklist: no real full text/long excerpts/real images/credentials; no login-bypass instructions; minimal quotes with attribution; `commercial_ok` evidence intact; LICENSE/NOTICE present; evals/unittest/compileall pass; diff and release notes reviewed.

---

## 简体中文

本仓库仅包含规则、原创脚本、虚构/脱敏示例与生成模板，**不包含**第三方文章全文、受版权图片、音视频或凭证；与 X Corp.、Internet Archive 或任何平台**无隶属、赞助或背书关系**。完整政策见 [`references/compliance-and-dmca.md`](references/compliance-and-dmca.md)，不构成法律意见。

**硬红线**

1. **不绕过访问控制**：不通过 cookies/登录态、浏览器会话、验证码识别、反爬绕过或付费墙绕过获取内容。仅使用公开可访问页面（遵守站点条款与 robots.txt）、web.archive.org 公开快照，或用户主动提供且有权使用的材料。遇到登录墙/付费墙/验证码/429 时，按 `login` / `access_blocked` / `throttled` / `shell` 记录，请用户提供可用文本，或降级为 partial/待补证。
2. **不收集平台凭据**：不要求、不采集、不保存 cookies/session token，不提供 `X_COOKIES_FILE` 类变量；原文含凭据时只写类型与位置并脱敏。
3. **不转载受版权保护的作品**：仓库、示例、评测、报告、复用卡、图谱与 Skill 包只允许来源链接、事实性元数据（标题/作者/日期）、**最小必要短引文**（为核查/评注目的；建议 ≤ 原文 5% 且 ≤ 约 50 词/80 字，多段合计不得实质替代原文）与自写摘要/结构化分析。不得保存/再分发全文、不得以「缓存/备份/防删除」为名复制、不得放入真实截图/图片/音视频；含受版权原文的 `grounding.json` 放技能包与仓库之外。
4. **保留署名、不失真**：保留作者、来源 URL、访问日期；不改引文上下文；搬运/翻译标 `old_article_republished`，不算独立来源。
5. **隐私与不骚扰**：只核查公共议题相关的公开事实；个人隐私、联系方式、证件号、未公开数据不进报告/图谱。

**抓取与平台风控**：仅公开页面；遵守 robots.txt、站点条款与 `retryAfter`；默认单路低频有界访问；不批量爬取、不绕过限流/验证码；脚本只做本地计算与校验，不含爬虫/下载器。

**许可审核**：文章默认受版权保护，`allowed_use` 默认 `reference_only`/`unknown_needs_check`；`commercial_ok` 必须白名单许可 **且** 有 LICENSE 原文证据；Skill 蒸馏逐字重合 ≤5%、保留上游 NOTICE 与署名、受版权 grounding 不放包内；仓库代码 Apache-2.0（`LICENSE`/`NOTICE`），非作者分发/商用须署名 `lachowkinman-bot` 与仓库链接并保留 NOTICE 全文。

**DMCA / 版权投诉**：仓库不含第三方全文、受版权图片或媒体；示例为虚构脱敏、评测夹具为合成。权利人可通过 GitHub Issues（标题以 `DMCA / Copyright` 开头）或仓库所有者 GitHub 主页联系方式通知；正式平台通知可同时走 GitHub DMCA 流程。我们将在 48 小时内确认，立即移除/替换/脱敏被指内容（必要时下线争议代码）并留存记录、通知提交人；如认为系误报，可按 GitHub DMCA 流程提交 counter-notice，争议解决前不上线争议内容。

**发布前检查表**：无真实全文/长摘录/真实图片/凭证；无登录态或绕过说明；引文最小必要并带署名；`commercial_ok` 证据完整；`LICENSE`/`NOTICE` 保留；evals/unittest/compileall 通过；diff 与 release notes 已复核。

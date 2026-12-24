# twitter-longform-dd

**English** | [简体中文](README.zh-CN.md)

> **Keywords**: X/Twitter longform **fact-check** · **due diligence (DD)** · OSINT source traceability · evidence URL verification · red/yellow/green flags · **reuse-oriented due diligence** · reuse cards · ontology graph · skill distillation · **overall review** · scorecards · calibration · acceptance gates · **corpus inventory & coverage audit** · backend/reviewer credential fallback · re-freeze re-review · Agent Skill (Claude Code / Codex / OpenCode compatible)
>
> **License**: **Apache-2.0** ([`LICENSE`](LICENSE) / [`NOTICE`](NOTICE)). Non-author distribution, modification, republishing or commercial use must clearly credit **lachowkinman-bot** with the repository link and retain the full NOTICE.

A traceable due-diligence skill for X/Twitter longform content (Articles, threads, screenshot paraphrases): decompose factual claims and trace each one to sources, cross-check cited sources, Archive snapshots and timelines, recompute numbers and denominators, assess account credibility and distribution anomalies, and output evidence-backed verdicts with red/yellow/green flags and a pending-verification list. For batch / long-running use, it adds deduplication, handoff, periodic review-revision and traceability Evals. When the corpus is mature, it supports a full **overall review** (frozen manifest, T1–T4 layered scoring, calibration consistency, H1–H10 acceptance gates and Goal closure).

## What's new in v2.3.0 — field lessons (2026-12-24)

Real batch operations surfaced failure modes that are now baked into rules, scripts and regression tests (see [`references/field-lessons.md`](references/field-lessons.md)):

- **Corpus-scope & coverage honesty**: count every root `.md` (root reports / `clippings` / untagged substantive files / stubs) with `scripts/audit_inventory.py`; never answer "only N new articles" or "everything is done" without separating **v1 full due-diligence reports** from **v2 reuse cards**, denominators, gaps and exceptions; disclose untagged substantive files instead of silently dropping them.
- **External sync is live**: files can be completed, renamed or re-tagged mid-run (wrong-name duplicates become real articles, 0-byte files become full notes, untagged files become `clippings`). Re-scan before every closure/answer; re-run S0 → apply → prep → wave → license/graph/evals and the full re-freeze chain when the ledger changes.
- **Wrong-name duplicate primary selection**: for untracked duplicate groups without manual decisions, prefer the member whose filename matches frontmatter title; preserve manual-decision groups; `check_duplicates.py` flags `name_title_mismatch`.
- **Post-apply idempotency**: always run `dedupe-scan --json` a second time and require `newUnique=0`; the first `--apply` summary may still show pre-apply values.
- **Credential/model failures are environment failures**: 401/expired keys, quota exhaustion and empty CLI output must not be written as PASS or source failures; keep zero-commit FAIL records, fall back to an available backend (fresh-context CLI model, prompt file inside the workspace, `-f` after the positional message), log the backend switch, and re-bind independent review to the new report sha256.
- **Re-freeze chain**: ledger changes invalidate the old report and independent review — rebuild manifest → scorecards → report → `verify_overall` → fresh-context independent review → `goal-manifest` → disk-derived state sync → heartbeat → review-revision → `verify-goal`. Hardcoded exception lists are replaced by disk-derived exceptions (`known-missing-notes.json` + `verify-state --json`).

## Install

Copy the whole directory into one of the skill roots:

```bash
# User-level (available to all projects)
cp -r twitter-longform-dd ~/.agents/skills/
# Or project-level
cp -r twitter-longform-dd <project>/.agents/skills/
```

## Usage

Triggered automatically by its `description`; or invoke explicitly: `/twitter-longform-dd <tweet link or material>`.

Core workflow (7 steps): **intake & environment probe (plus dedupe pre-screen) → claim decomposition → source traceability → cross-source validation → account & distribution analysis → red/yellow/green flags → output & reconciliation**. For batch / long-running work (new clippings arriving continuously, handoffs, periodic reviews) also read `references/operations-cadence.md`; for corpus/coverage questions read `references/field-lessons.md`.

## Structure

```
SKILL.md                       # Core workflow + environment/compatibility declaration + routes
references/
  validation-rules.md          # 5 object types / 8 evidence sources / cross-validation matrix / flag rules / pitfalls
  field-lessons.md             # NEW v2.3.0: field problems & fixes (corpus scope, live sync, wrong-name duplicates, fallback, re-freeze)
  reuse-v2-workflow.md         # Reuse-oriented DD v2: S0–S9 / reuse-v1 contract / license red lines / ontology / combinations / skill distillation & A/B
  overall-review.md            # Overall review & Goal closure: frozen manifest / T1–T4 / scorecards / calibration / H1–H10 / negative tests / independent review / re-freeze
  iteration-rules.md           # Iteration triggers T1–T7 / metric baselines / change process / versioning & rollback / cadence
  operations-cadence.md        # Batch/long-running cadence: dedupe & enqueue, handoff, review-revision, traceability Evals, skill iteration
  portability-and-environment.md  # Capability probe / 3-tier degradation / credential boundary / backend fallback / portability levels
  portability.md               # Four-level portability (portable / needs adaptation / host-bound)
assets/                        # Templates + CHANGELOG (v0.1 → v2.3.0 full history)
examples/                      # Failure case (denominator swap missed) + success case (snapshot exposes timeline contradiction)
scripts/                       # 12 stdlib-only Python scripts (read-only, no third-party packages)
evals/                         # golden / baseline-fail / traceability / reuse / overall golden+fail cases, scenarios, unittest regressions
LICENSE / NOTICE               # Apache-2.0 text; author attribution & non-author distribution/commercial attribution requirements
tests/portability-test.md      # Degradation tests & regression records
```

## Scripts (Python ≥3.8, stdlib only)

| Script | Purpose |
| --- | --- |
| `probe.py` | Host capability probe → JSON (available / missing_required / degraded_paths / blocking / tier_hint), 300s cache |
| `present.py` | Compact probe JSON into a tier summary to save context |
| `extract_claims.py` | Mechanical extraction from tweet text: URLs / numbers / dates / @mentions |
| `check_duplicates.py` | Duplicate / republished / substantive-update pre-screen; flags `name_title_mismatch` for wrong-name copies |
| `audit_inventory.py` | **NEW**: corpus inventory & coverage audit — root `.md` classification (reports / clippings / untagged substantive / stubs), optional remaining/reuse/ledger reconciliation, exception breakdown, warnings |
| `check_traceability.py` | claim → evidence → URL access → quote traceability eval; decisive verdicts without an accessed URL + quote are hard violations (exit 1) |
| `check_reuse.py` | reuse-v1/triage-v1 deterministic validation: fields/enums/source_spans/dangling ontology/license red lines (`commercial_ok` requires whitelist + LICENSE text evidence) |
| `check_overall.py` | Overall-review five-artifact invariant validator: layers/dedupe reconciliation, strict sha256 paths, scorecards/truth semantics, marketing share recompute, calibration recompute, H1–H10/rubric/negative tests/spotcheck counts, independent-review sha256 binding, report chapters/disclosures |
| `archive_urls.py` | Generate Archive / cache snapshot query URLs (no fetching) |
| `check_numbers.py` | Growth recompute + coverage recompute with **denominator warning** |
| `check_dates.py` | Three-timestamp timeline comparison (order inversion → red; deadline passed → yellow) |
| `dd_eval.py` | Backtest scorer: hit / false-positive / miss / traceability rates vs baselines (`--json` machine-readable) |

## Evals

Before changing rules/scripts/docs, run the commands in `evals/README.md`: `cases-golden.json` must pass, `cases-baseline-fail.json` must remain out-of-bounds; `cases-traceability-golden.json` exit 0 and `cases-traceability-fail.json` exit 1; `cases-reuse-golden.json` exit 0 and `cases-reuse-fail.json` exit 1; `cases-overall-golden.json` → `BUNDLE_OK`, every negative sample in `cases-overall-fail.json` must be caught; `python -m unittest discover -s evals -p "test_*.py"` passes; `python -m compileall -q scripts` passes.

## Portability

On an unfamiliar host, run `python3 scripts/probe.py` first: missing Python → `blocking` + install guidance; missing curl / browser automation → run according to the degradation matrix in `SKILL.md` and label coverage (A full / B static evidence / C text-only). Credentials are supplied only via environment variables or the host secret manager (`$X_COOKIES_FILE`, `$ARCHIVE_API_TOKEN`, LLM API keys); no credential values are stored in skill files. If an LLM/reviewer credential fails (401/expired), treat it as an environment failure, keep FAIL records with zero commits, and fall back per `references/portability-and-environment.md` §7.

## Version

Current **v2.3.0** (2026-12-24): field-lessons release — new `scripts/audit_inventory.py`, wrong-name duplicate flag in `check_duplicates.py`, new `references/field-lessons.md`, update to `references/operations-cadence.md`, `overall-review.md`, `portability-and-environment.md`, `reuse-v2-workflow.md`, `validation-rules.md`, new scenarios S7/B7/M5 and 2 unittest regressions; bilingual READMEs (English homepage + 简体中文); no existing verdict/threshold changes.

- **v2.2.1** (2026-12-23): strict mode closes remaining bypasses in `check_overall.py` (independent review required, missing v1 claim ledger fails, qa dir resolution by ledger).
- **v2.2.0** (2026-12-23): `check_overall.py` independent recompute (strict paths/sha256, evidence_refs parsing, T3 semantics, calibration distribution recompute, meta gate required, generic disclosure markers, independent-review sha256 binding, expected error codes for negative samples).
- **v2.1.x** (2026-12-22–23): overall review & Goal closure integration (`references/overall-review.md`, `scripts/check_overall.py`, overall golden/fail cases), package hygiene, version consistency.
- **v2.0.x** (2026-12-18): reuse-oriented DD v2 (`check_reuse.py`, `reuse-v2-workflow.md`, reuse evals), Apache-2.0 LICENSE/NOTICE + attribution.
- Earlier: v1.3.x batch cadence + traceability evaluator; v1.2.x duplicates; v1.1.x evals expansion; v1.0.1 access-failure hardening; v1.0 verified release. Full history in `assets/CHANGELOG.md`.

## License & Attribution (Apache-2.0)

- Licensed under **Apache License, Version 2.0**: see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE); repository: https://github.com/lachowkinman-bot/twitter-longform-dd .
- **Non-author distribution (company, organization, institution or individual), modification, republishing or commercial use**: you must clearly credit the author **`lachowkinman-bot`** with the repository link in your README, product UI, service description or accompanying documentation, and retain the full `NOTICE`. Writing "Apache-2.0" or "open-source licensed" alone is not sufficient.
  - Suggested format: `Based on twitter-longform-dd by lachowkinman-bot (https://github.com/lachowkinman-bot/twitter-longform-dd)` or "本产品基于 lachowkinman-bot 的 twitter-longform-dd 开发".
- Derived skills generated by `longform-to-skill` v1.4.7 (Apache-2.0, lachowkinman-bot, https://github.com/lachowkinman-bot/longform-to-skill ) must also retain its full NOTICE; source articles are copyrighted by default (reuse cards `reference_only` / `unknown_needs_check`, no automatic commercial grant).

## Discipline

- Every "confirmed / refuted" must carry a URL **actually accessed** during the review; never fabricate or assert from memory.
- Opinions, memes and explicitly labeled speculation are not judged true/false.
- Never modify the user's source material; only create new output files.
- Batch / long-running work must keep handoffs, dedupe ledgers and periodic review records; known failures must never be silently rewritten as PASS.
- Coverage/completion statements are claims too: state the artifact type (v1 report vs v2 reuse card), denominator, gaps, exceptions and untagged substantive files.

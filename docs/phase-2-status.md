# Workbeam Phase 2 — Delivery Status

**Last updated:** 5 December 2026  
**Repository:** `aalphablackk/social-setup`  
**Branch:** `feature/research-engine-phase-2`  
**Pull request:** [#3 — Complete the Research Engine](https://github.com/aalphablackk/social-setup/pull/3)  
**Latest code-validation commit:** `11c14ba3a38ea12aa6794e6a11d4516c2d64ae94` (documentation and CI commits follow this baseline)  
**Overall status:** Implementation substantially complete; final acceptance gates remain open. PR is open, draft and unmerged.

## Phase tracker

| Workstream | Scope | Status | Evidence / next action |
|---|---|---|---|
| Phase 1 | Existing Workbeam foundation and research app baseline | Complete | Existing Django application and research models/services retained. |
| 2.1 | Architecture and data audit | Complete | Existing models extended; ownership boundaries and workflow invariants retained. |
| 2.2 | Research planning | Implemented | Provider-consistent planner, distinct angles, validated JSON and query deduplication. |
| 2.3 | Evidence collection | Implemented | General web research, optional website focus, provenance and publication-date normalization. |
| 2.4 | Analysis and intelligence | Implemented | Finding validation, evidence-reference validation and publication-date-aware freshness ranking. |
| 2.5 | Background execution | Implemented; production verification pending | Huey, SQLite local queue, PostgreSQL queue path, bounded retries, duplicate protection and stale-run recovery. |
| 2.6 | Research workspace UX | Implemented | Progress stages, failed-run retry, source date labels, run history and collapsible finding-category totals. |
| 2.7 | Content handoff preparation | Implemented at data-contract level | Structured content opportunities are stored; downstream Content Engine integration is outside Phase 2. |
| 2.8 | Automated regression and local validation | Passed locally | 113 full-suite tests; 4 provider-focused tests; Django check and migration checks passed. |
| 2.9 | Research quality acceptance | Pending | Manually score representative Quick/Standard/Deep results for relevance, evidence support, freshness, disagreement and duplication. |
| 2.10 | Provider cost visibility | Partially implemented | Token accounting exists; cost estimates intentionally remain blank until verified model-specific rates are configured. |
| 2.11 | Production worker acceptance | Pending | Deploy the daemon against the actual Prisma Postgres environment; prove queue-table permissions, enqueue/consume, retry and recovery. |
| 2.12 | Remote CI and final PR acceptance | In progress | Added `.github/workflows/django-ci.yml` for PRs to `main` and pushes to the Phase 2 branch. The first remote run is not yet visible; inspect its result before marking this gate complete. |

## Verified local validation

Reported against commit `11c14ba` on 5 December 2026:

- `python manage.py test ai_providers` — 4 passed.
- `python manage.py test` — 113 passed.
- `python manage.py check` — passed.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- `python manage.py migrate --plan` — no planned migration operations.
- `git diff --check` — clean.
- `git status -sb` — clean and synchronized with origin.

Some tests deliberately log simulated provider, analyzer and evidence failures while asserting recovery behavior. Those expected logs did not fail the suite.

## Research workload baseline

Session #13 has four completed runs (#27–#30), with 43 total findings. Gemini results recorded:

| Depth | Duration | Tavily requests | Unique sources | Provider-reported total tokens |
|---|---:|---:|---:|---:|
| Quick | 124.5s | 2 | 6 | 12,482 |
| Standard | 169.5s | 5 | 25 | 20,880 |
| Deep | 210.6s | 8 | 32 | 28,939 |

These are workload measurements, not a research-quality or cost-efficiency verdict. Cost is unavailable because verified model pricing has not been configured. The earlier OpenAI Deep run predates usage and query-checkpoint telemetry; its missing metrics are unknown, not zero.

## Remaining acceptance gates

### A. Research quality review
1. Use the same research brief for Quick, Standard and Deep.
2. Review a representative sample of findings from each depth.
3. Score relevance, factual support, source independence, freshness, limitations and duplicate/near-duplicate rate.
4. Record useful findings and unsupported claims; fix systemic issues and add regression tests.
5. Do not infer quality from finding count alone.

### B. Production PostgreSQL/Huey smoke test
1. Confirm the Prisma Postgres region and align the Vercel Daemon region with it (the current documented default is `lhr1`).
2. Configure the daemon with the same production Django secret, provider keys, Tavily key and database URLs as the web application.
3. Use the pooled PostgreSQL URL for runtime web and worker traffic; reserve the direct URL for migration/admin operations.
4. Confirm the database role can create Huey queue tables on first startup.
5. Start the daemon and verify it remains healthy.
6. Submit a real research run from the production web app; verify the worker consumes it and persists progress, results and completion.
7. Exercise a controlled transient failure and verify bounded retry without repeating completed searches.
8. Verify stale-run recovery and ensure the web app and daemon use the same queue database/configuration.
9. Record deployment URL, region, timestamps, run ID and sanitized logs. Never record secrets.

This gate cannot be truthfully marked complete until run against the actual deployment environment.

### C. Pricing

Official standard-tier text-token rates checked on 5 December 2026 for the model IDs currently configured in `setup/settings.py`:

| Configured model | Input / 1M tokens | Output / 1M tokens | Effective period |
|---|---:|---:|---|
| `gemini-3.8-flash` | $0.75 | $3.75 | Through 31 December 2026; Google lists $1.50 / $7.50 from 1 January 2027 |
| `gpt-5.6` (alias for GPT-5.6 Sol) | $5.00 | $30.00 | Current standard text-token rates |

Sources: [Google Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing) and [OpenAI GPT-5.6 model pricing](https://developers.openai.com/api/docs/models/gpt-5.6-sol).

Do not enable these values blindly yet. The current usage recorder stores aggregate input/output counts and the estimator applies the standard input rate to all input tokens. It does not separately record cached-input tokens or apply cached-input discounts. Before publishing cost estimates, either extend usage accounting and tests to handle cached tokens per provider, or verify and document that cached input is not used for these calls. Then set rates in the deployment environment and add a dated pricing review reminder for 1 January 2027. Keep fallback-model cost blank unless that exact model's rate is configured.

### D. CI and final review
- Ensure GitHub Actions runs on pull requests to `main` and pushes to the Phase 2 branch.
- Run dependency installation, Django checks, migration consistency checks and the full test suite in CI using a MySQL service matching local development.
- Inspect the final CI run on the latest head commit.
- Complete code review and confirm PR acceptance criteria.
- Keep PR #3 unmerged until the acceptance gates above are closed.

## Out of scope for Phase 2

Direct social-platform integrations, automated publishing/scheduling, video generation, full social-account competitor monitoring and advanced performance analytics remain future phases.

## Change log

- **5 Dec 2026:** Updated local acceptance baseline from 112 to 113 passing tests (code-validation commit `11c14ba`); added this delivery tracker and a MySQL-backed GitHub Actions workflow. Verified official model rates and identified cached-input accounting as a prerequisite for trustworthy cost estimates. Remote CI, quality review and production worker smoke test remain open.

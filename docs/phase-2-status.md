# Workbeam Phase 2 — Delivery Status

**Last updated:** 5 December 2026 (deployment audit follow-up)  
**Repository:** `aalphablackk/social-setup`  
**Branch:** `feature/research-engine-phase-2`  
**Pull request:** [#3 — Complete the Research Engine](https://github.com/aalphablackk/social-setup/pull/3)  
**Latest previously validated code commit:** `7104880d9158ea6fdc9ad2af914665a4d2034e10`  
**Latest code changes awaiting CI:** `7c285985607f924d8841fe7163ce61919d73711f`  
**Overall status:** Research Engine implementation is present; the new deployment safeguards are awaiting CI. Research-quality and production deployment acceptance gates remain open. PR is open, draft and unmerged.

## Deployment audit follow-up — 5 December 2026

A repository audit found that Vercel Functions have a read-only application filesystem apart from /tmp. The previous settings unconditionally created a project-local logs directory and enabled a rotating file handler. The latest code changes now use console-only logging when the Vercel environment variable is set while retaining local rotating-file logging.

The audit also found that a non-PostgreSQL production configuration could select the local SQLite Huey queue. Production now fails configuration unless PostgreSQL is selected when DEBUG=False.

Five regression tests were added for these behaviors. They are **pending CI on code head 7c28598**. The last passing 117-test MySQL run and PostgreSQL queue smoke test remain evidence for code commit 7104880, not for these new changes. No migrations were added.

Supporting audit documents:
- docs/TECHNICAL_ARCHITECTURE.md
- docs/TESTING_AND_QA.md
- docs/SECURITY_AUDIT.md
- docs/PROJECT_HANDOVER.md
- docs/WORKLOG.md

## Phase tracker

| Workstream | Scope | Status | Evidence / next action |
|---|---|---|---|
| Phase 1 | Existing Workbeam foundation and research app baseline | Complete | Existing Django application and research models/services retained. |
| 2.1 | Architecture and data audit | Complete | Existing models extended; ownership boundaries and workflow invariants retained. |
| 2.2 | Research planning | Implemented | Provider-consistent planner, distinct angles, validated JSON and query deduplication. |
| 2.3 | Evidence collection | Implemented | General web research, optional website focus, provenance and publication-date normalization. |
| 2.4 | Analysis and intelligence | Implemented | Finding validation, evidence-reference validation and publication-date-aware freshness ranking. |
| 2.5 | Background execution | Implemented; CI integration verified | Huey, SQLite local queue, PostgreSQL queue path, bounded retries, duplicate protection and stale-run recovery. PostgreSQL schema provisioning is explicit; runtime roles do not need CREATE. |
| 2.6 | Research workspace UX | Implemented | Progress stages, failed-run retry, source date labels, run history and collapsible finding-category totals. |
| 2.7 | Content handoff preparation | Implemented at data-contract level | Structured content opportunities are stored; downstream Content Engine integration is outside Phase 2. |
| 2.8 | Automated regression and CI validation | Passed | 117 full-suite tests passed in GitHub Actions on MySQL 8.4; Django check, migration consistency and migration application passed. Earlier local baseline: 113 tests. |
| 2.9 | Research quality acceptance | Partially addressed; manual review pending | Analyzer now filters empty documents before applying the depth evidence cap, with two regression tests. Still manually score representative Quick/Standard/Deep outputs for relevance, support, freshness, disagreement and duplication. |
| 2.10 | Provider cost visibility | Cached-token-aware implementation added; deployment config pending | Records cached input counts and applies separate cached rates; leaves estimates blank when cached-token details or the matching rate are unavailable. Configure verified model rates in deployment. |
| 2.11 | Production worker acceptance | Partially verified; deployment smoke pending | PostgreSQL 16 CI job provisioned the schema with an admin role and passed queue/schedule/result/counter CRUD as a runtime role without CREATE. Still deploy the Vercel Daemon against the actual Prisma database and verify worker startup, task consumption, retry and recovery. |
| 2.12 | Remote CI and final PR acceptance | CI passed; final review pending | [GitHub Actions run #55](https://github.com/aalphablackk/social-setup/actions/runs/47450806090) passed both MySQL 8.4 and PostgreSQL 16 jobs on head `7104880`; final PR review and production acceptance remain. |

## Verified local validation

Historical local verification reported against commit `11c14ba` on 5 December 2026 (before cached-input accounting was added):

- `python manage.py test ai_providers` — 4 passed.
- `python manage.py test` — 113 passed.
- `python manage.py check` — passed.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- `python manage.py migrate --plan` — no planned migration operations.
- `git diff --check` — clean.
- `git status -sb` — clean and synchronized with origin.

Some tests deliberately log simulated provider, analyzer and evidence failures while asserting recovery behavior. Those expected logs did not fail the suite.

## Latest remote CI verification

GitHub Actions run [#55](https://github.com/aalphablackk/social-setup/actions/runs/47450806090), head `7104880d9158ea6fdc9ad2af914665a4d2034e10`, completed successfully on 5 December 2026:

- `python manage.py check` — passed.
- `python manage.py makemigrations --check --dry-run` — passed.
- `python manage.py migrate --noinput` — passed, including `ai_providers.0003_aiusage_cached_input_tokens`.
- MySQL 8.4 job: `python manage.py test --verbosity 2` — 117 tests passed in 4.877 seconds.
- PostgreSQL 16 job: queue schema provisioned with the admin connection, then queue/schedule/result/counter CRUD passed with a runtime role that had no schema `CREATE` privilege.
- Includes two analyzer evidence-selection tests covering empty high-ranked results and all-empty collections.

The first CI attempt used MySQL 8.0, which Django 6.1 rejects; the workflow was corrected to MySQL 8.4. The next run exposed that analyzer validation tests instantiate the provider, so CI now supplies non-production placeholder API keys. The final run passed. These placeholders are test-only and do not enable external API calls.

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
2. Configure the daemon with the same production Django secret, provider keys, Tavily key and database URLs as the web application; set `DATABASE_SSL_REQUIRE=True` in production.
3. Run `python manage.py initialize_research_queue` once with `WORKBEAM_USE_DIRECT_DATABASE_URL=True` and the direct/admin URL. The web and worker processes now use `create_tables=False` and do not perform DDL at startup.
4. Grant the runtime role schema USAGE, table SELECT/INSERT/UPDATE/DELETE and sequence USAGE/SELECT on the `workbeam_research_*` objects; do not grant schema CREATE.
5. Run `python manage.py check_research_queue` with the pooled runtime URL to verify the deployed database role.
6. Start the Vercel Daemon and verify it remains healthy.
7. Submit a real research run from the production web app; verify the worker consumes it and persists progress, results and completion.
8. Exercise a controlled transient failure and verify bounded retry without repeating completed searches.
9. Verify stale-run recovery and ensure the web app and daemon use the same queue database/configuration.
10. Record deployment URL, region, timestamps, run ID and sanitized logs. Never record secrets.

This gate cannot be truthfully marked complete until run against the actual deployment environment.

### C. Pricing

Official standard-tier text-token rates checked on 5 December 2026 for the model IDs currently configured in `setup/settings.py`:

| Configured model | Input / 1M tokens | Output / 1M tokens | Effective period |
|---|---:|---:|---|
| `gemini-3.8-flash` | $0.75 | $3.75 | Through 31 December 2026; Google lists $1.50 / $7.50 from 1 January 2027 |
| `gpt-5.6` (alias for GPT-5.6 Sol) | $5.00 | $30.00 | Current standard text-token rates |

Sources: [Google Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing) and [OpenAI GPT-5.6 model pricing](https://developers.openai.com/api/docs/models/gpt-5.6-sol).

The usage recorder now stores cached input tokens separately for Gemini and OpenAI. The estimator applies standard input rates only to uncached input and applies a separate cached-input rate to cached tokens. It fails closed (keeps cost blank) if cached-token metadata or the applicable cached rate is missing. Set the following model-specific rates in the deployment environment for the current model IDs: `GEMINI_INPUT_COST_PER_MILLION=0.75`, `GEMINI_CACHED_INPUT_COST_PER_MILLION=0.075`, `GEMINI_OUTPUT_COST_PER_MILLION=3.75`, `OPENAI_INPUT_COST_PER_MILLION=5.00`, `OPENAI_CACHED_INPUT_COST_PER_MILLION=0.50`, `OPENAI_OUTPUT_COST_PER_MILLION=30.00`. Google lists Gemini 3.8 Flash input/output rates changing to $1.50/$7.50 from 1 January 2027; update those deployment values then. These are standard-tier USD rates; confirm the account's billing tier and actual model IDs before enabling. Keep fallback-model cost blank unless that exact model's rates are configured.

### D. CI and final review
- GitHub Actions is configured for pull requests to `main` and pushes to the Phase 2 branch.
- CI run #55 passed both jobs: MySQL 8.4 dependency installation, Django checks, migration consistency, migrations and all 117 tests; PostgreSQL 16 queue schema provisioning and CRUD using a runtime role without schema CREATE.
- Re-run CI for any subsequent code changes and inspect the latest head result.
- Complete code review and confirm PR acceptance criteria.
- Keep PR #3 unmerged until the acceptance gates above are closed.

## Next roadmap after Phase 2 (proposed, not started)

| Future workstream | Status | Scope |
|---|---|---|
| Content Engine | Not started | Turn validated research findings and structured content opportunities into brand-aware content briefs and draft formats. Phase 2 already stores structured opportunities for this handoff. |
| Social publishing and scheduling | Not started; separate scope | Direct social-platform integrations, approval workflows, scheduling and automated publishing. These are explicitly outside Phase 2. |

These are roadmap suggestions derived from the current Phase 2 handoff and out-of-scope notes; they are not represented as approved implementation commitments.

## Out of scope for Phase 2

Direct social-platform integrations, automated publishing/scheduling, video generation, full social-account competitor monitoring and advanced performance analytics remain future phases.

## Change log

- **5 Dec 2026:** Updated local baseline from 112 to 113 tests; added this tracker and MySQL/PostgreSQL GitHub Actions jobs; implemented cached-input-aware usage accounting and migration; improved analyzer evidence selection; introduced explicit Huey schema provisioning and runtime least-privilege checks. CI run #55 passed 117 tests on MySQL 8.4 and PostgreSQL queue CRUD on a restricted runtime role. Manual research quality review and Vercel/Prisma production worker smoke test remain open.

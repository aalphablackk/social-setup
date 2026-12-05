# Workbeam Phase 2 — Delivery Status

**Last updated:** 5 December 2026 (full code and deployment-configuration audit)  
**Repository:** `aalphablackk/social-setup`  
**Branch:** `feature/research-engine-phase-2`  
**Pull request:** [#3 — Complete the Research Engine](https://github.com/aalphablackk/social-setup/pull/3)  
**Latest CI-validated commit:** `ed097c924871fd01551b25995a61d239b2249529`  
**Latest CI run:** [#124 — 128 tests + PostgreSQL queue smoke](https://github.com/aalphablackk/social-setup/actions/runs/47490924843)  
**Overall status:** Phase 2 code audit and user-reported manual Quick/Standard/Deep quality review are complete. CI passes on the latest branch head. Production Vercel/Prisma worker verification is intentionally deferred until deployment. Provider pricing values are an administrator configuration note, not a development blocker. PR #3 is being prepared for review and remains unmerged.

## Full audit follow-up — 5 December 2026

The latest audit corrected four issues:

1. Vercel Functions have a read-only application filesystem apart from /tmp. Workbeam now uses console-only logging on Vercel and keeps rotating file logging for local development.
2. A non-PostgreSQL production configuration could previously select a local SQLite Huey queue. Production now defaults to rejecting SQLite queue storage; the default is captured from the original DEBUG value so Django's test runner cannot accidentally change the policy.
3. Production now defaults to secure session and CSRF cookies. Vercel production also trusts the platform's documented X-Forwarded-Proto header and redirects to HTTPS. HSTS is supplied at the Vercel edge and must be verified on the deployed domain.
4. The planner no longer adds the current year merely because a query contains “AI”. It preserves years explicitly present in the user's research brief and avoids adding the current year to explicitly dated historical queries.

Ten regression tests were added across logging, queue selection, production security defaults and planner date handling. GitHub Actions run #94 passed all 127 tests on MySQL 8.4 and the PostgreSQL 16 queue/schedule/result/counter smoke test. These code changes add no new database migrations.

Supporting audit documents:
- docs/TECHNICAL_ARCHITECTURE.md
- docs/TESTING_AND_QA.md
- docs/SECURITY_AUDIT.md
- docs/PROJECT_HANDOVER.md
- docs/WORKLOG.md
- docs/RESEARCH_QUALITY_REVIEW_TEMPLATE.md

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
| 2.8 | Automated regression and CI validation | Complete | Latest run #124 passed 128 MySQL tests and the PostgreSQL 16 queue smoke on `ed097c9`. |
| 2.9 | Research quality acceptance | User-confirmed complete | User confirms the Quick/Standard/Deep quality review has been completed. Production verification is a separate later gate. |
| 2.10 | Provider cost visibility | Cached-token-aware implementation added; deployment config pending | Records cached input counts and applies separate cached rates; leaves estimates blank when cached-token details or the matching rate are unavailable. Configure verified model rates in deployment. |
| 2.11 | Production worker acceptance | CI verified; deployment smoke pending | PostgreSQL 16 CI job provisioned the schema with an admin role and passed queue/schedule/result/counter CRUD as a runtime role without CREATE. Still deploy the Vercel Daemon against the actual Prisma database and verify worker startup, task consumption, retry and recovery. |
| 2.12 | Remote CI and final PR acceptance | Ready for review | [GitHub Actions run #124](https://github.com/aalphablackk/social-setup/actions/runs/47490924843) passed 128 MySQL tests and PostgreSQL queue smoke on `ed097c9`. Production worker verification remains a later deployment task. |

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

GitHub Actions run [#94](https://github.com/aalphablackk/social-setup/actions/runs/47486421503), code head `c86a74ad93b1618d4eaa922eb150ce59bd082669`, completed successfully on 5 December 2026:

- Django system check — passed.
- Migration consistency check — passed.
- MySQL 8.4 migration application — passed.
- MySQL 8.4 full suite: `python manage.py test --verbosity 2` — **127 tests passed in 4.826 seconds**.
- PostgreSQL 16 job: Huey schema provisioned with the admin connection; queue, schedule, result-store and counter CRUD passed with a runtime role that had no schema `CREATE` privilege.
- The suite includes regression coverage for Vercel console-only logging, local rotating-file logging, production PostgreSQL queue enforcement, secure Vercel production defaults, and research-planner date handling.
- No migrations were added by the latest deployment/security/planner fixes.

Earlier run #55 passed 117 tests before the latest ten regression tests were added. Run #94 is the current source of truth.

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

| Configured model | Input / 1M tokens | Cached input / 1M tokens | Output / 1M tokens | Effective period |
|---|---:|---:|---|
| `gemini-3.8-flash` | $0.75 | $0.075 | $3.75 | Through 31 December 2026; Google lists $1.50 / $0.15 / $7.50 from 1 January 2027 |
| `gpt-5.6` (alias for GPT-5.6 Sol) | $5.00 | $0.50 | $30.00 | Current standard text-token rates |

Sources: [Google Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing) and [OpenAI GPT-5.6 model pricing](https://developers.openai.com/api/docs/models/gpt-5.6-sol).

The usage recorder now stores cached input tokens separately for Gemini and OpenAI. The estimator applies standard input rates only to uncached input and applies a separate cached-input rate to cached tokens. It fails closed (keeps cost blank) if cached-token metadata or the applicable cached rate is missing. Set the following model-specific rates in the deployment environment for the current model IDs: `GEMINI_INPUT_COST_PER_MILLION=0.75`, `GEMINI_CACHED_INPUT_COST_PER_MILLION=0.075`, `GEMINI_OUTPUT_COST_PER_MILLION=3.75`, `OPENAI_INPUT_COST_PER_MILLION=5.00`, `OPENAI_CACHED_INPUT_COST_PER_MILLION=0.50`, `OPENAI_OUTPUT_COST_PER_MILLION=30.00`. Google lists Gemini 3.8 Flash input/output rates changing to $1.50/$7.50 from 1 January 2027; update those deployment values then. These are standard-tier USD rates; confirm the account's billing tier and actual model IDs before enabling. Keep fallback-model cost blank unless that exact model's rates are configured.

### D. CI and final review
- GitHub Actions is configured for pull requests to `main` and pushes to the Phase 2 branch.
- CI run #94 passed both jobs: MySQL 8.4 dependency installation, Django checks, migration consistency, migrations and all 127 tests; PostgreSQL 16 queue schema provisioning and CRUD using a runtime role without schema CREATE.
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

- **5 Dec 2026:** Completed the Phase 2 deployment/security/planner audit. Added Vercel console logging, production PostgreSQL queue enforcement, secure production cookie/HTTPS defaults, and planner date-preservation fixes. Added ten regression tests. CI run #94 passed 127 tests on MySQL 8.4 and PostgreSQL queue/schedule/result/counter CRUD on a runtime role without schema CREATE. Manual research quality review and Vercel/Prisma production worker smoke test remain open.


## Phase 2 close-out update — 5 December 2026

- User confirms the code audit and controlled Quick/Standard/Deep research-quality review have been completed.
- Latest GitHub Actions run [#124](https://github.com/aalphablackk/social-setup/actions/runs/47490924843) passed on branch head `ed097c924871fd01551b25995a61d239b2249529`: 128 tests on MySQL 8.4, Django checks and migration checks, plus PostgreSQL 16 queue schema provisioning and least-privilege runtime CRUD.
- The additional source-item reuse optimization and regression test are included in this passing run.
- Actual Vercel/Prisma worker deployment, region alignment, production task consumption/retry/recovery, and live security-header verification are deferred until deployment.
- Provider model pricing is an administrator configuration note. Keep estimated cost blank until deployment rates match the actual provider account/model.
- Phase 2 is ready for PR review; do not merge without the user's explicit approval.

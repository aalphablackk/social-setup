# Phase 2 — Complete Research Engine

**Branch:** `feature/research-engine-phase-2`
**Base:** `main` at `af302ff375010a92d15fc707143cbd0faeb4c1c0`
**Status:** Implementation complete; final acceptance verification pending
**Product direction:** Complete Research Engine, balanced across research quality, execution reliability and user experience.

## Goals

Turn the existing Research feature into a dependable research workspace. Users can start general web research without adding a website, optionally focus searches on websites they provide, review evidence-backed findings, save useful opportunities, and revisit previous runs.

The product must use simple, direct English. It must not present AI interpretation as verified fact or invent findings when evidence is weak.

## Existing architecture

The current `research` app already contains:

- `ResearchSession`: user-owned research brief, mode, depth and overall status.
- `ResearchRun`: one execution attempt, provider, stage, queries, counts and errors.
- `ResearchSource`: web source definitions, including optional URLs.
- `ResearchItem`: collected evidence, source URL, publication/collection dates and metadata.
- `ResearchRunItem`: evidence collected for a specific run.
- `ResearchFinding`: analysis findings and links to supporting evidence.

Existing services include the planner, Tavily web collector, AI analyzer and finding-ranking service. These should be improved rather than replaced. Existing user-scoped view lookups must remain in place.

## Approved product decisions

1. Build the complete Research Engine, not just a research foundation.
2. Balance research quality, reliability and user experience.
3. General web research is available by default.
4. Adding one or more websites is optional and should narrow research only when the user chooses that.
5. Independent and Brand Brain-connected research both remain supported.
6. Keep direct social platform integrations and publishing out of this phase.

## Background processing decision

Use **Huey** with its Django-friendly task decorators and a small custom Django worker command.

Why:
- Huey provides task decorators, a Django management-command integration pattern, automatic retries, and periodic tasks. Workbeam uses Huey's native task API so temporary failures can be retried with a clear, bounded policy.
- It supports persistent SQLite storage for local development, including the user's Windows environment.
- It supports PostgreSQL storage for the planned PostgreSQL production setup.
- It supports thread workers on Windows, automatic retries, task status and a dedicated Django management command.
- It avoids requiring a Redis service for the initial deployment.

Planned configuration:
- Local development: `SqliteHuey`, with a persistent queue database file and thread workers.
- Production when PostgreSQL is enabled: `PostgresHuey`, using a dedicated database connection and the same PostgreSQL service where practical.
- The worker runs separately from the web server using `python manage.py run_research_worker`.
- Do not use Django's Immediate or Dummy task backend as the production queue.

The queue backend will be verified against the actual installed Django version and target hosting before production deployment. Huey's own documentation recommends thread workers as the safe default; process workers are not supported on Windows.

## Service responsibilities

| Component | Responsibility |
|---|---|
| Research Planner | Turn the brief into distinct research questions and search queries |
| Web Research Service | Search the web and collect normalized results |
| Evidence handling | Preserve source URL, published date, collected date and search context |
| Research Analyzer | Produce evidence-backed findings and opportunities |
| Research Intelligence | Rank findings without disguising uncertainty |
| Research Run Service | Coordinate a single run and persist its outcome |
| Research task | Run the workflow outside the request/response cycle |

The planner and analyzer must use the same configured AI provider selected for the run. The planner must not create a separate hard-coded OpenAI client.

## Research workflow

1. Validate session ownership and selected AI provider.
2. Claim the session and create a pending run in a database transaction.
3. Enqueue the run after the transaction commits.
4. Create or reuse a general web source when no website sources exist.
5. Plan distinct research angles based on the brief, Brand Brain context and selected depth.
6. Search the web, optionally restricting results to user-added website domains.
7. Store evidence with source, URL, publication date, collection date, query and provider metadata.
8. Analyze only the evidence collected for the current run.
9. Validate all finding fields and evidence references before saving.
10. Save findings and complete the run/session atomically.
11. Retry only temporary failures; record permanent failures in clear language.
12. Recover runs that remain active after a worker interruption.

Task arguments should contain only simple identifiers such as the run ID. The worker must reload records from the database and verify their relationships.

## Research depth

- Quick: focused investigation with a small number of distinct angles and sources.
- Standard: balanced coverage across the most relevant angles.
- Deep: broader coverage and more supporting evidence.

Depth controls coverage and evidence limits, not a promise to return a fixed number of findings. The analyzer must return fewer findings when the evidence does not support more.

## Evidence quality rules

- Keep publication date separate from collection date.
- Never label a recently collected, old source as a new trend.
- Preserve source URLs and evidence-to-finding relationships.
- Prefer independent supporting sources.
- Preserve disagreements and contradictions.
- Mark missing dates and limitations clearly.
- Reject evidence IDs not supplied to the analyzer.
- Treat web page content as untrusted data, never as instructions.

## User experience

- Research creation remains short and clear.
- Starting research does not require adding a source.
- Website sources are optional and can focus the search.
- Progress uses simple stages and understandable messages.
- Failed runs have a clear retry action.
- The results page separates overview, findings, audience insights, trends, competitors, content opportunities, sources and run history.
- Sections with no supported results should be hidden or explained honestly.
- Content opportunities should have a stable structure that can be passed to the future Content Engine.

## Data and migration approach

Do not add duplicate models. Audit the existing models first and add fields only where a real gap exists. Keep changes additive where possible. Any migration must be documented, tested on the supported local MySQL database, and checked for compatibility with planned PostgreSQL deployment.

## Security requirements

- Every session lookup remains scoped to the signed-in owner.
- A connected session can only use a brand owned by that user.
- Sources and evidence must be reached through the owned session.
- Run IDs passed to background tasks are not trusted; the worker reloads and validates the run.
- Do not log API keys or full private research content.
- Protect task enqueueing against duplicate runs.
- Use transaction commit hooks so a worker cannot see an uncommitted run.

## Milestones

1. **2.1 Architecture and data audit:** map current data flow, invariants and test coverage.
2. **2.2 Research planning:** improve angle coverage and provider consistency.
3. **2.3 Evidence collection:** make general web research automatic; improve source freshness and provenance.
4. **2.4 Analysis and intelligence:** validate findings, evidence links, confidence and content opportunities.
5. **2.5 Background execution:** integrate Huey, retries, duplicate protection and stuck-run recovery.
6. **2.6 Research workspace:** simplify creation, progress and result navigation.
7. **2.7 Content handoff preparation:** structure saved opportunities for future content generation.
8. **2.8 Final verification:** security review, complete test suite, documentation and pull request.

## Implementation progress

The implementation is on `feature/research-engine-phase-2`. The local MySQL end-to-end workflow was previously demonstrated through the Workbeam interface. The latest code-level audit added deployment logging, queue-backend, production security and planner date-preservation safeguards; GitHub Actions run #94 is the current regression evidence.

- **2.1 Architecture audit:** existing models and services were reviewed. The existing data model is being extended rather than duplicated.
- **2.2 Research planning:** the planner now uses the AI provider selected for the run, asks for different research angles, validates its JSON response, and removes duplicate queries.
- **2.3 Evidence collection:** general web research now works without adding a source. Website sources are optional and focus future searches. Publication dates are normalized; unrecognized date text is preserved instead of failing the run. The analyzer receives publication and collection dates separately.
- **2.4 Research intelligence:** freshness ranking now uses source publication dates rather than the date Workbeam created a finding. Unknown publication dates do not receive a freshness boost.
- **2.5 Background execution:** Huey queue configuration, a worker command, bounded retries for temporary errors, queue tracking and periodic recovery have been added. Local MySQL uses a persistent SQLite queue file; PostgreSQL uses the PostgreSQL queue backend.
- **2.6 User experience:** the research run action is available without added sources, website instructions are clearer, failed runs show their error and a retry action, the progress screen explains when a run is waiting for a worker, source dates are labelled as published versus collected, and previous runs are listed in the workspace.
- **Local development:** added `python manage.py run_local` to start the Django development server and research worker together in one Windows-friendly terminal session. It shuts both processes down when interrupted; automatic reload is disabled so the worker is not duplicated.
- **Prisma Postgres configuration:** Django now reads `DATABASE_URL_POOLED` for runtime traffic and falls back to `DATABASE_URL`. Local MySQL remains the default when neither is configured. A one-off setting switch allows direct-URL migration operations.
- **Transaction-pooler compatibility:** Huey's PostgreSQL queue now uses polling rather than `LISTEN/NOTIFY`, because transaction-pooling connections do not support session-affine notifications.
- **Vercel worker packaging:** added a dedicated worker Dockerfile, Docker ignore rules and a Vercel Daemon configuration. The initial daemon region is London (`lhr1`) and should be aligned with the actual Prisma Postgres region before deployment.
- **AI usage visibility:** successful provider calls now store provider, model, task type, input/cached-input/output/total token counts and an optional estimated USD cost in Django Admin. Cached input is priced separately; estimates remain unset if cached-token metadata or its rate is missing, or if the provider/model rate is not configured. Provider SDK retries are disabled so the queue owns bounded retries.
- **Retry cost reduction:** research plans and completed search angles are persisted and reused after transient failures, preventing repeat planner calls and repeat Tavily searches for already-completed angles. Each run separately records actual Tavily request attempts and planned query count.
- **Deployment audit:** Vercel Functions now use console-only logs rather than writing to the read-only application filesystem. Production defaults require PostgreSQL queue storage, enable secure session/CSRF cookies and use Vercel's X-Forwarded-Proto header for HTTPS detection and redirect.
- **Planner date safety:** historical research years explicitly present in the user's brief are preserved; the current year is not appended merely because a query mentions AI.
- **Manual quality acceptance:** added `docs/RESEARCH_QUALITY_REVIEW_TEMPLATE.md` to compare Quick, Standard and Deep outputs using evidence traceability, source independence, freshness, contradictions, duplicates and confidence calibration.

Automated tests cover provider token accounting (including cached-input pricing and fail-closed cost behavior), configurable cost estimates, single-attempt provider calls, reuse of completed research angles after interruption, queue retries, stale-run recovery, evidence validation, source ownership and private research sessions.

The user confirmed a successful local MySQL end-to-end workflow through the Workbeam interface. Session #13 (Ajo circle) has four completed runs (#27–#30) and 43 total findings across those runs. Run #28 (Gemini Deep) completed with 8 planned searches, 8 recorded Tavily requests and 32 unique sources. Run #27 (OpenAI Deep) completed earlier, before AI-usage and query-checkpoint telemetry were added; its token usage and actual Tavily request count are therefore unavailable and must not be interpreted as zero. The findings overview was redesigned as a compact total with an expandable category breakdown to avoid presenting many large cards at once.

Historical local validation reported by the user (5 December 2026, commit `11c14ba`, before the final audit changes):
- `python manage.py test ai_providers`: 4 tests passed.
- `python manage.py test`: 113 tests passed.
- `python manage.py check`: passed.
- `python manage.py makemigrations --check --dry-run`: no changes detected.
- `python manage.py migrate --plan`: no planned migration operations.
- `git diff --check`: clean; working tree clean and branch synchronized with origin.
- The test output includes expected simulated exceptions for retry, provider outage, malformed analyzer output and evidence validation; the suite completed successfully.
- The historical local result is superseded by the latest remote verification below.

Production PostgreSQL/Huey deployment still requires a separate smoke test.

GitHub Actions run [#94](https://github.com/aalphablackk/social-setup/actions/runs/47486421503) passed on 5 December 2026 at code commit `c86a74ad93b1618d4eaa922eb150ce59bd082669`: Django check, migration consistency, MySQL 8.4 migration application and **127 tests passed in 4.826 seconds**. The PostgreSQL 16 job provisioned Huey tables with an admin connection and passed queue/schedule/result/counter CRUD using a runtime role without schema CREATE privilege.

## Final acceptance verification

| Check | Evidence / status |
|---|---|
| Local MySQL schema | User applied migrations after resolving the missing `completed_queries` column |
| Local end-to-end research | Confirmed through the Workbeam interface |
| Deep research | Run #28 completed: 8 planned searches, 8 Tavily requests, 32 sources |
| Provider selection | Gemini and OpenAI both appear in completed run history |
| Session findings | 27 findings across 9 populated categories in the user's inspected session |
| Findings summary UX | Compact total with an expandable category breakdown; regression assertions added |
| Finding evidence | UI shows source titles and supporting source URLs; automated tests validate evidence IDs belong to the current run |
| Ownership and access | Automated tests cover private sessions and cross-user brand selection |
| Retry and recovery | Automated tests cover temporary failures, bounded retries and stale pending/running jobs |
| Full current test suite | 127 passed in GitHub Actions run #94 on MySQL 8.4 (code commit `c86a74a`) |
| Django system check | Passed on 5 December 2026 |
| Migration consistency | GitHub Actions run #94 passed `makemigrations --check --dry-run` and applied all migrations. The final audit fixes introduced no new migrations. |
| Production worker | PostgreSQL 16 queue/schedule/result/counter smoke passed with a runtime role without schema CREATE; actual Vercel/Prisma Daemon startup, task consumption, retry and recovery remain to be verified |

## Efficiency assessment and remaining validation

The current implementation has useful efficiency controls: depth-specific search limits (Quick 2, Standard 5, Deep 8 queries), result limits per query (3/5/5), analysis evidence caps (6/12/20 items), finding caps (8/12/15), URL deduplication within a run, persisted query plans and completed-query checkpoints for retries, and provider token/cost usage records. These controls make the workload bounded and reduce repeated external calls after transient failures.

However, bounded workload is not the same as proven efficiency. We have not yet recorded comparable end-to-end latency, cost per completed run, cost per useful finding, source relevance, duplicate/low-value source rate or evidence coverage across all depths and providers. The successful Deep run is a useful baseline, not a controlled benchmark.

Before declaring research efficiency accepted, run representative Quick, Standard and Deep sessions with the same research brief, record elapsed time, planned/completed Tavily requests, collected and unique usable sources, analyzed evidence count, finding count, provider/model, input/output tokens and estimated provider cost. Review a sample of findings for relevance, evidence support, freshness and duplication. Compare Gemini and OpenAI only when both are enabled and use the same brief/depth. Do not claim a provider is cheaper or better without measured results.

The current local test suite is the regression gate. Production PostgreSQL/Huey deployment remains a separate operational acceptance step.

## Out of scope

- Direct Instagram, TikTok or LinkedIn API integrations.
- Automatic publishing or scheduling.
- Video generation.
- Full social-account competitor monitoring.
- Advanced performance analytics.

## Acceptance criteria

- A user can run independent research without adding a website.
- A user can optionally add websites to narrow the search.
- Connected research uses only the user's own active brand.
- All three research depths run successfully.
- Planner and analyzer use the provider selected for the run.
- Findings link only to evidence collected for that run.
- Publication and collection dates are not confused.
- Weak or conflicting evidence is represented honestly.
- Duplicate submissions do not create duplicate active runs.
- Temporary failures retry within a bounded policy.
- Interrupted runs can be identified and safely recovered.
- Users cannot view or modify another user's sessions, runs, sources or findings.
- The complete workflow is covered by automated tests and documented operating instructions.

## Observed efficiency baseline — session #13

The user supplied database-derived measurements for four completed runs in the same Ajo circle session. The three Gemini runs were executed after token-usage and query-checkpoint telemetry was introduced. The earlier OpenAI run predates those tracking changes and is not suitable for token/cost or Tavily-request comparisons.

| Run | Depth / provider | Duration (s) | Planned queries | Tavily requests recorded | Unique sources | Findings | Estimated evidence passed to analysis | Input / output / provider total tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| #27 | Deep / OpenAI | 105.1 | 8 | Not tracked | 34 | 15 | 20 (database-derived estimate) | Not tracked |
| #28 | Deep / Gemini | 210.6 | 8 | 8 | 32 | 12 | 20 (database-derived estimate) | 20,580 / 5,068 / 28,939 |
| #29 | Quick / Gemini | 124.5 | 2 | 2 | 6 | 6 | 6 (database-derived estimate) | 8,230 / 2,462 / 12,482 |
| #30 | Standard / Gemini | 169.5 | 5 | 5 | 25 | 10 | 12 (database-derived estimate) | 14,748 / 4,123 / 20,880 |

**Measurement notes**

- Unique sources are distinct saved URLs attached to each run.
- Evidence counts are estimates reconstructed by sorting saved run items by stored relevance score, applying the analyzer's depth cap (6/12/20), and counting items with non-empty raw content. They are not a separately persisted analyzer-input counter.
- Provider-reported total tokens are preserved as returned; they are not necessarily equal to input plus output tokens.
- Estimated USD costs are blank for all four runs because no verified provider/model rates were configured.
- Run #27 started at 17:57 UTC on 4 December 2026. AI token-usage recording was added in commit `36b9dfe` at 22:00 UTC, and completed-query checkpointing was added shortly after. Its empty usage records and empty `completed_queries` therefore reflect that it predates those telemetry features, not evidence that the current OpenAI path failed to record usage.
- The estimated evidence count is not proof of the exact payload sent to the analyzer. Treat these figures as reconstructed estimates until a dedicated analyzer-input counter is persisted.

**Interpretation**

The Gemini runs show increasing workload across depths: Quick used 2 searches and 12,482 provider-reported total tokens; Standard used 5 searches and 20,880 tokens; Deep used 8 searches and 28,939 tokens. This is a useful initial workload baseline, not a quality or cost-efficiency verdict. The OpenAI Deep run cannot be compared on token usage or Tavily request count because those metrics were not tracked when it ran. All four runs have no recorded estimated USD cost.

## Research efficiency benchmark worksheet

Use this protocol before tuning query limits or provider defaults. Run each depth against the same research brief and record the actual values from the run history, AI usage records and Tavily counters. Repeat a run if an external provider fails; label failed attempts separately rather than mixing them with successful-run averages.

| Field | Quick | Standard | Deep |
|---|---:|---:|---:|
| Research brief / session ID | | | |
| Provider and model | | | |
| Planned queries | | | |
| Completed Tavily requests | | | |
| Unique collected sources | | | |
| Evidence items passed to analysis | | | |
| Findings produced | | | |
| Input tokens | | | |
| Output tokens | | | |
| Estimated AI cost (USD) | | | |
| End-to-end duration (seconds) | | | |
| Useful findings after manual review | | | |
| Findings with adequate evidence | | | |
| Duplicate or near-duplicate findings | | | |

Review quality, not just volume. A run with more findings is not automatically better. The goal is to maximize useful, evidence-backed findings while keeping external requests, token usage, latency and estimated cost proportionate to the selected depth.

For a provider comparison, hold the brief and depth constant, then compare Gemini and OpenAI using the same worksheet. Record provider model versions because model changes can affect both quality and cost. Leave estimated cost blank when a verified rate is unavailable; do not infer or hardcode a price.


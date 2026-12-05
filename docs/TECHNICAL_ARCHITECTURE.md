# Workbeam — Technical Architecture

**Current implementation:** Phase 2 Research Engine  
**Repository:** aalphablackk/social-setup  
**Primary application:** Django 6.1.1 / Python 3.12

## System overview

Workbeam is a modular Django application. The current repository contains the account, brand, AI provider, dashboard and research modules. The Research Engine is implemented inside the existing research app; it reuses the established session, source, evidence and finding models rather than introducing a second research subsystem.

## Runtime components

| Component | Responsibility |
|---|---|
| Django web application | Authentication, brand context, research creation, progress and results |
| research app | Research sessions, runs, sources, evidence, findings, views and workflow orchestration |
| ai_providers app | Provider selection, AI requests and token/cost usage records |
| Tavily | External web search and raw result collection |
| Huey | Durable task queue, scheduled recovery and task result storage |
| Vercel Daemon | Separate long-running research worker process |
| MySQL 8.4+ | Local development database |
| Prisma Postgres | Planned production application database and Huey queue storage |

## Research data model

- ResearchSession: owner, optional brand, research brief, mode, depth, summary and current status.
- ResearchRun: one execution attempt, selected provider, depth, stage, status, task ID, retry count, timestamps, search/query checkpoints and usage counters.
- ResearchSource: user-selected web domains or automatically created general-web source.
- ResearchItem: normalized evidence, URL, raw content, publication date, collection date and metadata.
- ResearchRunItem: joins evidence to the run that collected it.
- ResearchFinding: structured finding, confidence, importance, limitations, content opportunities and supporting evidence links.

All user-facing session/source/evidence access must remain scoped through the authenticated session owner.

## Research execution flow

1. The signed-in user creates an independent or brand-connected research session.
2. The user selects Quick, Standard or Deep and an enabled AI provider.
3. The web request claims the session and creates a pending run in a transaction.
4. A transaction commit callback enqueues only the run identifier.
5. The worker reloads the run and session from the database, checks state and records an attempt.
6. The planner creates distinct queries with the provider selected for the run.
7. Tavily collects public web results; source URLs, publication dates and collection dates are retained.
8. Completed queries and collected evidence are checkpointed so transient retries do not needlessly repeat completed searches.
9. The analyzer receives only evidence collected for that run and validates finding fields and evidence IDs.
10. Findings, run completion and session completion are persisted atomically.
11. Huey retries classified transient errors with a bounded attempt count. A periodic task recovers stale pending/running records.

## Queue and database configuration

- Local DEBUG=True development uses SqliteHuey at logs/research-queue.db.
- Production defaults WORKBEAM_ALLOW_SQLITE_QUEUE to false (derived from DEBUG when settings load) and therefore requires PostgreSQL-backed Huey storage. Local DEBUG=True defaults it to true. This policy is not tied to Django's mutable test-runner DEBUG value.
- Production uses PostgresHuey with create_tables=False, a fixed workbeam_research table prefix and polling mode.
- Polling mode is intentional for transaction-pooler compatibility; PostgreSQL LISTEN/NOTIFY requires session affinity.
- Provision Huey tables once with python manage.py initialize_research_queue using the direct/admin connection.
- Web and worker runtime roles use the pooled connection and DML permissions only. They must not need schema CREATE.
- Run python manage.py check_research_queue with the runtime role before starting the worker.

## Deployment topology

The repository includes vercel.toml and Dockerfile.research-worker for a Vercel Daemon. Vercel Daemons entered public beta in October 2026; they run in production, use a configured instance count and do not provide persistent local storage. The queue and all durable task state therefore remain in PostgreSQL. The daemon and web application must share the same Django secret, provider credentials, Tavily key and PostgreSQL database configuration. Confirm the actual Prisma Postgres region and align the daemon region; lhr1 is only the current configured default, not verified deployment metadata. See https://vercel.com/changelog/vercel-daemons-is-now-in-public-beta.

## Logging

Local development writes to console and a rotating file under logs/. Vercel Functions have a read-only application filesystem except for temporary /tmp storage. Workbeam now selects console-only logging when the Vercel environment variable is set, allowing platform runtime logs to capture output without attempting to create or write inside the deployed application directory. In production, secure session and CSRF cookies are enabled; Vercel deployments also trust the documented X-Forwarded-Proto header and redirect to HTTPS. Vercel's edge supplies HSTS by default, but the actual production domain must still be checked. See https://vercel.com/docs/headers/request-headers and https://vercel.com/docs/headers/response-headers.

## Configuration source of truth

See .env.example, setup/settings.py, research/queue.py, vercel.toml and the production setup section in README.md. Never copy real secrets into documentation or commits.

## Architecture decisions

- Retain the existing Django app and models; extend rather than rewrite.
- Use one selected provider consistently for planning and analysis within a run.
- Persist run checkpoints to avoid repeating paid search work after transient failures.
- Use Huey rather than request-thread background execution for durable work.
- Use PostgreSQL for production queue durability; SQLite is local-development only.
- Provision queue schema explicitly and keep runtime database roles away from DDL.
- Keep social publishing and scheduling outside Phase 2.

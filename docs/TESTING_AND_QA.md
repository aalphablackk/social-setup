# Workbeam — Testing and QA

**Scope:** Phase 2 Research Engine and deployment configuration  
**Source of truth:** GitHub Actions on feature/research-engine-phase-2

## Automated test strategy

| Level | Coverage |
|---|---|
| Django system checks | Application and settings configuration |
| Migration checks | Detect model changes without committed migrations |
| Migration application | Apply the schema to the CI MySQL service |
| Unit tests | Planner, analyzer, intelligence, usage accounting and error mapping |
| Service/integration tests | Tavily collection, source filtering, publication dates, evidence provenance and run persistence |
| View and permission tests | Session creation, owner-scoped access, provider validation, POST-only actions and duplicate-run protection |
| Queue tests | Retry classification, bounded attempts, stale recovery and task state transitions |
| PostgreSQL smoke test | Huey schema provisioning and queue/schedule/result/counter operations under a restricted runtime role |
| Deployment configuration tests | Vercel console-only logging and production PostgreSQL queue enforcement |

## Reproducible commands

Run from the repository root after activating the project's virtual environment:

~~~cmd
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
python manage.py test research
python manage.py test ai_providers
python manage.py test
git diff --check
git status -sb
~~~

For production PostgreSQL queue checks, configure the direct/admin URL and run python manage.py initialize_research_queue once. Then switch to the pooled runtime URL and run python manage.py check_research_queue.

## Verified remote evidence

- GitHub Actions run #55 passed on code commit 7104880d9158ea6fdc9ad2af914665a4d2034e10: Django check, migration consistency, migration application and 117 tests on MySQL 8.4; PostgreSQL 16 queue/schedule/result/counter CRUD passed using a runtime role without schema CREATE.
- Run #63 passed on the later documentation-only head 1a5e9ed; it did not include the subsequent Vercel logging and production queue safeguards.
- Five deployment-configuration regression tests have now been added for Vercel logging, local file logging and production/local queue backend selection. Their result on the latest code head is pending a new Actions run. Do not report 122 tests as passing until that run completes.

## Manual acceptance still required

1. Run the same representative research brief through Quick, Standard and Deep.
2. Review relevance, direct evidence support, source independence, freshness, contradictions, limitations and near-duplicate findings.
3. Verify provider usage and estimated cost against the actual selected model and billing tier.
4. Deploy the Vercel Daemon against the real Prisma Postgres environment.
5. Verify worker health, task consumption, progress persistence, bounded retry and stale-run recovery in the deployed environment.
6. Review the user workflow in a browser at desktop, tablet and narrow mobile widths.

## Failure handling

When a test fails, preserve the failure output, identify whether the cause is code, test fixture, configuration or environment, fix the root cause, and rerun focused plus full regression coverage. Never weaken an assertion just to obtain a green build.

## Current limitation

The repository connector can inspect and update source files and GitHub Actions, but it does not provide this session with the owner's local .env, production Vercel environment, Prisma credentials or a browser session into the deployed Workbeam app. Production smoke testing and real research-quality scoring therefore remain external acceptance gates.

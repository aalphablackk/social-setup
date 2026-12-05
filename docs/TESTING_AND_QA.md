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
| Deployment configuration tests | Vercel console-only logging, production PostgreSQL queue enforcement, secure Vercel HTTPS/cookie defaults and local-mode preservation |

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

GitHub Actions run [#94](https://github.com/aalphablackk/social-setup/actions/runs/47486421503) passed on code commit c86a74ad93b1618d4eaa922eb150ce59bd082669:

- Django system check — passed.
- Migration consistency check — passed.
- MySQL 8.4 migration application — passed.
- MySQL 8.4 full suite: python manage.py test --verbosity 2 — **127 tests passed in 4.826 seconds**.
- PostgreSQL 16 job provisioned the Huey schema with an admin connection and passed queue, schedule, result-store and counter CRUD using a runtime role without schema CREATE.
- The suite includes ten recent regression tests for Vercel logging, production queue enforcement, secure Vercel production defaults and planner date handling.
- No migrations were added by the latest deployment/security/planner fixes.

Earlier run #55 passed 117 tests before these ten regression tests were added. Run #94 is the current source of truth.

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

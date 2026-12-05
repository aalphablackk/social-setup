# Workbeam — Project Handover

**Last reviewed:** 5 December 2026  
**Repository:** aalphablackk/social-setup  
**Active branch:** feature/research-engine-phase-2  
**Pull request:** [#3 — Complete the Research Engine](https://github.com/aalphablackk/social-setup/pull/3)  
**PR state:** Open, draft, unmerged. Do not merge without explicit approval.

## Current state

Phase 2 Research Engine implementation is present on the feature branch. The latest code changes add two deployment safeguards:

1. Vercel Functions use console-only logging instead of attempting to create/write a project-local log directory.
2. Production (DEBUG=False) rejects non-PostgreSQL queue configuration rather than falling back to local SQLite.

Regression tests were added for Vercel/local logging behavior and production/local queue selection. The latest code head must be checked and its CI run inspected before marking those changes verified.

## Latest known verification

- Previous validated code commit: 7104880d9158ea6fdc9ad2af914665a4d2034e10.
- GitHub Actions run #55: MySQL 8.4 system check, migration consistency/application and 117 tests passed; PostgreSQL 16 Huey queue/schedule/result/counter CRUD passed using a runtime role without schema CREATE.
- Run #63 passed on documentation-only commit 1a5e9ed; it does not validate the subsequent deployment safeguards.
- Five new deployment configuration tests are pending CI on the latest code head.
- No production Vercel/Prisma worker smoke test has been completed.

## Remaining Phase 2 acceptance gates

1. Confirm the latest feature-branch commit and CI results.
2. Review representative Quick, Standard and Deep outputs against the research-quality rubric.
3. Confirm current provider model IDs, account billing tier and standard/cached token pricing before enabling deployment cost estimates.
4. Configure and deploy the Vercel Daemon against the real Prisma Postgres database.
5. Provision Huey tables with the direct/admin URL, verify pooled runtime permissions and start the daemon.
6. Submit a real production research run and verify task consumption, persistence, retry and stale recovery.
7. Complete production security configuration and final PR review.

## Important operational commands

Local Windows development:

~~~cmd
.venv\Scripts\activate
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py run_local
~~~

Production queue setup (run only with the intended deployment environment):
- Set direct/admin database URL and WORKBEAM_USE_DIRECT_DATABASE_URL=True.
- Run python manage.py initialize_research_queue once.
- Switch to pooled runtime URL and WORKBEAM_USE_DIRECT_DATABASE_URL=False.
- Run python manage.py check_research_queue.
- Start the Vercel Daemon and verify a real run.

Never put secrets into shell transcripts, commits, docs or support messages.

## Continuation rules

Read docs/phase-2-status.md, docs/phase-2-research-engine-plan.md, docs/TECHNICAL_ARCHITECTURE.md, docs/TESTING_AND_QA.md and docs/SECURITY_AUDIT.md before the next implementation session. Inspect Git status and branch head first. Continue with the highest-priority open acceptance gate; do not reimplement completed work or mark external verification complete without evidence.

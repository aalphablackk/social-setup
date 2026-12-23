# Workbeam — Project Handover

**Last reviewed:** 5 December 2026  
**Repository:** aalphablackk/social-setup  
**Active branch:** feature/research-engine-phase-2  
**Latest CI-validated code commit:** c86a74ad93b1618d4eaa922eb150ce59bd082669  
**Pull request:** [#3 — Complete the Research Engine](https://github.com/aalphablackk/social-setup/pull/3)  
**PR state:** Open, draft, unmerged. Do not merge without explicit approval.

## Current state

Phase 2 Research Engine implementation is present on the feature branch. The latest code changes add two deployment safeguards:

1. Vercel Functions use console-only logging instead of attempting to create/write a project-local log directory.
2. Production (DEBUG=False) rejects non-PostgreSQL queue configuration rather than falling back to local SQLite.

Regression tests now cover Vercel/local logging, production/local queue selection, Vercel HTTPS/security defaults and planner date preservation. The latest code head passed CI run #94 with 127 tests and a successful PostgreSQL queue smoke test.

## Latest known verification

- Latest CI-validated code commit: c86a74ad93b1618d4eaa922eb150ce59bd082669.
- GitHub Actions [run #94](https://github.com/aalphablackk/social-setup/actions/runs/47486421503): 127 tests passed on MySQL 8.4; PostgreSQL 16 queue/schedule/result/counter CRUD passed using a runtime role without schema CREATE.
- Latest ten regression tests cover Vercel logging, production queue enforcement, secure Vercel production defaults and planner date handling.
- No production Vercel/Prisma worker smoke test or manual research-quality review has been completed.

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

Read docs/phase-2-status.md, docs/phase-2-research-engine-plan.md, docs/TECHNICAL_ARCHITECTURE.md, docs/TESTING_AND_QA.md, docs/SECURITY_AUDIT.md and docs/RESEARCH_QUALITY_REVIEW_TEMPLATE.md before the next implementation session. Inspect Git status and branch head first. Continue with the highest-priority open acceptance gate; do not reimplement completed work or mark external verification complete without evidence.

## Continuation update — 5 December 2026

- Latest verified branch before this update: `d5bca84e661ed994e13fc262698c5bac22c6aa65`; PR #3 remains open/draft and targets `main`.
- Latest branch workflow run #119 passed on that head: MySQL test job and PostgreSQL queue smoke job both succeeded.
- Continued the research pipeline audit and found an avoidable repeated set reconstruction in `WebResearchService.collect_for_session`.
- Optimized collected-item membership tracking using a maintained set and added a regression test for linking a pre-existing shared source item without duplicating it.
- This new code change is pending its own CI run. Do not use the previous 127-test result as evidence for this new commit.
- Manual Quick/Standard/Deep output review and real Vercel/Prisma Daemon smoke test remain blocked on access to actual run outputs and deployment configuration.

## 20 December 2026 — Workbeam integrated release follow-up

Active branch: fix/workbeam-brand-to-images. Baseline fdc804bf passed 291 tests. Word export and provider/UI hardening committed after baseline; verify latest CI before quoting test totals. See [RELEASE_READINESS.md](RELEASE_READINESS.md) for six-stage gates, blockers and acceptance procedure. Previous Phase 2 notes above are historical. No paid requests, merge or deployment authorized.

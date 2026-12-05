# Workbeam — Security Audit

**Review date:** 5 December 2026  
**Scope:** Repository configuration and Phase 2 Research Engine paths  
**Status:** Code-level controls reviewed; production deployment verification remains open.

## Findings register

| ID | Severity | Finding | Status | Verification / next action |
|---|---|---|---|---|
| WB-SEC-001 | High | Vercel Functions have a read-only application filesystem, while the previous settings created logs/ under the project and configured a rotating file handler there. | Fix committed; CI pending | Vercel now uses console-only logging; local development retains the rotating file handler. Five regression tests cover both modes. Verify the latest CI run and a real Vercel cold start. |
| WB-SEC-002 | High | Production HTTPS redirect, secure session/CSRF cookies and HSTS settings remain commented in setup/settings.py. | Open | Configure only after confirming Vercel proxy/HTTPS behavior and the production domain. Verify redirects, cookies and security headers on the deployed site. |
| WB-SEC-003 | High | Production queue durability depends on PostgreSQL being configured correctly. A non-PostgreSQL production backend could otherwise select a local SQLite queue on an ephemeral/read-only function filesystem. | Guard committed; CI pending | Production defaults WORKBEAM_ALLOW_SQLITE_QUEUE to false (derived from DEBUG at settings import); local DEBUG=True defaults it to true. An explicit setting avoids Django's test runner changing DEBUG during system checks. Verify the corrected tests and production environment. |
| WB-SEC-004 | Medium | Actual production database grants and queue schema have not been inspected. | Open | Provision with a direct/admin role; grant runtime schema USAGE and only the required Huey table/sequence DML permissions. Confirm runtime has no schema CREATE privilege. |
| WB-SEC-005 | Medium | Production worker secrets/configuration parity has not been verified. | Open | Confirm the web and Daemon share the same secret, provider keys, Tavily key and pooled/direct database configuration. Never paste secret values into tickets or logs. |
| WB-SEC-006 | Medium | Production pricing values and account billing tier have not been verified in deployment. | Open | Keep estimates blank until exact model IDs, standard/cached rates and billing tier are confirmed. |
| WB-SEC-007 | Medium | External research quality and evidence reliability have not received manual acceptance review. | Open | Review representative findings for relevance, independent support, freshness, contradiction handling and duplication before relying on generated intelligence. |

## Controls observed in the repository

- Django authentication, session and CSRF middleware are enabled.
- Research session detail and mutations use owner-scoped querysets; connected research validates that the selected brand belongs to the signed-in user.
- Research run and source-removal actions are POST-only.
- Research task payloads carry a run identifier; the worker reloads trusted records and checks run state.
- Research findings must reference evidence item IDs collected for the current run.
- Collected web content is explicitly treated as untrusted data rather than instructions to the analyzer.
- API keys and database URLs are environment-configured; .env.example contains placeholders, not live credentials.
- The production queue schema is provisioned separately; runtime queue startup does not request DDL privileges.

## Production hardening checklist

- [ ] Set DEBUG=False, exact ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS.
- [ ] Confirm proxy HTTPS detection before enabling SECURE_SSL_REDIRECT; configure secure session and CSRF cookies and HSTS.
- [ ] Confirm database TLS is required in production.
- [ ] Confirm direct/admin schema provisioning and least-privilege runtime grants.
- [ ] Confirm the Vercel Daemon has the required environment variables without exposing them in logs.
- [ ] Confirm real Vercel runtime logs show startup and task execution.
- [ ] Confirm production email, error monitoring, backup and recovery settings.
- [ ] Review account registration and research-run abuse/rate-control requirements before public launch.

## Audit limitations

This is a repository-level review, not a penetration test or a live infrastructure audit. It does not prove that production secrets, Vercel settings, database roles, DNS, TLS, provider quotas or deployed headers are correct. No production credentials were accessed or changed.

# Workbeam — Security Audit

**Review date:** 5 December 2026  
**Scope:** Repository configuration and Phase 2 Research Engine paths  
**Status:** Code-level controls reviewed; production deployment verification remains open.

## Findings register

| ID | Severity | Finding | Status | Verification / next action |
|---|---|---|---|---|
| WB-SEC-001 | High | Vercel Functions have a read-only application filesystem, while the previous settings created logs/ under the project and configured a rotating file handler there. | Code fix and CI verified | Vercel now uses console-only logging; local development retains the rotating file handler. Regression tests pass in run #94. Verify a real Vercel cold start and runtime log output. |
| WB-SEC-002 | High | Production HTTPS redirect and secure session/CSRF cookies were not enabled by default. | Code fix and CI verified; live headers pending | Production defaults now enable secure cookies; Vercel production trusts its documented x-forwarded-proto header and enables HTTPS redirect. Vercel documents a default HSTS response header; verify the actual production response and custom-domain behavior. |
| WB-SEC-003 | High | Production queue durability depends on PostgreSQL being configured correctly. A non-PostgreSQL production backend could otherwise select a local SQLite queue on an ephemeral/read-only function filesystem. | Guard and CI verified; live database pending | Production defaults WORKBEAM_ALLOW_SQLITE_QUEUE to false (derived from DEBUG at settings import); local DEBUG=True defaults it to true. An explicit setting avoids Django's test runner changing DEBUG during system checks. The MySQL suite and PostgreSQL queue smoke pass in run #94; verify the real deployment database. |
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
- [ ] Verify Vercel x-forwarded-proto behavior, HTTPS redirects and secure session/CSRF cookies on the deployed domain; confirm the platform HSTS response header is present.
- [ ] Confirm database TLS is required in production.
- [ ] Confirm direct/admin schema provisioning and least-privilege runtime grants.
- [ ] Confirm the Vercel Daemon has the required environment variables without exposing them in logs.
- [ ] Confirm real Vercel runtime logs show startup and task execution.
- [ ] Confirm production email, error monitoring, backup and recovery settings.
- [ ] Review account registration and research-run abuse/rate-control requirements before public launch.

Vercel documents x-forwarded-proto as the forwarded protocol header, typically https in production. The Django Vercel production defaults now trust this header for request security checks and redirect to HTTPS. Vercel also documents its default Strict-Transport-Security response header. See https://vercel.com/docs/headers/request-headers and https://vercel.com/docs/headers/response-headers. The production domain still requires a live response-header check.

## Audit limitations

This is a repository-level review, not a penetration test or a live infrastructure audit. It does not prove that production secrets, Vercel settings, database roles, DNS, TLS, provider quotas or deployed headers are correct. No production credentials were accessed or changed.

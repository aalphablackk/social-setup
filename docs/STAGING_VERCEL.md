# Workbeam isolated Vercel preview

Branch: staging/workbeam. Source revision: 95cbe7994105100c08e072a77571ceb09b89d832 (push and PR CI successful). PR #7 remains draft. Production branch main must not be changed.

## Before connecting the preview
A Git push can trigger Vercel automatically if the repository is already connected. Confirm the preview uses only isolated resources. Do not attach production secrets, database, queue or assets. No paid plan upgrades, daemon activation or provider requests without explicit approval.

1. In Vercel choose the existing project only if its Preview environment can be isolated; otherwise use a separate staging project. Keep production branch main unchanged. Restrict deployment access and use a stable staging hostname.
2. Provision a separate PostgreSQL database with separate credentials. Do not run migrations until the database identity has been verified. Use direct admin credentials only for migrations and queue initialization. Runtime web and worker use the isolated pooled connection.
3. Set branch-specific Preview environment variables (or staging project settings). See .env.example for exact provider variables. Never paste secret values into GitHub or chat.
4. Confirm Vercel plan and preview support for the configured daemon in vercel.toml; if unavailable, use an authorized separate worker host with the same staging database and code revision. Do not enable paid resources automatically.
5. Use an isolated Cloudinary account/product environment for fictional test assets. Storage privacy remains a release gate.

## Required environment settings
| Variable | Staging value or instruction |
| --- | --- |
| SECRET_KEY | New random staging secret |
| DEBUG | False |
| ALLOWED_HOSTS | Exact preview hostname(s), no wildcard |
| CSRF_TRUSTED_ORIGINS | Exact HTTPS preview origin(s) |
| DATABASE_URL | Isolated direct PostgreSQL URL for admin setup only |
| DATABASE_URL_POOLED | Isolated runtime PostgreSQL URL |
| DATABASE_SSL_REQUIRE | True |
| WORKBEAM_USE_DIRECT_DATABASE_URL | False at runtime |
| WORKBEAM_ALLOW_SQLITE_QUEUE | False |
| SESSION_COOKIE_SECURE / CSRF_COOKIE_SECURE | True |
| SECURE_SSL_REDIRECT | True with trusted Vercel HTTPS proxy |
| CLOUDINARY_CLOUD_NAME / CLOUDINARY_API_KEY / CLOUDINARY_API_SECRET | Isolated staging storage |
| RESEARCH_WORKER_COUNT | Start with 1, subject to authorized hosting |
| FREE_AI_CROSS_PROVIDER_FALLBACK_ENABLED | False initially |
| EMAIL_BACKEND | django.core.mail.backends.locmem.EmailBackend for non-delivery tests |

Initially leave live provider credentials unset and do not enable providers in Django Admin. Configure only explicitly authorized models and credentials before live acceptance. A preview may run with no AI configured but cannot complete live generation. Vercel normally supplies its own VERCEL environment flag; verify worker environment separately.

## Provisioning (authorized isolated staging only)
Run from an environment with the staging settings and database, not production. Use direct admin settings temporarily:
```sh
python manage.py migrate --noinput
python manage.py initialize_research_queue
```
Switch to runtime pooled settings after granting required privileges, then:
```sh
python manage.py check --deploy
python manage.py check_research_queue
python manage.py run_research_worker
```
Create a staging-only test user/admin through an authorized management environment. Never expose test credentials in source. Worker process must be persistent; do not start it inside a web request.

## Acceptance
First verify deployed revision, login, brand creation, responsive layouts and navigation without paid requests. Then, only after provider/budget approval, follow BRAND_TO_IMAGES.md and test Word, PNG and ZIP exports, worker restart, usage accounting and Cloudinary privacy. Record screenshots, job IDs and results in RELEASE_READINESS.md. Do not use real customer information. No production merge/deploy until approval.

## Status
Branch created and CI trigger configured. Vercel account configuration, isolated resources, staging URL, actual browser testing and live calls are not verified. Existing Vercel daemon declaration retained without activating it manually.

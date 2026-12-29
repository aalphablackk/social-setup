# Workbeam

Workbeam is a Django application for brand setup, AI-assisted content workflows, and research.

## Development requirements

- Python 3.12
- MySQL 8.4 or later
- Git
- For live use, configure the text, research and image services in the [brand-to-images walkthrough](docs/BRAND_TO_IMAGES.md). The automated walkthrough uses simulated provider responses.

The project is pinned to Django 6.1.1. Install the exact dependencies from `requirements.txt`.

## Windows setup (Command Prompt)

Run these commands from the repository root (the directory containing `manage.py`):

```cmd
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

After switching branches or pulling updates, re-run `python -m pip install -r requirements.txt` in the active virtual environment before starting Workbeam. This installs new dependencies such as `python-docx` (imported as `docx`). If Word export reports `content.W001`, refresh the dependencies and restart both local processes. The rest of the application remains available, but Word downloads require the package.

Create a MySQL database using utf8mb4. For example, in the MySQL client:

```sql
CREATE DATABASE workbeam CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Copy `.env.example` to `.env` in the repository root and replace the example values with your local database credentials and API keys. Do not commit `.env` or share its contents.

Then initialize the database and run all local processes from one terminal:

```cmd
python manage.py migrate
python manage.py check
python manage.py run_local
```

Open http://127.0.0.1:8000/. The `run_local` command starts both Django and the Huey research worker, displays both processes' logs in the same terminal, and stops both when you press Ctrl+C. It uses `runserver --noreload`; restart the command after Python or template changes.

If you prefer separate terminals, use `python manage.py runserver` in one and `python manage.py run_research_worker` in the other. On local MySQL development, Huey stores queued work in the ignored file `logs/research-queue.db`. Set `RESEARCH_WORKER_COUNT` to change the number of worker threads; the default is 2.

### Production: Vercel + Prisma Postgres

Workbeam uses Django's ORM; Prisma ORM is not required. Configure these Vercel environment variables from the Prisma Postgres integration:

- `DATABASE_URL`: Prisma Postgres direct connection string. Use it for migrations and database administration.
- `DATABASE_URL_POOLED`: Prisma Postgres pooled connection string. Use it for Django application traffic and the Huey queue.
- `WORKBEAM_USE_DIRECT_DATABASE_URL`: leave unset/false for normal web and worker runtime. Set to `true` only for a one-off migration command that must use the direct URL.

The application selects `DATABASE_URL_POOLED` first and falls back to `DATABASE_URL`. It keeps local MySQL settings when neither PostgreSQL URL is present. Huey uses PostgreSQL for production queue storage and polling mode because transaction poolers do not support its `LISTEN`/`NOTIFY` mode. The worker and web application must use the same PostgreSQL database and queue configuration.

The research worker is packaged separately for Vercel Daemons. Enable Daemons for the Vercel project and configure the daemon region close to the Prisma Postgres database. Set `DATABASE_SSL_REQUIRE=True` and the same Django secret, AI provider keys, Tavily key, database URLs, and worker count for the daemon as for the web application. Deploy the daemon only to production. Provision the Huey schema once with `python manage.py initialize_research_queue` while `WORKBEAM_USE_DIRECT_DATABASE_URL=true`; web and worker runtime roles must not need schema CREATE privileges. Run `python manage.py check_research_queue` with the pooled runtime URL to verify queue, schedule, result and counter permissions.

## Environment variables

See [`.env.example`](.env.example) for the supported variable names and safe development defaults.

- `SECRET_KEY`: required Django secret. Use a unique, private value.
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`: local MySQL connection settings.
- `DATABASE_URL`: direct Prisma Postgres connection string for migrations/admin tasks.
- `DATABASE_URL_POOLED`: pooled Prisma Postgres connection string for runtime traffic.
- `WORKBEAM_USE_DIRECT_DATABASE_URL`: temporary switch for one-off direct-URL migration and Huey schema provisioning commands.
- `WORKBEAM_ALLOW_SQLITE_QUEUE`: optional queue-backend override; defaults to the original `DEBUG` value at settings load (SQLite allowed locally, PostgreSQL required by default in production). Do not enable SQLite queue storage for Vercel production.
- `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`: optional security overrides. Production defaults enable secure cookies; Vercel production also trusts `X-Forwarded-Proto` and redirects to HTTPS.
- `DATABASE_SSL_REQUIRE`: optional database TLS requirement; defaults to enabled when `DEBUG=False`.
- `TAVILY_API_KEY`: required for web research.
- `GEMINI_API_KEY`: required only when Gemini is enabled/selected.
- `OPENAI_API_KEY`: required only when OpenAI is enabled/selected.
- `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`, `OPENAI_MODEL`: optional model selection.
- `GEMINI_INPUT_COST_PER_MILLION`, `GEMINI_CACHED_INPUT_COST_PER_MILLION`, `GEMINI_OUTPUT_COST_PER_MILLION`, `OPENAI_INPUT_COST_PER_MILLION`, `OPENAI_CACHED_INPUT_COST_PER_MILLION`, `OPENAI_OUTPUT_COST_PER_MILLION`: optional verified USD pricing rates. Cached input tokens are tracked separately; estimated costs remain blank if cached-token metadata or the matching cached rate is unavailable. Configure rates for the primary model currently selected; fallback-model token usage is recorded without applying the primary model's price.

- `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`: Django environment configuration.
- `EMAIL_BACKEND`: environment variable consumed by the Django 6.1 `MAILERS["default"]["BACKEND"]` configuration. Defaults to the console backend for local development.
- `DEFAULT_FROM_EMAIL`: default sender address.
- `RESEARCH_WORKER_COUNT`: number of background worker threads; defaults to 2.

Successful AI requests record provider, model, task, token counts and an estimated cost when verified pricing rates are configured. Review these records in Django Admin under AI usage records. Groq can retry once without the JSON constraint after `json_validate_failed`. Background jobs separately apply bounded retries to transient failures. Research plans and completed search angles are saved and reused after transient failures to avoid repeating paid work. Each research run also records the actual number of Tavily search requests attempted, separately from its planned query count.

## Useful commands

```cmd
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
python manage.py test accounts
python manage.py test
python manage.py findstatic css/app.css js/app.js --verbosity 2
python manage.py collectstatic
```

The full test suite may take a few minutes. Some tests intentionally simulate provider/network failures and log those exceptions while asserting the expected error handling.

## Engineering documentation

- [Integrated journey review (29 December)](docs/WORKFLOW_REVIEW_2026-12-29.md) — brand-specific dashboard, generation continuation, visuals and export review.

- [Brand creation through carousel export](docs/BRAND_TO_IMAGES.md) — provider setup, walkthrough, automated coverage and troubleshooting.

- [Phase 2 implementation plan](docs/phase-2-research-engine-plan.md) — product decisions, architecture, workflow and acceptance criteria.
- [Phase 2 status tracker](docs/phase-2-status.md) — workstream status, verification evidence and open gates.
- [Technical architecture](docs/TECHNICAL_ARCHITECTURE.md) — application modules, research data flow, queue and deployment topology.
- [Testing and QA](docs/TESTING_AND_QA.md) — test strategy, reproducible commands and verified results.
- [Security audit](docs/SECURITY_AUDIT.md) — findings, remediation status and production hardening checklist.
- [Project handover](docs/PROJECT_HANDOVER.md) — current branch state and exact next actions.
- [Research quality review template](docs/RESEARCH_QUALITY_REVIEW_TEMPLATE.md) — structured manual acceptance for Quick, Standard and Deep outputs.
- [Engineering worklog](docs/WORKLOG.md) — chronological changes and validation notes.

The Phase 2 plan and status tracker are the canonical project plan and phase tracker for this delivery; the supporting documents above provide architecture, QA, security and handover detail.

## Project layout

- `accounts/`: registration and authentication views/forms.
- `brands/`: brand profiles and brand knowledge.
- `ai_providers/`: AI provider integration.
- `dashboard/`: authenticated application dashboard.
- `research/`: research workflow and supporting services.
- `setup/`: Django project settings and URL configuration.
- `static/`: source CSS and JavaScript.
- `templates/`: shared and app-facing templates.
- `docs/`: engineering change log and implementation notes.

## Security notes

- Keep secrets in the ignored `.env` file or a secure deployment secret manager.
- Never commit API keys, database passwords, local media, logs, or collected static output.
- Development defaults are not production settings. With DEBUG=False, Workbeam enables secure session and CSRF cookies. On Vercel, it also trusts the platform's X-Forwarded-Proto header and redirects requests to HTTPS by default. Verify those behaviors and the HSTS response header on the real production domain. Configure exact production hosts, database credentials, email delivery and media storage before launch.

# Workbeam

Workbeam is a Django application for brand setup, AI-assisted content workflows, and research.

## Development requirements

- Python 3.12
- MySQL 8 or a compatible MySQL server
- Git
- API credentials for the providers you intend to use (Tavily and OpenAI are currently required by settings; Gemini is optional)

The project is pinned to Django 6.1.1. Install the exact dependencies from `requirements.txt`.

## Windows setup (Command Prompt)

Run these commands from the repository root (the directory containing `manage.py`):

```cmd
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create a MySQL database using utf8mb4. For example, in the MySQL client:

```sql
CREATE DATABASE workbeam CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Copy `.env.example` to `.env` in the repository root and replace the example values with your local database credentials and API keys. Do not commit `.env` or share its contents.

Then initialize and run the application:

```cmd
python manage.py migrate
python manage.py check
python manage.py runserver
```

Open http://127.0.0.1:8000/.

### Research background worker

Research runs outside the web request, so start the worker in a second terminal:

```cmd
python manage.py run_research_worker
```

Keep this worker running while using Research. On local MySQL development, Huey stores queued work in the ignored file `logs/research-queue.db`. When the application is configured to use PostgreSQL, the queue uses the same PostgreSQL service. Set `RESEARCH_WORKER_COUNT` to change the number of worker threads; the default is 2.

For deployment, run the web application and `python manage.py run_research_worker` as separate processes against the same database. The PostgreSQL database role must be able to create Huey queue tables when the application or worker starts for the first time.

## Environment variables

See [`.env.example`](.env.example) for the supported variable names and safe development defaults.

- `SECRET_KEY`: required Django secret. Use a unique, private value.
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`: MySQL connection settings.
- `TAVILY_API_KEY`, `OPENAI_API_KEY`: required by the current settings module.
- `GEMINI_API_KEY`: optional; needed when using the Gemini provider.
- `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`, `OPENAI_MODEL`: optional model selection.
- `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`: Django environment configuration.
- `EMAIL_BACKEND`: environment variable consumed by the Django 6.1 `MAILERS["default"]["BACKEND"]` configuration. Defaults to the console backend for local development.
- `DEFAULT_FROM_EMAIL`: default sender address.
- `RESEARCH_WORKER_COUNT`: number of background worker threads; defaults to 2.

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
- The development defaults are not production settings. Configure HTTPS, secure cookies, production hosts, database credentials, email delivery, and media storage before deployment.

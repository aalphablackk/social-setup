# Feature branch change log

## Authentication foundation and account registration — 2026-12-04

Branch: `feature/social-setup-foundation`

### Changes
- Added an installable `accounts` Django app and namespaced routes for registration, login, and logout.
- Added a registration form based on Django's built-in `UserCreationForm`, collecting username, email, optional first name, password, and password confirmation.
- Required an email address and added case-insensitive duplicate-email validation before account creation.
- New users are authenticated immediately after successful registration and redirected to the existing dashboard route.
- Added a responsive account-creation page and a link from the sign-in page.
- Kept authentication on Django's built-in user model and authentication framework; no third-party accounts package is required.
- Added registration tests for page rendering, successful account creation and sign-in, duplicate email rejection, mismatched passwords, and redirecting already-authenticated users.
- Retained login/logout tests, including the requirement that logout uses POST.

### Previous foundation changes
- Corrected `ASGI_APPLICATION` to use the existing `setup.asgi.application` module.
- The initial email configuration used Django's `EMAIL_BACKEND`; Phase 0 later migrated it to Django 6.1's supported `MAILERS["default"]["BACKEND"]` configuration while retaining `EMAIL_BACKEND` as the environment-variable input. The console backend remains the safe local-development default.
- Made allowed hosts and CSRF trusted origins environment-configurable instead of allowing every host by default.
- Protected the dashboard with `login_required` and replaced the hardcoded personal greeting with the authenticated user's first name or username.
- Changed the navbar sign-out action to a CSRF-protected POST form, as required by Django's logout view.

### Validation status
- The earlier authentication foundation was locally validated with `python manage.py check` and `python manage.py test`: 38 tests passed in 74.390 seconds.
- The account-registration changes in this update have **not yet been run locally**. Do not treat registration as verified until the updated branch is pulled and the commands below pass.
- No merge to `main` has been performed.

### Remaining authentication follow-ups
- Password-reset and password-change flows with usable email delivery.
- Email verification before enabling new accounts, if required by the product's onboarding policy.
- Profile management and account-security settings.
- Production email provider configuration and abuse controls (for example, registration throttling).

### Validation commands
```powershell
python manage.py check
python manage.py test accounts
python manage.py test
```

## Registration test-fixture correction — 2026-12-04

### Changes
- Added a per-test existing user fixture to `RegistrationViewTests`.
- The fixture supplies the account needed by the case-insensitive duplicate-email test and the authenticated-user redirect test.
- Kept the registration view and duplicate-email validation behavior unchanged; the failures were caused by incomplete test setup.

### Validation status
- The correction has been committed to `feature/social-setup-foundation`.
- Local execution of `python manage.py test accounts` and the full suite is pending after the developer pulls this commit.
- Do not mark the test suite as passing until those local commands complete successfully.

## Phase 0 engineering foundation verification — 2026-12-04

### Configuration and repository hygiene
- Migrated email configuration to Django 6.1's supported `MAILERS["default"]["BACKEND"]` setting.
- Kept the existing `EMAIL_BACKEND` environment variable as the input name for backward-compatible local configuration; the default remains Django's console email backend.
- Removed nine tracked Python bytecode cache files from `brands` and `dashboard`. The repository already ignores `__pycache__/` and `*.pyc`.
- Confirmed the tracked branch tree contains no `.env` files, SQLite database files, or log files.
- Confirmed the local working tree was clean and synchronized after pulling the cache-file cleanup.

### Static files and database
- Confirmed `python manage.py findstatic css/app.css js/app.js --verbosity 2` resolves both project assets from the repository's `static/` directory.
- Confirmed `python manage.py makemigrations --check --dry-run` reports no model changes.
- Confirmed all listed migrations are applied and `python manage.py migrate --plan` reports no planned operations.

### Developer documentation
- Added a root README with Windows development setup, MySQL initialization, environment configuration, common management commands, project layout, and security notes.
- Added `.env.example` with variable names and placeholder values only. It contains no real credentials.

### Local validation evidence
- `python manage.py test accounts`: 9 tests passed.
- `python manage.py test`: 43 tests passed in 157.377 seconds.
- `python -m pip check`: no broken requirements found.
- Python 3.12.10 and Django 6.1.1 were confirmed locally.
- The earlier pending registration-test note above is superseded by this later successful local test run.

### Acceptance
- Local validation of the Phase 0 configuration and documentation updates: `python manage.py check` reported no issues; `python manage.py makemigrations --check --dry-run` reported no changes; `python manage.py test` passed all 43 tests in 101.018 seconds, and the working tree was clean and synchronized at that point.
- A final follow-up added the documented `OPENAI_MODEL` environment setting so the optional model value in `.env.example` is actually consumed by the OpenAI provider. Re-run the system check and full test suite after pulling this last commit before Phase 0 acceptance.
- No merge to `main` has been performed.

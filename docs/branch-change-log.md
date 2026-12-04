# Feature branch change log

## Authentication foundation — 2026-12-04

Branch: `feature/social-setup-foundation`

### Changes
- Added an installable `accounts` Django app and namespaced routes for Django's built-in login and logout views. Login redirects to the existing named dashboard route.
- Added a responsive standalone sign-in page with CSRF protection and form-error feedback.
- Corrected `ASGI_APPLICATION` to use the existing `setup.asgi.application` module.
- Replaced the non-standard `MAILERS` setting with Django's `EMAIL_BACKEND` and configurable sender address. The console backend remains the safe local-development default.
- Made allowed hosts and CSRF trusted origins environment-configurable instead of allowing every host by default.
- Protected the dashboard with `login_required` and replaced the hardcoded personal greeting with the authenticated user's first name or username.
- Changed the navbar sign-out action to a CSRF-protected POST form, as required by Django's logout view.
- Added focused authentication login/logout tests and dashboard access/personalized-greeting tests.


### Validation result — 2026-12-04

Validated locally after pulling the feature branch:
- `python manage.py check`: passed with no issues.
- `python manage.py test`: 38 tests passed in 74.390 seconds.
- The simulated analyzer, collection, and Gemini 503 exceptions in the test output are expected failure-path tests; the full suite completed successfully.
- No merge to `main` has been performed.

### Known follow-ups
- Dashboard opportunity and content-status figures are still demonstration data; they must be connected to real content models before being treated as operational metrics.
- User registration, password-reset templates, profile management, and email delivery through a production SMTP/API provider are not included in this foundation change.
- Run the full test suite and `python manage.py check` locally before merging. This change log does not claim those checks have been run against this GitHub-only edit.

### Validation commands
```powershell
python manage.py check
python manage.py test
```

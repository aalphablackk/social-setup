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
- Replaced the non-standard `MAILERS` setting with Django's `EMAIL_BACKEND` and configurable sender address. The console backend remains the safe local-development default.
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

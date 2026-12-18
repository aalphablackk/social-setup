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


## Phase 1 — Brand Brain implementation — 2026-12-04

Branch: `feature/phase-1-brand-brain`

### Scope and implementation
- Reused the existing `brands` and `BrandKnowledge` models; no duplicate app or unnecessary schema migration was introduced.
- Refactored `BrandForm` to use one initialization method, preserve stored audience/platform selections when editing, and provide clearer labels and field guidance.
- Kept optional profile details optional so brand setup does not become a long mandatory questionnaire.
- Refactored `BrandKnowledgeForm` so users can choose a knowledge category and edit content, while the server controls the source/provenance field.
- Rebuilt the Brand Brain page around the existing profile and a grouped knowledge library, with a single consistent add form and clearer empty states.
- Added a dedicated edit page for knowledge entries.
- Added knowledge update and remove endpoints. Removal is a soft delete (`is_active=False`) so historical records and provenance remain available in the database.
- Restricted knowledge mutations to POST requests and scoped every knowledge lookup through the authenticated user's brand.
- Added user-facing edit/remove actions and a confirmation prompt before removing an item.
- Fixed the brand form's create/edit state detection so an existing brand is correctly presented as an edit.
- Added tests for brand creation, profile editing, restoring multi-select values, knowledge creation/edit/removal, invalid submissions, POST-only behavior, and cross-user access denial.

### Routes added
- `<brand_id>/knowledge/<knowledge_id>/edit/` — edit an active knowledge entry.
- `<brand_id>/knowledge/<knowledge_id>/delete/` — soft-remove an active knowledge entry (POST only).

### Security and data handling
- User ownership is checked before displaying or mutating a brand.
- Knowledge entries must belong to the brand in the URL and must be active for editing/removal.
- The client cannot set `BrandKnowledge.source`; user-created entries are assigned `Source.USER` server-side.
- Knowledge removal is reversible at the database level because the record is retained, but no restore UI is included in this phase.

### Validation status
- Implementation has been committed to this feature branch.
- Local verification by the project owner is pending. After pulling, run:
  ```cmd
  python manage.py check
  python manage.py makemigrations --check --dry-run
  python manage.py test brands
  python manage.py test
  ```
- Do not treat Phase 1 as accepted or merge-ready until the local checks and full test suite pass and the owner reviews the UI.
- No merge to `main` has been performed.


### Brand Brain UX and test follow-up
- Successful brand creation/profile updates and knowledge add/edit/remove actions now display confirmation alerts using the project's existing Django messages/alerts component.
- Added explicit tests for POST-only knowledge removal and preservation of the original source when editing imported/website-derived knowledge.

## Test-suite performance optimization — 2026-12-04

### Problem observed
- Local verification reported 21 Brand Brain tests taking 191.225 seconds and the full 57-test suite taking 466.275 seconds.
- The test classes were creating users with Django's configured production-strength password hasher. Password hashing is deliberately expensive for real account security, but repeatedly using it in isolated automated tests creates avoidable runtime.

### Changes
- Scoped Django's fast `MD5PasswordHasher` to the test classes in `brands/tests.py`, `accounts/tests.py`, and the user-creating research test classes in `research/tests.py`.
- Kept this override inside test classes only. No production password-hashing configuration, authentication behavior, database model, or user-facing application code was changed.
- Kept the existing test cases and assertions intact.

### Validation
- The optimization is committed to `feature/phase-1-brand-brain`.
- Local execution after pulling is pending. Re-run `python manage.py test brands` and `python manage.py test`, record the runtimes, and verify that all tests pass.
- Do not merge until the optimized suite and manual Brand Brain review are confirmed.


## Dashboard getting-started stepper — 2026-12-04

### Changes
- Added a dashboard journey guide covering brand profile setup, Brand Brain context, audience/niche research, and the upcoming Content Engine destination.
- Derived completion from persisted records: active brand, at least one active knowledge entry, and a completed research session connected to that brand and owned by the signed-in user.
- Added CTAs to the existing brand create/edit, Brand Brain, and research workspace routes.
- Marked content creation as upcoming until a real Content Engine route exists; no dead `#` destination was introduced in the stepper.
- Added responsive styling using existing Workbeam design tokens and dark-mode-compatible surfaces.
- Added dashboard tests for progress, completion rules, inactive knowledge, user-scoped research, and the upcoming content destination.
- No model changes or migrations are required.

### Validation
- Automated tests are added but have not been run in the project owner's local environment. Pull this branch and run `python manage.py test dashboard` followed by `python manage.py test`.
- No merge to `main` has been performed.


## Public landing page and product tour — 2026-12-04

Branch: `feature/public-landing-page-tour`

### Changes
- Added a public Workbeam landing page at the root URL with a clear product proposition, responsive layout, illustrative workspace preview and registration/workspace calls to action.
- Added an interactive three-step product tour for Brand Brain, Research and the planned Content Engine.
- Kept product claims aligned with the current implementation: Brand Brain and Research are described as available workflows; Content Engine is explicitly labelled in development.
- Added accessible tab roles, selected-state updates and keyboard navigation for the tour.
- Moved the authenticated dashboard to `/app/` while preserving its `home` URL name, keeping existing login, registration and dashboard reverse lookups compatible.
- Added separate landing-page CSS and JavaScript assets. No database schema or migrations are required.

### Validation
- Local checks and tests must be run after pulling this branch. Do not treat the landing page as verified until the owner confirms system checks, tests and manual desktop/mobile review.
- No merge to `main` has been performed.


## Landing page and dashboard mobile design refinement — 2026-12-04

### Landing page
- Reworked the public page hierarchy and visual presentation with a stronger hero, clearer CTA hierarchy, more polished workspace preview, concise value band, workflow tour, principles grid and closing CTA.
- Removed the separate green palette. Landing-page colors, surfaces, borders, radii, shadows and transitions now use Workbeam root design tokens from `app.css`.
- Improved responsive navigation, hero preview, tour navigation and principle cards.
- Kept Content Engine explicitly marked as in development.

### Dashboard onboarding guide
- Refined the guide's visual hierarchy, progress summary, card surfaces, current/completed/upcoming states and step markers.
- Added a dedicated mobile layout with compact progress summary, structured step cards and full-width touch-friendly CTAs.
- Added a narrow-screen breakpoint for very small devices.

### CSS delivery
- Added version query strings to the shared stylesheet references so browsers fetch the refreshed styles instead of relying on stale cached copies.
- No database schema or migrations were changed.

### Validation
- Landing-page test assertions were updated to match the refreshed copy.
- Local system checks, tests and desktop/mobile visual review are pending the owner's pull and verification.


## Final template, UX and workflow audit — 2026-12-04

### User-facing templates reviewed
- Public landing page and product tour.
- Shared base, navbar, sidebar, footer and alerts.
- Sign-in and registration pages.
- Dashboard and getting-started checklist.
- Brand list, detail, profile form, Brand Brain and knowledge edit page.
- Research home, session creation, session detail, source form and evidence-source partial.

### User experience changes
- Simplified copy across the landing page, dashboard, Brand Brain and Research screens.
- Replaced unclear or overly technical labels with direct descriptions.
- Made Brand and Research tour links open their real workspaces for signed-in users; signed-out visitors go to registration.
- Kept Content Engine marked as in development.
- Removed fake dashboard opportunity ideas, sample counts and actions that pointed to `#`.
- Replaced disabled navigation links with non-clickable disabled labels.
- Fixed desktop/mobile active navigation states.
- Synced the saved theme with the theme toggle icon and accessible label.
- Added a label to the shared alert dismiss control.
- Added readable labels for saved industry codes such as `technology` without changing the database schema.

### Workflow and security changes
- Validated Research mode, title length, required brand selection and brand ownership before creating a session.
- Preserved entered Research form values after validation errors.
- Redirected a newly created Research session to its detail page and displayed a confirmation.
- Limited the source form to Web, the only source type currently supported by the backend.
- Validated source names and HTTP/HTTPS URLs; rejected duplicate active URLs in the same session.
- Enforced POST for starting a research run and removing a source.
- Kept source removal as a soft delete.
- Claimed a Research session inside a database transaction before starting a worker to prevent duplicate requests.
- Corrected progress polling so a rerun does not briefly show the previous run's completed status.
- Saved findings and run/session completion in one transaction to prevent partial findings after a failed save.
- Kept Research session/source/status operations scoped to the signed-in owner.
- Added tests for the above workflows, dashboard placeholder removal and readable industry labels.

### Documentation
- Added `docs/phase-1-final-audit.md` with the full template inventory, findings, test coverage, known limitations and merge checklist.
- Updated `docs/phase-1-brand-brain.md` and `docs/public-landing-page-tour.md` to link to the final audit and describe the current behavior.

### Known limitation
- Research execution still uses a daemon thread started by the web process. It is not durable background processing; a process restart can interrupt a run. Before production use, move it to a durable task queue/worker and add recovery for sessions left running.
- The dashboard checklist uses the most recently updated active brand when a user has multiple brands. A brand selector or explicit active-brand setting remains future work.
- Browser review at desktop, tablet, 375px and 320px is still required after the final pull.

### Validation status
- The project owner previously confirmed 67 tests passing before this final audit.
- The audit adds 24 test methods; the updated suite is expected to contain 91 tests. Confirm the actual result on the updated branch with:
  ```cmd
  python manage.py check
  python manage.py makemigrations --check --dry-run
  python manage.py test brands
  python manage.py test dashboard
  python manage.py test accounts
  python manage.py test research
  python manage.py test
  git diff --check
  ```
- No migration is intended.
- No merge to `main` has been performed.


### Website source behavior follow-up
- Research now uses the website URLs users add. When all active sources have website addresses, Tavily searches are restricted to those domains using its explicit `include_domains_mode="restrict"` setting.
- Results are stored under the matching website source rather than being grouped under the first source in the session.
- A single source without a website address represents a general web search. The UI explains this behavior, and duplicate domains or multiple general sources are rejected.
- Source creation locks the research session while checking duplicates and saving, preventing simultaneous requests from adding the same domain.
- Added tests for strict domain filtering, correct result-to-source mapping, duplicate domains and the single general source rule.


## Shared Workbeam branding and page theme — 2026-12-04

### Branding
- Added `templates/components/brand_mark.html` as the shared logo component, using the same purple Workbeam symbol and wordmark on the landing page, workspace navigation, mobile navigation, sign-in and registration pages.
- Added `static/favicon.svg` and included it on the landing page, account pages and shared application shell so the Workbeam mark appears in the browser tab.
- Added matching theme-color metadata and cache-busting query strings for the favicon and shared stylesheet.

### Visual consistency
- Extended the existing root-token design system to the shared logo, authentication cards, page headings, cards, accordion items, form controls, buttons, alerts, dropdowns, tables and navigation.
- Updated sign-in and registration pages to use the same surfaces, typography, controls and spacing as the rest of Workbeam.
- Applied theme-aware navigation styles for the navbar, dropdowns and mobile offcanvas menu.
- Preserved the Bootstrap grid sizing for the workspace content area while refining page spacing and responsive behavior.

### Tests and verification
- Added template assertions for the shared logo and favicon on the dashboard, landing page and sign-in page.
- Local browser review and the updated full Django test suite are still required after pulling the branch.


## Local test feedback corrections — 2026-12-04

### Findings from the owner's latest run
- The owner pulled the latest public landing and shared-branding changes and ran the full suite. Django discovered 92 tests; the run reported two failures and one error.
- The industry-label test exposed a missing `Brand.industry_display` property. Added a read-only property that maps known industry codes to their readable labels and safely returns an unknown stored value unchanged. No field or migration was added.
- The knowledge edit page intentionally uses the clearer heading "Edit brand information". Updated the test to assert the current user-facing copy rather than an outdated heading.
- The dashboard now says "Get started with Workbeam". Updated the stepper test to assert the current heading rather than the previous copy.
- Updated the final audit's expected test-count note: the actual discovered count was 92, not the earlier estimate of 94.

### Validation status
- Fixes are committed to `feature/public-landing-page-tour`.
- Local re-run is pending. Run the focused Brand Brain and dashboard tests, followed by the full suite and migration check.
- The simulated Research exceptions in the owner's test output are expected failure-path tests; they did not account for the reported test failures.
- No merge to `main` has been performed.

## Shared logo navigation correction — 2026-12-04

- Updated the shared Workbeam logo component to link to the public landing route (`landing`, `/`) instead of the authenticated dashboard route (`home`, `/app/`).
- Because the shared component is reused across the landing page, dashboard, mobile navigation and authentication pages, the correction applies consistently wherever that logo appears.
- Updated the accessible label from "Workbeam dashboard" to "Workbeam home".
- No route, view, model, or migration changes were required.


## AI provider administration visibility — 2026-12-18

### Changes
- Added explicit Django Admin fieldsets for text generation, image generation, image quality approvals, and read-only usage/quota telemetry.
- Kept text and image provider configuration separate so enabling one modality does not imply availability in the other.
- Added regression tests asserting every editable and read-only AIProviderSettings field is included in the admin change form and grouped under the expected section.

### Provider scope clarification
- The currently implemented text adapters and persisted enablement switches are Gemini and OpenAI.
- Groq, OpenRouter, FreeLLMAPI and Ollama are documented provider candidates in the zero-cost research plan, not implemented adapters or model fields on this branch. They must not be represented by non-functional admin switches; their adapters, availability checks, preferences, migrations and tests are a separate implementation scope.
- Image providers currently configured in the model are Gemini, OpenAI, Cloudflare Workers AI, Pollinations and Stable Horde. Cloudflare, Pollinations and Stable Horde remain subject to their existing runtime and quality gates.

### Validation
- Added `ai_providers/test_admin.py` to cover field inclusion, fieldset grouping and read-only telemetry.
- GitHub Actions is expected to run the existing Django CI workflow for this feature branch. Local database-backed tests and browser verification remain the project owner's final confirmation.
- No model or migration changes were made.

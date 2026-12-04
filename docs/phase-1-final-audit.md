# Phase 1 — final template and workflow audit

**Branch:** `feature/public-landing-page-tour`
**Review date:** 2026-12-04
**Status:** Code review updates committed; latest local test run and visual acceptance are still required. The 2026-12-04 owner run found 92 tests with two stale copy assertions and one missing model display property; follow-up fixes are committed, pending re-test.

## Scope reviewed

The review covered the user-facing templates and the views, forms, models, URLs and JavaScript that power their visible actions.

### Template inventory

- Public page: `templates/landing.html`
- Shared application shell: `templates/base.html`
- Account pages: `templates/registration/login.html`, `templates/registration/register.html`
- Shared components: `templates/components/navbar.html`, `sidebar.html`, `footer.html`, `alerts.html`
- Dashboard: `templates/dashboard/home.html`
- Brand workflows: `templates/brands/brand_list.html`, `brand_detail.html`, `brand_form.html`, `brand_brain.html`, `brand_knowledge_form.html`
- Research workflows: `templates/research/research_home.html`, `research_create.html`, `research_detail.html`, `research_source_add.html`, `research/includes/finding_evidence.html`

## User experience and language changes

- Rewrote the landing page headline and product tour in direct, everyday English.
- Made the dashboard checklist and Brand Brain instructions shorter and clearer.
- Simplified Research page headings, helper text, source instructions and finding labels.
- Kept product terms such as Brand Brain where they are part of the product language, while explaining what users can do there.
- Updated the Research source form so it only offers Web sources, the only source type the backend currently supports.
- Kept the Content Engine clearly marked as in development.
- Improved the theme toggle so its icon and accessible label match the saved theme.
- Added an accessible label to the dismiss button in shared alerts.

## Functional and data-integrity findings fixed

### Dashboard
- Removed hard-coded opportunity ideas and sample draft/review/scheduled counts. These were not backed by user records and could be mistaken for real account data.
- Removed dashboard actions that pointed to `#`.
- Replaced them with working links to the user's brands and Research workspace, plus a non-clickable Coming soon card for content creation.
- The dashboard no longer advertises features that do not have working routes.

### Navigation
- Research and Dashboard now show the correct active state in desktop and mobile navigation.
- Planned features are displayed as disabled text, not links that point to `#`.

### Brand Brain
- Retained owner-scoped brand access and brand-scoped knowledge updates.
- Kept knowledge source/provenance controlled by the server.
- Kept removal as a soft delete so records and provenance are preserved.
- Added a readable industry label for saved industry codes such as `technology`; this is a model property and does not require a database migration.

### Research
- Rejects unknown research modes.
- Requires a brand when the user selects brand-linked research.
- Only allows a user to link their own active brand.
- Rejects titles longer than the model's 200-character limit and preserves entered form values when validation fails.
- Sends a newly created session to its detail page and confirms that it was created.
- Offers only Web as a source type until other source integrations are implemented.
- Validates source names and HTTP/HTTPS URLs before saving.
- Keeps duplicate active URLs from being added to the same session.
- Uses POST-only protection for starting runs and removing sources.
- Soft-removes sources rather than deleting their records.
- Claims a research session in a database transaction before starting work, preventing repeated requests from starting duplicate workers.
- Reports a pending state while a rerun's new run record is being created, rather than showing the previous run's completed status.
- Saves findings and marks the run/session complete in one database transaction, so a failed result save does not leave partial findings behind.
- Uses the selected website domains to restrict Tavily searches when all sources are website-specific; results are stored under the matching source. A single source without a URL enables wider web search.
- Keeps session, source and status lookups scoped to the signed-in owner.

## Shared branding and visual consistency

- Added one reusable Workbeam logo component and used it in the signed-in workspace navigation, mobile navigation, landing page and account pages.
- Added a matching SVG favicon and theme-color metadata to every standalone page; pages using the shared base inherit it automatically.
- Standardised page surfaces, cards, headings, form controls, buttons, alerts, dropdowns, tables and accordion states with the existing Workbeam root tokens.
- Applied the same visual language to sign-in and registration pages, including dark-theme-ready surfaces and the shared logo.
- Kept page-specific Brand and Research layouts, but aligned their typography, surfaces, spacing and controls with the shared theme.
- Added cache-busting versions for the shared stylesheet and favicon.
- Applied the saved light/dark theme preference on the landing, sign-in and registration pages as well as the signed-in workspace.

## Tests added

The audit adds coverage for:
- Readable industry labels.
- Dashboard removal of fake data and dead actions.
- Research mode validation and required brand selection.
- Blocking links to another user's brand.
- Valid independent and brand-linked session creation.
- Private research detail access.
- POST-only run and source-removal actions.
- Preventing duplicate workers.
- Rejecting unavailable providers before starting a run.
- Pending status during a rerun.
- Web-only source validation, invalid URLs, duplicate website domains and the single general-source rule.
- Source soft removal and cross-user removal denial.
- Rolling back partial findings when result persistence fails.
- Keeping reliability labels connected to the model's confidence values in the Research detail page.
- Rendering the shared Workbeam logo and favicon on the dashboard, public landing page and sign-in page.

The last owner-run full suite before this audit passed 67 tests. The workflow audit and branding changes were expected to bring the suite to 94 tests, but the owner's latest run discovered 92 tests. The earlier estimate was incorrect; use Django's discovered count as the source of truth. Three assertions were stale after user-facing copy changes, and the missing industry display property has now been implemented without changing the database schema. Re-run the suite on the updated branch and record the actual passing count.

## Validation commands

Run from the Django project directory:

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

Expected migration result: `No changes detected`. No schema migration is intended by this audit.

## Known limitations and follow-up work

- Research currently runs in a daemon thread started by the web process. This is acceptable for the current development workflow but is not durable background processing: a process restart can interrupt a run. Before production use, move this work to a durable task queue/worker and add recovery for sessions left in a running state.
- The dashboard checklist uses the most recently updated active brand when a user has multiple brands. A brand selector or explicit active-brand setting is a future improvement.
- Content creation is not implemented yet and remains marked as coming soon.
- Removed Brand Brain entries and Research sources are retained as inactive records; restore controls are not part of this phase.
- Automated tests do not replace a final browser review. Check the landing page and dashboard at desktop, tablet, 375px and 320px widths after pulling the branch.

## Merge readiness

Do not merge until the updated local checks and full test suite pass, the owner reviews the updated pages, and the open pull request has no unresolved blocking review or CI failures.

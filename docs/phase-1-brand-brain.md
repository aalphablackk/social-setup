# Workbeam Phase 1 — Brand Brain

**Branch:** `feature/public-landing-page-tour`  
**Status:** Phase 1 implementation and final audit committed; latest local verification and product-owner review pending.

## Goal

Complete the existing Brand Brain foundation so a signed-in user can maintain a clear brand profile and a structured library of brand knowledge. The Brand Brain is the user-managed source of context that later research and content workflows can consume.

## Existing data model retained

This phase reuses the existing `Brand` and `BrandKnowledge` models. No duplicate app or model was introduced, and no schema change is currently required.

- `Brand` stores the brand name, type, industry, niche, primary goal, audience, platforms, additional information, owner and active state.
- `BrandKnowledge` stores categorized information, its source, active state and timestamps.

## User workflows

### Brand profile
- Create a brand.
- View a brand owned by the signed-in user.
- Edit the brand profile.
- Keep optional fields optional.

### Brand knowledge
- Add knowledge under a category: story, audience, products/services, voice, expertise, content preferences, goals or other.
- View active knowledge grouped by category.
- Edit an active knowledge entry.
- Remove an entry from the active Brand Brain.

Removing knowledge is a soft delete. The row is retained with `is_active=False`, preserving its history and provenance rather than permanently deleting it.

## Security rules

- All brand pages require authentication.
- Brand queries are scoped by `created_by=request.user`.
- Knowledge records are retrieved through the user's owned brand and the matching brand foreign key.
- Knowledge edit/remove operations reject records that do not belong to the requested brand or are already inactive.
- Knowledge mutation endpoints require POST.
- The source/provenance value is not user-editable. New entries are marked `Source.USER` by the server.

## Implementation files

- `brands/forms.py` — brand profile form and knowledge form.
- `brands/views.py` — profile and knowledge workflows.
- `brands/urls.py` — knowledge edit/remove routes.
- `templates/brands/brand_brain.html` — Brand Brain overview and knowledge library.
- `templates/brands/brand_knowledge_form.html` — knowledge edit form.
- `templates/brands/brand_form.html` — corrected create/edit state.
- `brands/tests.py` — workflow, validation and access-control tests.
- `docs/branch-change-log.md` — chronological implementation record.

## Local verification

Run from the Django project directory with the project's virtual environment active:

```cmd
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test brands
python manage.py test
```

Expected migration check: `No changes detected`. No migration should be necessary for this implementation.

## Out of scope

- Website/social profile ingestion.
- AI-generated brand analysis or automatic knowledge extraction.
- Research and content generation.
- Knowledge version history UI or restore workflow.
- Team/shared brand access.

These capabilities should be planned in their respective later phases rather than added to this foundational workflow.

## Test-suite performance

The initial local run showed unusually high test time: 21 Brand Brain tests took 191.225 seconds and the 57-test suite took 466.275 seconds. The test fixtures create users repeatedly, and Django's production-strength password hasher is intentionally computationally expensive.

The test classes that create or authenticate users now override `PASSWORD_HASHERS` with Django's fast MD5 test hasher. This is scoped strictly to those test classes; normal application settings and real account password storage remain unchanged. This is a standard test-only optimization and does not weaken production password security.

After pulling the performance update, verify with:

```cmd
python manage.py test brands
python manage.py test
```

Record the new runtimes and confirm all 21 Brand Brain tests pass. The 57-test full-suite count was the pre-stepper baseline; the dashboard stepper adds seven test methods (nine dashboard tests total). After pulling the stepper update, run `python manage.py test dashboard` and `python manage.py test` and record the new full-suite count. The code update has not yet been executed in the project owner's local environment.


## Dashboard getting-started stepper

The dashboard includes a persistent, data-driven guide from brand setup to the future Content Engine.

### Steps and completion rules
- **Set up your brand:** complete when the signed-in user has an active brand. Its CTA opens that brand's edit page, or the create-brand page when no active brand exists.
- **Build your Brand Brain:** complete when the active brand has at least one active BrandKnowledge entry. Its CTA opens that brand's knowledge workspace, or routes the user to brand creation first.
- **Research your audience and niche:** complete when the signed-in user has a completed ResearchSession connected to the active brand. Its CTA opens the existing research workspace.
- **Create your first content:** displayed as the destination step, but marked upcoming until the Content Engine and its route are implemented. No fake or dead link is rendered.

Progress counts the three preparation steps only. A click does not mark a step complete; the dashboard derives completion from saved records. Research completion is scoped to both the authenticated user and their active brand. No schema migration is required.

### Verification
Run:
```cmd
python manage.py test dashboard
python manage.py test
```


## Final UX and workflow audit

The public landing page, dashboard, Brand Brain, Research pages, account pages and shared application templates have been reviewed for clear language, working destinations, honest feature status and safe data handling.

See [Phase 1 final audit](phase-1-final-audit.md) for the full template inventory, findings, fixes, test coverage and known limitations.

The final audit also:
- Removed sample dashboard metrics and dead placeholder actions.
- Made the Research workflow validate modes, brand ownership, source types and URLs.
- Prevented duplicate run requests and made result persistence atomic.
- Fixed Research progress polling while a rerun starts.
- Added readable industry labels without changing the database schema.

The last owner-run full suite passed 67 tests before the final audit. The audit adds 20 tests; the updated suite is expected to contain 87 tests. Confirm the actual count and result locally before merge.

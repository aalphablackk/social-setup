# Public landing page and product tour

**Branch:** `feature/public-landing-page-tour`

## Purpose
Provide a public introduction to Workbeam and a guided explanation of the product workflow before visitors register.

## Routes
- `/` — public landing page (`landing`).
- `/app/` — authenticated dashboard (`home`).

The existing dashboard route name remains `home`, so login, registration and dashboard links continue to resolve to the workspace. The public page uses a separate `landing` route.

## Design direction
- The public page and application share the Workbeam root design tokens from `static/css/app.css`.
- Landing-page components use `--wb-primary`, `--wb-secondary`, `--wb-accent`, surface, border, text, radius and shadow tokens rather than introducing a separate brand palette.
- The landing page is designed as a responsive product introduction, with a workspace preview, value propositions, interactive workflow tour, principles and signup CTA.
- The dashboard onboarding guide uses the same root tokens and has a dedicated small-screen layout: compact progress summary, clear step markers, stacked cards, status labels and full-width touch-friendly CTAs.
- Shared stylesheet references include version query strings to reduce stale browser CSS after deployments.

## Product tour
1. Brand Brain — create and maintain the brand profile and knowledge library.
2. Research — explore audience and niche insights.
3. Content Engine — described honestly as in development until its workflow is implemented.

The tour uses accessible tab semantics and supports keyboard navigation. It does not claim that unavailable content-generation features are live.

## Implementation
- `dashboard/views.py` — public landing view and auth-aware CTA.
- `setup/urls.py` — public root and authenticated `/app/` dashboard route.
- `templates/landing.html` — public page structure.
- `static/css/landing.css` — token-based landing-page styling.
- `static/js/landing.js` — accessible interactive tour tabs.
- `static/css/app.css` — shared design system and responsive dashboard onboarding refinements.
- `templates/base.html` — shared favicon, versioned stylesheet and application shell.\n- `templates/components/brand_mark.html` — reusable Workbeam logo used across public, account and workspace pages.\n- `static/favicon.svg` — browser-tab icon matching the Workbeam mark.\n- `static/css/app.css` — shared logo, account-page and application component styling.
- `docs/phase-1-final-audit.md` — final template, language and workflow audit.

No database models or migrations are introduced.

## Local validation
Run:
```cmd
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test dashboard
python manage.py test accounts
python manage.py test
```

Manual review should cover:
- Public root while logged out and logged in.
- Registration and sign-in CTAs.
- Tour tab switching and keyboard navigation.
- Desktop, tablet and mobile landing-page layouts.
- Dashboard onboarding guide at 320px, 375px, 768px and desktop widths.
- Confirm the refreshed CSS and Workbeam favicon are loaded (hard refresh if the browser has old cached assets).\n- Confirm the same logo appears in the workspace navigation, mobile navigation, landing page and account pages.


## Final review notes

- The public copy was rewritten in simpler English and checked against the features that exist today.
- The product tour's Brand and Research links now open the matching workspaces. Signed-out visitors are sent to registration.
- The Content Engine remains clearly marked as in development.
- The dashboard no longer shows sample opportunity cards, fake content counts or links that point nowhere.
- The shared application navigation marks Dashboard, Research and Brands correctly on desktop and mobile. Planned sections are displayed as disabled text rather than dead links.

See [the final Phase 1 audit](phase-1-final-audit.md) for the complete review and known limitations.

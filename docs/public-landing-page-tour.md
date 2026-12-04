# Public landing page and product tour

**Branch:** `feature/public-landing-page-tour`

## Purpose
Provide a public introduction to Workbeam and a guided explanation of the product workflow before visitors register.

## Routes
- `/` — public landing page (`landing`).
- `/app/` — authenticated dashboard (`home`).

The existing dashboard route name remains `home`, so login, registration and dashboard links continue to resolve to the workspace. The public page uses a separate `landing` route.

## Page sections
- Hero and primary registration/workspace CTA.
- Honest product workspace preview built with HTML and CSS.
- Product principles: brand-aware, research-led and human-directed.
- Interactive three-step product tour: Brand Brain, Research and the planned Content Engine.
- Human-review positioning and final CTA.

The tour uses accessible tab semantics and supports keyboard navigation. It describes existing Brand Brain and Research workflows, and clearly labels Content Engine functionality as in development. It does not claim that unavailable content-generation features are live.

## Implementation
- `dashboard/views.py` — public landing view and auth-aware CTA.
- `setup/urls.py` — public root and authenticated `/app/` dashboard route.
- `templates/landing.html` — standalone public page.
- `static/css/landing.css` — responsive landing-page styling.
- `static/js/landing.js` — accessible interactive tour tabs.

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

Manual review should cover the public root while logged out and logged in, registration/sign-in CTAs, tour tab switching, keyboard navigation and mobile layout.

# Workbeam workflow verification — 22 December 2026

## Baseline and review order

This follow-up branches from `staging/workbeam` at `87258b7da62d12f4b8c474ff6b040b90d86dcc90`. It includes the brand-to-images fixes, Word export and release-gate work from [PR #7](https://github.com/aalphablackk/social-setup/pull/7), stacked on [PR #6](https://github.com/aalphablackk/social-setup/pull/6). The preceding staging CI [run 50562553230](https://github.com/aalphablackk/social-setup/actions/runs/50562553230) succeeded. Review these dependencies before promoting anything. This branch is not a deployment; do not merge or deploy without approval.

## What changed

- Research and both carousel status pages use one small status-polling helper, instead of separate intervals that could overlap slow requests or silently retry denied/expired sessions. Temporary outages display a reconnect message and back off; persistent access errors stop the spinner and explain how to reopen the saved work. A status request never creates or restarts an AI job.
- Downloading an individual missing local slide now returns 404 instead of a server error. ZIP exports retain available slides and include a `missing-slides.txt` note when some saved files have disappeared. If none are available, the page explains how to regenerate or replace them. Other storage errors remain distinct from known missing files; this does not certify Cloudinary delivery or privacy.
- An absent Tavily API key previously prevented the application from starting, contradicting the provider-free staging instructions. Research credentials are now optional at startup; attempting an unconfigured service still follows its existing availability checks.
- CI runs Node status tests, checks Django with Tavily credentials omitted, and runs for this branch and staging-targeted pull requests.

## Reproducible checks

From the project directory, use an isolated database and follow the settings in `README.md`. Never run migrations against production to test a branch. For a no-credential startup, leave AI keys absent or empty. The full automated suite uses fake placeholder keys for mock-provider factory tests, as configured in GitHub Actions; never put real credentials in test configuration.

```sh
node --test tests/status_polling.test.cjs
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test content.test_brand_to_images content.test_visuals content.test_document_export --verbosity 2
python manage.py test --verbosity 1
```

Review the read-through in this order:
1. `templates/research/research_detail.html` and the two carousel templates render the saved job's state.
2. `static/js/status_polling.js` checks status once at a time, handles denial/reconnect, stops terminal polling.
3. `content/visual_views.py` scopes download/export to the owner and handles missing local files.
4. `content/test_brand_to_images.py` exercises the complete synthetic brand → research → Groq content → Gemini artwork → persisted PNG/ZIP/Word pipeline. External responses are simulated, and Huey task bodies are invoked locally; this does not prove deployed queue delivery.
5. `content/test_visuals.py` and `tests/status_polling.test.cjs` cover new regressions.

## Release gates still in force

- Use a private, isolated preview only after confirming hosting terms, branch configuration, PostgreSQL runtime role/queue, worker and storage settings. No automatic production deployment, paid requests or billing activation.
- Browser acceptance: follow the existing [brand-to-images walkthrough](BRAND_TO_IMAGES.md) and [release matrix](RELEASE_READINESS.md). Check actual registration/login, brand form, content/research and visual status with slow/offline/expired sessions, slides, downloads, dark/light themes and responsive widths. A simulated DOM/network test is not a visual browser pass.
- Live provider model access, real queue delivery/recovery, Cloudinary durable storage and logged-out asset privacy need separate authorized staging verification. Current direct media URLs may be public even when Django pages are owner-scoped. Do not accept confidential brand material until storage privacy is resolved.
- Record actual staging commit, job IDs, provider/model and usage delta without exposing real credentials.

## Review on your computer

Use the repository's existing virtual environment and local database. After committing/stashing your own local changes, fetch the review branch, switch to it, and install any missing dependencies:

```sh
git fetch origin
git switch fix/workbeam-workflow-verification
git pull --ff-only origin fix/workbeam-workflow-verification
pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py run_local
```

If this is the first time checking out this branch, use `git switch --track origin/fix/workbeam-workflow-verification` instead of the second line. Use a local or disposable database, not production. Keep the existing local .env (ignored by Git); confirm it has SECRET_KEY, DEBUG=True, database settings (MySQL or a disposable DATABASE_URL), and no production provider/storage credentials. The local web and worker share the same configuration. Open http://127.0.0.1:8000 and follow the brand-to-images walkthrough. Only run live provider steps with explicitly approved credentials and budget. An absent key is now valid for checking navigation and login, not for performing live generation.

## Six-stage acceptance snapshot

| Stage | Evidence on this review branch | Still needed |
| --- | --- | --- |
| Brand → research → content → visual → exports | Existing end-to-end Django integration exercises simulated responses, persisted slide images and Word/ZIP downloads; new missing-file tests | Live provider output and completed browser workflow |
| Provider reliability | Earlier retry and accounting regressions retained; optional research credentials now permit app startup | Real provider availability/quotas and configured budget |
| Interface and session continuity | Shared poller tests slow requests, denied/expired sessions, and recovery | Rendered desktop/mobile review; headless executable absent, download blocked, cloud browser refused local connection |
| Operations | Existing PostgreSQL runtime-role queue smoke passed on staging baseline; local migrations/check pass | Production configuration and actual worker private storage/restart acceptance |
| Live staging | No live deployment or provider requests authorized | Isolated preview URL/resources and credentials with explicit approval; Cloudinary privacy verification |
| Release | Dedicated review branch and draft PR; no merge/deployment | Review latest CI, unresolved acceptance gates and approved promotion |

The local full suite uses SQLite and pinned project dependencies except mysqlclient (system headers unavailable). GitHub CI remains configured to cover MySQL and PostgreSQL separately; local SQLite is not a substitute for those jobs. A local Chromium attempt failed because its launcher pointed to a missing executable; downloading the replacement headless browser failed on its CDN. The separate cloud browser returned ERR_CONNECTION_REFUSED against the local dev server. No screenshots or visual acceptance are claimed.

### Recorded local verification

- Django 6.1.1, disposable SQLite, all 300 tests passed in 68.579 seconds. The suite includes the full synthetic workflow and both missing-file tests. CI dummy key strings (not credentials) enable the mocked provider constructors. Two prior runs failed only during five mock SDK setups (first missing dummy credentials, then inherited SOCKS proxy configuration); the clean local rerun passed with those environment differences isolated. No live provider call was made.
- `node --test tests/status_polling.test.cjs`: 3 passed.
- `manage.py check` with Tavily omitted: no issues; `makemigrations --check --dry-run`: no changes detected.
- `git diff --check`: clean. Remote CI on the new revision must be verified separately.

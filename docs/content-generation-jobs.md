# Content generation background jobs

Content creation is submitted as a persisted `ContentGenerationJob`. The web request validates the form, stores only the normalized brief and selected database IDs, then enqueues the job after the transaction commits. The Huey worker reloads the brand and research finding with owner and active/completed-state checks before calling the existing `generate_content_package` service.

## Local worker

Run the Django web server and the Huey consumer in separate terminals, using the same virtual environment and environment variables:

```bash
python manage.py runserver
python -m huey.bin.huey_consumer research.queue.huey
```

The local queue is the SQLite file under `logs/research-queue.db`. Production uses the existing PostgreSQL-backed queue configured for Research. Deploy a long-running worker process alongside the web application; a serverless web request alone does not execute queued work.

## Lifecycle and safeguards

- Jobs move through queued, running, completed or failed states.
- The status page polls an owner-protected endpoint and redirects to the saved draft on completion.
- Job payloads contain brief fields and selected record IDs, not provider credentials or copied research text.
- The worker rechecks ownership and research completion before generation.
- Temporary provider/network failures are retried up to three attempts; terminal errors expose a safe message.
- A periodic recovery task re-enqueues stale jobs and marks exhausted jobs as failed.
- The status endpoint is private, uncached and returns no payload or internal exception details.

## Operational notes

The worker must run continuously for jobs to complete. If it is stopped, jobs remain persisted and the recovery task can re-enqueue stale jobs after its recovery threshold. Generation is not cancellable in this iteration. The status indicator reports real queue/job state, not a fabricated percentage or provider-level progress.

## Local worker

The worker is required for both initial text generation and carousel visual generation. Starting only Django's web server does not execute queued jobs.

From the Django project root, with the same virtual environment and environment variables used by the web server, run these in two separate terminals:

**Terminal 1 — web server**

```cmd
python manage.py runserver
```

**Terminal 2 — shared Workbeam worker**

```cmd
python manage.py run_research_worker
```

The worker command creates a Huey consumer from the shared research.queue.huey instance. The Content app imports content.tasks during app startup, so this same consumer processes research, content and visual jobs. The lower-level equivalent is:

```cmd
python -m huey.bin.huey_consumer research.queue.huey
```

For a single-terminal local workflow, the repository also provides:

```cmd
python manage.py run_local
```

That command starts the worker and web server as child processes and stops both when Ctrl+C is pressed. Run it from the directory containing the repository's manage.py.

The local queue is the SQLite file under logs/research-queue.db. Production uses the existing PostgreSQL-backed queue configured for Research. Deploy a long-running worker process alongside the web application; a serverless web request alone does not execute queued work.

## Authentication continuity

- Content creation, draft detail/editor actions, visual generation, visual replacement/removal/export and both job-status endpoints require an authenticated Django session.
- The authenticated session is carried by ordinary same-origin form submissions and by status polling (credentials: same-origin).
- Authentication does not bypass owner checks: a signed-in user can only access their own drafts and jobs.
- Do not remove login_required or owner-scoped querysets to work around a login redirect. If an already signed-in user is redirected to login, inspect the actual request's host, session-cookie presence and cookie security settings; never share session-cookie values or CSRF secrets in logs.
- In local HTTP development, SESSION_COOKIE_SECURE must remain false (the default when DEBUG=True); a secure-only session cookie is not sent over plain HTTP.

## Operational diagnosis

The worker must run continuously for jobs to complete. A job that remains queued indicates that the consumer has not claimed it; a job that reaches running and then failed points to provider/configuration or generation logic instead. The status indicator reports real queue/job state, not a fabricated percentage or provider-level progress. Generation is not cancellable in this iteration.


## Visible loading feedback

- Long-running form actions opt into the shared loading overlay with `data-loading-overlay="true"`; the submit button is disabled and displays a spinner plus its configured loading label.
- The shared `static/js/app.js` handler runs in capture phase so the overlay is painted before form navigation begins. When changing this script, update the cache-busting version in `templates/base.html`.
- Initial text generation then displays the persisted job status page with live polling.
- Carousel visual jobs display an inline spinner, indeterminate progress bar and status label while queued/running; the draft page polls the job endpoint and refreshes on a terminal state.
- Progress remains indeterminate because the current worker does not report percentage-level provider progress. Never fabricate a numeric percentage.


## Dedicated Carousel Visual Studio
- Open the artwork workspace from a draft using the Visual Studio link.
- Navigate slides individually, inspect the generated image alongside the exact slide copy, and regenerate a selected slide.
- Use the per-slide download action for a single composed PNG, or the ZIP export for the full carousel.
- In local development, Django serves `MEDIA_URL` when `DEBUG=True`; production must use the configured durable media backend.
- The session inactivity window defaults to 14 days and slides forward on each request. Explicit logout and expired sessions continue to require authentication.


## 6 December 2026 — carousel export art direction and typography correction

### Problem confirmed from the user's seven-slide ZIP export
- Every slide used the same large rounded dark rectangle, fixed text coordinates, generic Arial styling and metadata labels.
- The burned-in `SLIDE 01 / 07`, brand name and platform footer competed with the actual message and made the carousel feel like repeated cards pasted over the photography.
- The artwork itself was broadly relevant, but the text treatment obscured it and lacked a deliberate font pairing and slide-specific visual composition.

### Changes
- Replaced the fixed card with a full-bleed image and restrained bottom gradient so photography remains visible.
- Removed burned-in slide counters, brand label and platform footer. Slide position belongs in the Visual Studio navigation, not in exported artwork.
- Added an editorial serif headline + clean sans-serif supporting copy for editorial/warm art direction; bold/minimal/abstract directions use a confident sans headline with sans supporting copy.
- Added a small restrained accent rule, responsive text fitting and consistent safe-area placement.
- Updated image prompts to make each visual reinforce its own slide message, keep the subject in the upper 65%, reserve a quiet lower 35% for typography, and avoid decorative thought bubbles/icons unless requested by the slide.
- Added a Visual Studio action to recompose saved background images with the new layout without calling the image provider or spending additional image-generation credits.
- Bumped visual prompt version to v2 and added regression coverage for removing slide metadata and the saved-background refresh route.

### Existing exports
- Previously generated ZIP files are immutable snapshots and will not change automatically.
- Open Carousel Visual Studio and use **Refresh typography & layout** to recompose saved background images with the new treatment. Then export the ZIP again.
- If the saved background itself does not match its slide message, regenerate that slide after refreshing the layout.

### Verification boundary
- Code and tests committed on feature/content-engine-phase-3.
- CI and local test execution for this latest head are pending; browser review of the refreshed seven-slide export is still required before acceptance.


## Centered type and audience-first writing

- Final carousel typography is horizontally centered as one compact heading/body group; each line is centered independently. The text-safe zone in generated backgrounds should remain calm and avoid covering key subjects.
- Visual prompt version: `carousel-visual-v3`. Existing exports are immutable; use the Visual Studio typography refresh or generate a fresh export to see the new composition.
- Shared generation prompts require audience-specific, plain-language, useful writing across ideas, hooks, carousel copy, captions, explanations, CTAs and talking-head scripts. Slides should form a connected story and each visual direction must match its exact slide message.
- Prompt guidance improves consistency but does not guarantee provider output. Review real generated samples and avoid unsupported claims, fabricated personal experiences, filler and forced engagement.

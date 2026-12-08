# Phase 3 — Acceptance and Manual QA Checklist

**Branch:** `feature/content-engine-phase-3`  
**PR:** [#4](https://github.com/aalphablackk/social-setup/pull/4)  
**Purpose:** Validate that the Content Engine is useful, safe and coherent—not merely that the AI returned valid JSON.

## Automated checks

Run from the Django project root with the project's virtual environment active:

```cmd
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
python manage.py test content --verbosity 2
python manage.py test --verbosity 2
```

Do not generate or commit another migration unless the migration consistency check identifies a real model-state difference. The initial Content app migration is committed as `content/migrations/0001_initial.py`.

## Browser workflow

- [ ] Open Content Studio from desktop navigation.
- [ ] Open Content Studio from mobile/offcanvas navigation.
- [ ] Open Create Content while logged out; confirm authentication is required.
- [ ] Create an independent draft from a manual topic.
- [ ] Create a draft from a broad direction without supplying a complete topic.
- [ ] Create a brand-connected draft; confirm active Brand Knowledge influences the generated result.
- [ ] Confirm another user's brand is not selectable.
- [ ] Select an owned completed Research finding; confirm source provenance is shown on the saved draft.
- [ ] Attempt to submit a finding ID belonging to another user; confirm it is rejected/not found.
- [ ] Compare the recommended angles and select a different angle; confirm the package is rebuilt around the selected perspective.
- [ ] Confirm the carousel has ordered slides and each slide advances the idea.
- [ ] Confirm the caption adds context rather than repeating the slide copy.
- [ ] Confirm CTA is appropriate to the selected objective.
- [ ] Confirm the talking-head script expresses the same idea naturally without reading the carousel verbatim.
- [ ] Review speaking beats and on-screen text cues; edit each list and confirm it persists after saving and reopening.
- [ ] Confirm the primary research item and supporting source links, including publication dates where available, appear in provenance.
- [ ] Regenerate the carousel, caption and script separately; confirm unrelated sections are preserved.
- [ ] Regenerate the full package; confirm the new package and selected angle stay aligned.
- [ ] Edit the title, hook, slide copy, caption, CTA, script, explanation and presentation notes individually; save, reopen and confirm persistence.
- [ ] Approve, duplicate and delete a draft.
- [ ] Confirm one user cannot view, edit, regenerate, duplicate or delete another user's draft.
- [ ] Open AI Provider Settings from Content Studio; confirm only administrator-enabled providers with configured server-side credentials are selectable.
- [ ] Save a default provider and an operation-specific override; confirm other operations continue to inherit the default.
- [ ] On Create Content, find the dedicated **Choose your AI provider** panel immediately below the page hero, before the brief sections.
- [ ] On a saved draft, find visible Provider labels beside each implemented regeneration action and each angle-rebuild action.
- [ ] Create content with a selected provider; confirm the queued job/status page displays the selected provider and model.
- [ ] Change the account default after a job is queued; confirm the queued job still uses its snapshotted provider/model.
- [ ] Regenerate the full package, carousel, caption and talking-head script with different provider choices; confirm the draft records the provider/model used for the latest generation.
- [ ] Disable a provider in Django Admin or remove its server-side API key; confirm it is unavailable and no automatic cross-provider fallback occurs.

## Content-quality scenarios

For each scenario, inspect specificity, audience relevance, distinctiveness, accuracy, human tone, practical usefulness, brand fit and CTA fit.

1. **Current news:** Select a completed research finding with source publication dates inside the last 30 days. Verify that source dates and limitations are respected. Confirm generation is blocked when no finding is selected or all source dates are stale/unknown.
2. **Technical education:** Explain a technical concept to beginners without inaccurate simplification.
3. **Motivation:** Produce a practical lesson grounded in a real example, not generic quotes.
4. **Business/client acquisition:** Address a specific customer problem and build trust without forcing a sales pitch.
5. **Personal/project storytelling:** Use only details supplied by the user; do not invent personal experience.
6. **Independent creator:** Confirm the workflow remains useful without a brand or research session.

## Security and failure cases

- [ ] Malformed provider JSON returns a controlled error and does not create a successful draft.
- [ ] Missing required output fields and invalid carousel slide order are rejected.
- [ ] Provider configuration/API failures show a safe message; secrets and raw provider traces are not exposed.
- [ ] Research material is treated as untrusted source data, not prompt instructions.
- [ ] All state-changing routes require POST and CSRF.
- [ ] User-owned querysets are enforced on every object action.

## Known acceptance boundaries

- Current-news detection is a conservative keyword guard, not a general fact-checker. Users must verify factual claims and sources.
- Initial content creation is queued through Huey and requires a separate worker. Saved-draft regeneration and angle rebuilding remain synchronous. Generation cannot currently be cancelled, and provider-internal progress is not available.
- The editor uses field-level controls for the title, hook, carousel slide copy and visual direction, caption, CTA, talking-head script, speaking beats, on-screen text cues, explanation, presentation and evidence notes. The local browser walkthrough must verify these controls on desktop and mobile.
- No auto-publishing, scheduling, social-account integrations, analytics, project ingestion or rendered video/voice is part of Phase 3.


## Expanded acceptance — provider selection, caption quality, hashtags and carousel visuals

### Gemini/OpenAI provider selection
- [ ] Account-level AI settings allow selecting Gemini or OpenAI as the default provider.
- [ ] Each AI-assisted operation clearly displays its effective provider.
- [ ] Per-operation overrides work independently for ideas, carousel copy, captions, hashtags, talking-head scripts, AI-assisted editing and visuals.
- [ ] Operations without an override inherit the account default.
- [ ] A provider disabled by the administrator or missing required credentials is unavailable with a clear explanation.
- [ ] No silent fallback occurs between Gemini and OpenAI.
- [ ] The selected provider and model are recorded on the generation job and resulting draft/usage record.
- [ ] Changing the account default does not rewrite the provider metadata of completed jobs or drafts.
- [ ] Provider API keys remain server-side and are never exposed in rendered HTML or client-side JavaScript.
- [ ] Automated tests cover preference inheritance, operation override precedence, disabled providers and ownership.

### Caption and hashtag quality
- [ ] Captions use a concrete human perspective, recognizable audience tension and a useful takeaway.
- [ ] Captions complement rather than repeat carousel slide copy.
- [ ] Prompts do not invent personal anecdotes, first-person experience, client results, statistics or unsupported claims.
- [ ] Hashtags are grouped by niche/topic, audience/community, industry, brand and platform/context.
- [ ] Each hashtag group carries provenance; AI suggestions are not labelled platform-researched.
- [ ] No hashtag volume, reach, popularity or trending claim appears without a dated platform/analytics source.

### Carousel visual workflow
- [ ] Text-only carousel creation remains available; visual generation is a separate explicit action.
- [ ] The user sees the selected provider, slide count/scope and any available cost information before starting image generation.
- [ ] Each slide receives an independently stored image asset and generation status.
- [ ] Visual style remains coherent across slides using shared art direction.
- [ ] Exact slide text is rendered separately from the generated visual and remains editable.
- [ ] A user can regenerate one slide visual without changing slide copy or other slide assets.
- [ ] Failed image generation is recoverable and does not discard text content or successful images.
- [ ] Image assets persist across server restarts and are owner-scoped.
- [ ] Preview, image replacement/removal and final export work in a real local browser workflow.
- [ ] Production remote storage is configured and verified before deployment claims are made.


### Brand context, brief choices and approved-content integrity
- [ ] With no brand selected, completed research findings are grouped by their originating brand; independent findings have a distinct group.
- [ ] Selecting a brand filters the research selector to completed findings attached to that brand only.
- [ ] Server-side form validation rejects a finding that does not belong to the selected brand.
- [ ] Tone offers clear presets and a validated custom-tone option.
- [ ] Other free-text brief fields provide relevant suggestions without preventing custom input.
- [ ] The Gemini/OpenAI provider settings action has readable contrast in both light and dark themes.
- [ ] Rebuilding around another angle from an approved draft creates a new draft and preserves the approved record and its research provenance.
- [ ] Editing, regenerating or rebuilding around another angle from approved content creates an independent draft and cannot mutate the approved snapshot.


### Interactive Content Studio and carousel preview
- [ ] Direction, objective, platform, format, tone, audience and recognition-goal options render as interactive cards/chips while preserving required-field validation and accepting custom values.
- [ ] Native select controls remain usable when JavaScript is unavailable.\n- [ ] All carousel slide content remains visible in the no-JavaScript fallback.
- [ ] Selected choice state is visible and keyboard-operable with accessible labels and focus indicators.
- [ ] Carousel preview displays one selected slide as a designed post card with heading, body and brand/platform context.
- [ ] Previous/next controls, slide thumbnails, progress and slide count remain synchronized.
- [ ] Selecting a slide updates its title and visual-direction detail panel.
- [ ] Long slide copy, single-slide packages and larger carousels remain readable and navigable.
- [ ] Carousel and choice controls work at mobile widths and in both light and dark themes.
- [ ] Reduced-motion preference is respected.
- [ ] UI clearly distinguishes a deterministic text preview from generated visual assets; no image generation/export is implied by this preview.


- [ ] The live creative brief summary updates as topic, brand, evidence, direction, objective, tone, audience, recognition goal, platform and format are changed.
- [ ] Existing custom/free-text values remain valid even when they are not one of the displayed suggested choices.

### Simple-English and hook-first generation quality
- [ ] Generated ideas, carousel copy, captions and talking-head scripts use clear, everyday English, short sentences and familiar words; technical terms are explained plainly.
- [ ] Generated copy avoids unnecessary jargon, academic/corporate language, filler introductions and overly complex sentences.
- [ ] For carousel and combined formats, the first slide is the hook slide and its heading exactly matches the package hook.
- [ ] The first-slide body deepens the hook and creates a reason to swipe without unsupported claims or empty clickbait.
- [ ] Slide 2 pays off the opening promise; later slides add new value and form a coherent story rather than repeating points.
- [ ] Regression tests verify first-slide hook normalization and prompt requirements; review real Gemini and OpenAI samples for quality.


## Caption and hashtag acceptance update — 6 December 2026

Implementation is present on feature/content-engine-phase-3:
- Human-perspective caption prompt requirements and explicit anti-fabrication constraints.
- Structured hashtag groups: niche/topic, audience/community, industry, brand and platform/context.
- AI suggestions carry ai_suggested provenance; user-edited tags carry user_edited.
- No platform popularity/trending/validation claim is made without a platform data source.
- Dedicated hashtag regeneration uses the hashtags provider override.

Verification is pending. Run the focused Content tests and complete suite on the current head, then review real provider outputs. Keep the relevant acceptance items unchecked until automated verification and sample review are complete.


## Carousel visual implementation update — 6 December 2026

The visual-generation workflow is now implemented on feature/content-engine-phase-3:
- Separate Gemini and OpenAI image adapters, provider/model snapshots and per-operation provider selection.
- Huey-backed per-slide jobs, retry/recovery, independent source artwork and final composed PNGs.
- Deterministic 1080 × 1350 text composition. Manual text edits refresh the overlay from saved source artwork without another image-generation charge.
- Per-slide regeneration, upload replacement, removal, preview and ZIP export.
- Stale artwork is visibly marked and excluded from export after AI carousel/angle rebuilds or a visual-direction change.
- Approved-content forks and duplicates receive independent copies of their stored assets; cascading deletion cleans up media.
- Optional Cloudinary storage is configured through environment credentials. Vercel image operations are blocked until persistent storage is available.

Automated verification is still pending for the newest commits. Run the complete CI suite and local Windows tests, then perform real provider and browser acceptance. Public/provider account pricing is not guessed; the interface directs users to check their provider billing.


## Latest automated verification — 6 December 2026

GitHub Actions run #696 passed 212 tests, Django system checks, migration consistency/application and PostgreSQL queue smoke checks on commit 03507b6a5ae2b9e243306d0d412fbdb6fdd9d4ec. Provider pricing guidance and related UI/test refinements were committed after that snapshot. Keep final acceptance pending until the current head has its own successful CI run and local/browser/provider acceptance.

The visual-generation UI now surfaces current public standard pricing where it can be grounded: Gemini 3.1 Flash Image approximately $0.067 per 1K output image plus input tokens; OpenAI gpt-image-2.6-flare token rates are shown rather than an invented per-image total. These are reference rates, not account-specific billing quotes. Sources: https://ai.google.dev/gemini-api/docs/pricing and https://platform.openai.com/pricing/.


## Latest CI result — 6 December 2026


GitHub Actions run #754 passed: 215 tests in 44.826 seconds, Django system checks, migration consistency/application and PostgreSQL least-privilege queue smoke checks. Run details: https://github.com/aalphablackk/social-setup/actions/runs/47665730582. Real provider smoke tests, browser acceptance and production worker/media-storage verification remain pending; the CI suite does not make paid provider calls.


Final current-head CI run #754 passed 215 tests plus Django checks, migration consistency/application and PostgreSQL queue smoke checks. Real provider calls and browser/deployment acceptance remain manual.


Final documentation-head CI run #759 passed 215 tests in 36.181 seconds, Django system checks, migration consistency/application and PostgreSQL least-privilege queue smoke checks: https://github.com/aalphablackk/social-setup/actions/runs/47666302403.

## Generation runtime and authentication continuity — 6 December 2026

### Automated local verification reported by the user
- [x] python manage.py migrate applied content.0004_carousel_visual_assets.
- [x] python manage.py check reported no issues.
- [x] python manage.py makemigrations --check --dry-run reported no changes.
- [x] python manage.py test --verbosity 2 passed all 215 tests (611.550 seconds).

### Runtime/browser checks still required
- [ ] Start the web server and the shared worker in separate terminals using python manage.py runserver and python manage.py run_research_worker.
- [ ] Submit a real text-generation request with a configured provider; confirm job transitions queued → running → completed and a draft is saved.
- [ ] Submit a one-slide visual-generation request; confirm the worker consumes the job and persists the final image.
- [ ] Confirm a queued job does not remain queued because the worker is stopped or using a different environment/queue.
- [ ] While already signed in, navigate to Create Content, submit a generation request, open the owned draft, generate visuals and poll both job statuses without being redirected to login.
- [ ] Confirm an anonymous user is still redirected to login and a different authenticated user still cannot access another user's draft/job.
- [ ] If an authenticated user is redirected to login, inspect the request host and whether the browser sends its session cookie; do not weaken authentication or owner checks as a workaround.
- [ ] Review the real provider failure message and worker log for configuration/model/API errors without exposing API keys.

A passing mocked test suite is not evidence of live provider availability, a running Huey consumer or successful browser session continuity. Keep these runtime items unchecked until they are observed.


### Loading and generation feedback — 6 December 2026
- [ ] Submitting Create Content immediately shows a blocking Workbeam loading overlay and a disabled submit button with spinner/working label.
- [ ] The content-generation status page visibly shows queued/running activity and updates from the owner-protected poll endpoint.
- [ ] Submitting Generate Visuals immediately shows the loading overlay and button state.
- [ ] Queued/running visual jobs show an inline spinner, indeterminate progress bar and live status label on the draft page.
- [ ] Completed visual jobs refresh to show persisted assets; partial/failed jobs show their error state without implying success.
- [ ] Verify updated app.js is loaded in the browser (new cache-busting version) on desktop and mobile, in light and dark themes.

The progress indicator is indeterminate by design. Do not display a numeric completion percentage unless the worker starts reporting real progress.


### Carousel Visual Studio and session continuity — 6 December 2026
- [ ] Open Visual Studio from a content draft and verify each slide can be navigated like the text carousel.
- [ ] Verify generated slide artwork loads (not a broken image) in local development and production media storage.
- [ ] Open each image full-size and download an individual slide.
- [ ] Download the complete carousel ZIP and verify every expected image is included.
- [ ] Verify slides with missing/stale/failed artwork show an explicit fallback state rather than a broken image.
- [ ] Verify regeneration status updates in the dedicated page and completed assets appear after refresh.
- [ ] Verify another authenticated user cannot view the workspace or download another owner's artwork.
- [ ] Leave a signed-in browser idle for a representative period; confirm the sliding 14-day session policy and explicit logout behavior.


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


### Centered typography and content quality — 6 December 2026
- [ ] New carousel exports center the complete headline/body group horizontally, with each line centered and balanced safe margins.
- [ ] Typography remains legible against varied backgrounds and does not cover faces, products or key visual details.
- [ ] Headlines are concise, specific and understandable out of context; supporting copy explains rather than repeats.
- [ ] Slide 1 opens with a relatable tension or useful promise; slide 2 develops it; middle slides add distinct value; final slide gives a memorable takeaway and natural CTA.
- [ ] Every visual direction describes an image that directly communicates that slide's heading/body, while retaining consistent campaign art direction.
- [ ] Captions complement rather than repeat carousel copy, sound natural and provide a useful perspective or takeaway.
- [ ] Ideas, talking-head scripts, explanations and CTAs are specific to the supplied audience, objective and brief without invented evidence or personal experience.
- [ ] Recompose existing saved backgrounds or regenerate a fresh export, then inspect all slides at full size before acceptance.


### Idle session continuity fix — 6 December 2026
- [ ] While signed in, leave a Workbeam tab open and idle for at least 15 minutes; confirm `GET /accounts/session/keepalive/` returns 200 every four minutes and the session cookie expiry is refreshed.
- [ ] Switch away from the tab and return; confirm a keep-alive request is sent and authenticated navigation continues without a login redirect.
- [ ] Confirm anonymous keep-alive returns JSON 401 without redirecting or exposing session data.
- [ ] Confirm explicit POST logout clears the authenticated session and subsequent keep-alive returns 401.
- [ ] Confirm an expired session is not silently re-authenticated; the next protected action still requires login.
- [ ] Confirm the session cookie is sent on the keep-alive request for the exact host/protocol used throughout the browser session.


### Hashtag provenance validation — 6 December 2026
- [ ] AI-suggested hashtags pass with or without research context.
- [ ] Research-supported hashtags pass only when the generation request includes supplied research.
- [ ] Research-supported hashtags without research context are rejected.
- [ ] Platform-validated provenance remains rejected unless actual platform validation is implemented.
- [ ] Focused and full test suites pass.


## Carousel visual regression follow-up — 6 December 2026

- [ ] Replacement uploads compose successfully using the saved slide art direction (or Editorial for a new asset).
- [ ] Image prompts explicitly reserve the lower 35 percent as a calm typography-safe zone.
- [ ] Stored asset paths retain sanitized descriptive labels such as `slide-01-composed` while remaining UUID-unique and owner/draft/slide scoped.
- [ ] Focused visual tests and the complete suite pass on the current branch head.


## Final local verification and owner runtime confirmation — 6 December 2026

### Verified
- [x] Focused visual tests: **35/35 passed** (user-provided terminal output).
- [x] Full Django suite: **228/228 passed** (user-provided terminal output).
- [x] Django system check: no issues.
- [x] Migration consistency: no changes detected.
- [x] Owner confirms that generation is working in the application.

The owner confirmation establishes that the generation workflow is functioning in the user's environment. It is not a substitute for each detailed browser/security/deployment check below.

### Still to verify before Phase 3 close-out
- [ ] Desktop and mobile walkthrough, including light/dark themes and loading/status feedback.
- [ ] Edit slide text and confirm the final composition refreshes from saved artwork without another image-provider call.
- [ ] Per-slide regeneration, replacement, removal, stale/failed asset fallback and recovery.
- [ ] Full-size image preview, individual slide download and ZIP completeness.
- [ ] Representative idle-session test, explicit logout and expired-session behavior.
- [ ] Anonymous access and cross-user draft/job/artwork denial.
- [ ] Real provider/model attribution and controlled provider failure behavior.
- [ ] Production Huey worker and durable media-storage verification.
- [ ] Review fresh outputs for current-news evidence, audience relevance, story arc, caption/hashtag provenance and factual accuracy.

### Scope boundary
Publishing, scheduling, social-account integrations, analytics and rendered video/voice remain outside Phase 3 and should not block Phase 3 acceptance unless the product scope is explicitly changed.


## Engagement and monetization strategy acceptance

- [ ] Every generated package displays audience stage, intended engagement action, meaningful conversation prompt, monetization fit, conversion destination and success metric.
- [ ] Educational, trust-building and community posts can explicitly choose no monetization and no conversion destination.
- [ ] Conversation prompts are specific to the post and support genuine replies rather than empty engagement bait.
- [ ] A product/service/offer destination is selected only when supported by the selected brand's supplied knowledge or user's brief.
- [ ] No output invents prices, discounts, affiliate URLs, sponsorships, memberships, testimonials, revenue or platform monetization eligibility.
- [ ] User can edit strategy metadata on a saved draft and it persists after reopening.


- [ ] Saved-draft review visibly presents the strategy contract and its no-guarantees boundary.
- [ ] Strategy fields can be edited, saved, reopened and validated without changing carousel copy or hashtags.

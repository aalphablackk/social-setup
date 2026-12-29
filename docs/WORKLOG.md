# Workbeam — Engineering Worklog

## 5 December 2026 — Phase 2 deployment configuration audit

**Branch:** feature/research-engine-phase-2

### Repository inspection
- Rechecked the live branch, PR #3, current tree and recent commits.
- Confirmed PR #3 remains open, draft and unmerged.
- Inspected the Research Engine queue, worker task, run service, analyzer, web collection service, settings, CI workflow, Docker worker image and Vercel Daemon configuration.
- Confirmed run #63 passed both CI jobs on the documentation-only head 1a5e9ed; it did not include the later code changes described below.

### Findings and implementation
- Found that Django settings attempted to create a project-local logs/ directory and configure a rotating file handler unconditionally. Vercel Functions have a read-only application filesystem apart from /tmp; local file logging could prevent function startup.
- Added setup/logging_config.py to select console-only logging on Vercel and preserve console plus rotating file logging for local development.
- Updated setup/settings.py to use the Vercel-aware logging configuration.
- Found that a non-PostgreSQL production database could select the local SQLite Huey queue. Added a configuration guard so production requires PostgreSQL queue storage.
- Added five regression tests covering Vercel logging, local file logging and production/local queue backend selection.

### Validation
- Previous code CI: 117 tests passed on MySQL 8.4; PostgreSQL 16 queue CRUD passed under the CI runtime role.
- New code tests have not yet been validated by a GitHub Actions run at the latest code head.
- No production Vercel deployment, Prisma database, or browser smoke test was performed.
- No database migrations were added or changed.

### Next action
Inspect the latest branch head and Actions run. Fix any failures, update the phase tracker and handover with exact evidence, then continue manual research-quality and production worker acceptance.

## 5 December 2026 — Final Phase 2 regression and security verification

### Research-planner correction
- Removed the rule that treated the word “AI” by itself as a signal to append the current year.
- Preserved years explicitly stated in the research brief and avoided appending the current year to queries already tied to an explicit year.
- Added regression tests for historical AI queries and user-specified years.

### Production security defaults
- Added a deployment-aware security settings helper.
- Production defaults enable secure session and CSRF cookies.
- Vercel production trusts the documented X-Forwarded-Proto header and enables HTTPS redirection by default; local development is unchanged.
- HSTS remains provided by the Vercel edge default and must be verified on the real custom domain.

### Final automated verification
- GitHub Actions run #94 passed on code commit c86a74ad93b1618d4eaa922eb150ce59bd082669.
- MySQL 8.4: Django check, migration consistency/application and 127 tests passed in 4.826 seconds.
- PostgreSQL 16: queue schema provisioning and queue/schedule/result/counter CRUD passed using a runtime role without schema CREATE.
- No migrations were added by the final audit fixes.

### Still not verified
- Manual review of actual Quick, Standard and Deep research outputs.
- Production Vercel Function cold start and response headers.
- Actual Prisma Postgres runtime grants and Vercel Daemon deployment/consumption/retry/recovery.

## 5 December 2026 — Documentation consolidation and handover

- Updated README documentation index and production configuration guidance.
- Refreshed the Phase 2 plan and phase tracker with the 127-test CI result and current acceptance gates.
- Refreshed testing/QA, security audit, technical architecture and project handover documents.
- Added a reusable manual research-quality review template for Quick, Standard and Deep.
- Updated PR #3 with the latest code validation and explicit remaining acceptance work.
- Latest code-validated commit remains c86a74ad93b1618d4eaa922eb150ce59bd082669. Documentation-only commits followed; inspect the live feature branch ref for the current documentation head.

## 5 December 2026 — Research collection hot-path optimization

- Audited the collection loop in `research/services/web.py`.
- Replaced repeated reconstruction of the collected-item ID set for every result with one set built before the loop and updated as items are linked.
- This removes avoidable repeated O(n) membership-set construction and keeps membership checks approximately O(1) per result.
- Added a regression test for reusing an existing source item: the item is linked to the new run, is not duplicated in the database, and the run's result count remains correct.
- CI verification is pending for this change.


## 5 December 2026 — Phase 2 close-out

- User confirmed the code audit and manual Quick/Standard/Deep research-quality review are complete.
- Verified GitHub Actions run #124 on `ed097c9`: MySQL 8.4 full suite passed (128 tests); PostgreSQL 16 queue schema provisioning and least-privilege runtime CRUD passed.
- Production Vercel/Prisma worker verification is deferred until deployment; provider model pricing remains an administrator configuration note.
- Phase 2 is ready for PR review. No merge was performed.


## 5 December 2026 — Phase 3 repository audit and expanded product direction

**Branch:** feature/content-engine-phase-3

### Repository audit
- Inspected the Phase 3 branch tree, Django installed apps and root URL configuration.
- Confirmed existing apps: accounts, brands, ai_providers, dashboard and research.
- Confirmed no content app, content models, content generation service, Content Studio routes or saved-content workflow currently exist.
- Inspected Brand/BrandKnowledge ownership and data fields, ResearchSession/ResearchFinding/evidence relationships, ResearchIntelligenceService, AI provider factory/services and AIUsageRecord.
- Confirmed the existing AI provider layer supports Gemini and OpenAI, emits JSON text, and records task type/token usage. AIUsageRecord.research_run is nullable, so content generation can be accounted for without inventing a research run.
- Confirmed research findings expose content opportunities, audience, why-it-matters, limitations, confidence, importance and supporting evidence references. Content must authorize findings through the owning ResearchSession and retain provenance.
- Confirmed existing UI conventions are Django templates and Bootstrap with shared base/navigation and Workbeam CSS/JS.

### Product direction clarified by owner
- Phase 3 must be the core value-validation phase: idea discovery, distinctive angles, audience relevance, recognizable positioning, and practical content creation.
- Support news/current-affairs explainers, business content, motivation grounded in useful lessons, education, authority and other brand-relevant directions.
- Add a companion face-to-camera script and presentation guidance when appropriate, aligned with the same carousel/content idea. This is text/script support only; actual video generation remains Phase 8.
- Maintain evidence discipline for current news and factual claims. Do not invent trends, dates, statistics or promise virality.
- Keep full content strategy/pillars/calendar in Phase 5, project ingestion in Phase 4, publishing in Phase 6, analytics in Phase 7 and video rendering in Phase 8.

### Documentation
- Added `docs/phase-3-repository-audit.md`.
- Expanded `docs/phase-3-content-engine-plan.md` to reflect the owner-approved scope, engine responsibilities, workflows, data design, acceptance criteria and manual quality evaluation.

### Validation status
- This was a repository/documentation audit only. No application code or migrations have been changed.
- Django tests and local runtime checks have not been run during this audit.
- The local developer checkout must pull the documentation commits before implementation continues.


## 5 December 2026 — Phase 3 Content Studio implementation (initial delivery)

**Branch:** feature/content-engine-phase-3  
**Status:** Initial implementation committed; local and CI validation pending.

### Implemented
- Added the `content` Django app, owner-scoped ContentDraft and explicit ResearchFinding provenance records.
- Added the initial migration, admin registration, brief form, routes and Content Studio templates.
- Registered the app and routes and enabled Create Content / My Content navigation on desktop and mobile.
- Added an AI generation service that reuses the configured provider factory and records usage through the existing provider task metadata.
- Added server-side JSON and field validation for idea recommendations, carousel slides, caption, CTA, explanation, presentation guidance and optional talking-head scripts.
- Context is assembled from the selected owner's active Brand Knowledge and a Research Finding whose parent session belongs to that owner. Research text is treated as untrusted input.
- Added owner-scoped draft viewing, editing, approval, duplication, deletion and full/section regeneration endpoints.
- Added initial ownership and output-validation tests.

### Important boundaries
- No social publishing, scheduling, analytics, strategy calendar, project ingestion or video rendering was added.
- Current-news claims are not inferred from the system clock. Research-backed generation includes source publication dates where present and asks the model to disclose limitations.
- Generation is synchronous in this initial slice; asynchronous generation and robust retry/cancellation UX remain follow-up work.

### Validation state
- GitHub source and branch were inspected directly before implementation.
- Tests have been authored but have not yet been executed locally or by GitHub Actions.
- The CI workflow was updated to run for the stacked Phase 3 PR/base branch and direct Phase 3 pushes.
- Do not mark Phase 3 complete until migration consistency, full regression suite, browser workflows, manual output-quality scenarios and CI pass.


### Phase 3 quality guardrails added
- Current-news/latest/trending briefs now require a selected completed research finding with source publication dates within the last 30 days; otherwise generation is blocked with a clear refresh-research instruction.
- The draft review screen now previews the hook, carousel narrative, caption/CTA, talking-head script and presentation/evidence notes before the structured editor.
- Added initial tests for news-intent detection and evergreen-topic handling.

- Added an explicit angle-selection action: choosing a different recommendation rebuilds the package around that selected perspective; subsequent section regeneration receives the stored selected angle.
- Added regression coverage for blocked news generation without a research finding and angle selection preserving the chosen angle.


### Phase 3 CI and acceptance tracking
- GitHub Actions run #140 passed on commit `6453eb70`: both MySQL full-suite/migration checks and PostgreSQL queue smoke checks succeeded. This run predates the latest angle-selection endpoint and its tests.
- Latest angle-selection implementation and tests are committed after that validated head; their CI run is pending.
- Added `docs/phase-3-acceptance-checklist.md` with automated commands, browser workflow, content-quality scenarios, ownership/security checks and known boundaries.
- The JSON package editor is functional but not yet a polished field-by-field editing experience. Keep that UX improvement in the Phase 3 completion gate.

- Replaced the initial raw-JSON draft editor with field-level editing for title, hook, carousel slides, caption, CTA, talking-head script, explanation, presentation and evidence notes. Added length/required-field validation and an editing regression test.

- Fresh-news evidence checks also reject future publication dates; only dated sources between 30 days ago and the current time qualify as fresh.

- Removed the now-unused JSON editor serialization path after the field-level editor replaced the raw JSON textarea.


### Phase 3 automated verification — GitHub Actions run #164
- Validated head: `952f7b720981cfd1c67904117baf2a766cc0d472`.
- MySQL 8.4 job passed: Django system check, `makemigrations --check --dry-run`, migration application and the complete Django test suite.
- PostgreSQL 16 job passed: queue schema provisioning and runtime queue checks under the restricted database role.
- This run includes the field-level content editor and its regression test, angle selection, regeneration, current-news evidence guard and the final cleanup.
- Browser-level workflow and manual generated-content quality review remain owner acceptance tasks; automated CI does not establish real-provider output quality.
- Run: https://github.com/aalphablackk/social-setup/actions/runs/47541334662


## 5 December 2026 — Phase 3 CI verification and content-editor hardening

**Branch:** feature/content-engine-phase-3  
**PR:** #4 (open, draft, unmerged)  
**Validated head before this follow-up:** `425e251073a16482d171542f43cad141a70ed546`

### Automated verification
- GitHub Actions run #170 passed on the exact branch head `425e251073a16482d171542f43cad141a70ed546`.
- MySQL 8.4 job passed Django system checks, migration consistency, migration application and the complete Django test suite.
- PostgreSQL 16 job passed queue schema provisioning and runtime queue operations under the restricted runtime role.
- Run: https://github.com/aalphablackk/social-setup/actions/runs/47541523585

### Code review follow-up
- Added server-side validation for talking-head speaking-beat and on-screen-text arrays rather than accepting arbitrary provider values.
- Added field-level editing and review display for those script cues, preserving the text-only script companion scope.
- Added primary research item links and publication dates to the saved draft's provenance display.
- Added regression coverage for cue validation and editing.
- Updated the Phase 3 acceptance checklist to remove the obsolete JSON-editor note and include these fields.

### Validation state
- The above CI run validates the pre-follow-up code at `425e251`.
- CI for the editor-hardening commits is pending and must pass before calling the code follow-up verified.
- Local desktop/mobile browser walkthrough and real-provider output-quality review remain outstanding owner acceptance tasks. No production deployment or publishing integration was attempted.


### Additional service-boundary hardening — 5 December 2026
- Added direct generation-service authorization checks for selected brands and completed research sessions, so callers outside the form/view path cannot accidentally pass another user's brand or an incomplete/foreign research finding into the prompt context.
- Added regression tests for foreign brand access, foreign research access and incomplete research sessions.
- The follow-up CI run is tracked on the latest Phase 3 branch head; do not treat these new tests as verified until that run completes successfully.

### Final code validation for the hardening follow-up
- GitHub Actions run #184 passed on the exact latest Phase 3 head `b62ea6ee62ef2799db65f1fffdeaf1b2b5cc2135`.
- MySQL 8.4 passed Django system checks, migration consistency, migration application and the complete Django test suite.
- PostgreSQL 16 passed queue schema provisioning and queue operations using the restricted runtime role.
- This head includes the talking-head cue validation/editing and display, research primary-source provenance, and direct service authorization checks for brand and completed research ownership.
- Run: https://github.com/aalphablackk/social-setup/actions/runs/47547125416
- The remaining Phase 3 gates are local desktop/mobile browser walkthrough, responsive UI review, and manual output-quality review using the documented scenarios with a real configured provider. Automated CI does not validate generated content quality.


## 5 December 2026 — Enable the Phase 3 Content Studio from the dashboard

**Branch:** `feature/content-engine-phase-3`  
**PR:** #4 (open, draft, unmerged)

### Finding
- The dashboard onboarding checklist still hard-coded the first-content step as unavailable and rendered a disabled button.
- The dashboard workspace actions also described content creation as still being built and exposed no navigation link.
- The Phase 3 Content Engine routes already exist under `/content/`; the dashboard had not been updated when Phase 3 shipped.

### Fix
- Connected the onboarding content step to `reverse("content:create")`.
- Replaced the disabled “Not available yet” control with an active “Create content” link.
- Updated the workspace content card to open the Content Studio and accurately describe the available content package workflow.
- Added dashboard regression coverage for the active onboarding and workspace links.

### Verification
- Code and tests are committed on this feature branch.
- Local Django checks and GitHub Actions for these exact commits must still be run; do not treat this UI fix as verified until they pass.
- Browser acceptance should confirm that both dashboard entry points open the content creation form.


### Follow-up — dashboard regression assertion correction

- The first local dashboard test run exposed an over-broad assertion: it rejected the phrase "Coming soon" anywhere on the dashboard, including intentionally deferred sidebar modules such as Strategy and Analytics.
- The Content Studio card itself was already rendered as "Available now" and linked to `/content/create/` in the captured test response.
- Removed only the global "Coming soon" assertion. The test continues to verify the active content step, its URL, its CTA, and the workspace Content Studio link.
- This is a test correction, not a rollback of the dashboard feature.
- Re-run dashboard and full-suite tests on the updated commit before treating the fix as verified.


## 5 December 2026 — Content Studio UI/UX and generation feedback

**Branch:** feature/content-engine-phase-3  
**PR:** #4 (open, draft, unmerged)

### Findings
- Content creation was presented as a long, plain Bootstrap form with limited hierarchy and little connection to the Workbeam visual language.
- Synchronous AI generation and regeneration submissions had no visible in-progress state, so the browser could appear unresponsive while waiting for the provider.
- Save, approve, duplicate, delete and angle-selection actions also lacked clear submission feedback.

### Changes
- Redesigned the Content Studio landing page with Workbeam-native hero, feature surfaces, status pills, draft cards and empty state.
- Reorganized the creation brief into three clear stages: starting point, brand/research context, and desired outcome.
- Applied the existing Workbeam design tokens for purple/blue gradients, surfaces, borders, radii, typography and dark mode compatibility.
- Added an accessible global loading overlay with spinner, status heading and explanatory copy for content generation, regeneration and angle rebuilds.
- Added inline spinner/disabled-button feedback for save and other content actions to discourage accidental repeat submissions.
- Added accessible live status semantics and reduced-motion-aware UI styling.
- Bumped static asset query versions so browsers do not keep serving the previous CSS/JS.
- Added Django template regression tests for the creation page and detail-page loading attributes.

### Technical limitation
- Generation remains synchronous. The UI now communicates that work is in progress, but cannot display actual provider progress, intermediate stages, cancellation or background recovery. Those require a background job/status workflow and are not claimed by this change.

### Verification status
- Changes are committed on the Phase 3 feature branch.
- Django template tests, full suite and GitHub Actions for the exact final head must pass before this UI work is considered verified.
- Manual desktop/mobile browser review remains required, including dark mode and long-running provider responses.


### Draft review visual consistency follow-up
- Applied the same Content Studio page width, Workbeam surface treatments, dark-mode-aware text colors and form-control styling to the saved-draft review/editor page.
- Refreshed the stylesheet cache key again after the final detail-page CSS additions.


## 5 December 2026 — Content generation background jobs

**Branch:** `feature/content-engine-phase-3`  
**PR:** #4 (open, draft, unmerged)

### Architecture and implementation
- Confirmed Research already owns the shared Huey queue: SQLite-backed locally and PostgreSQL-backed in production. Reused that queue; no second broker or dependency was introduced.
- Added persisted `ContentGenerationJob` records with owner, normalized request payload, queue status, attempt count, safe error message, timestamps, task identifier and optional generated-draft relation.
- Changed the Content Studio create route to validate and persist the request, then enqueue after the database transaction commits. The browser no longer waits for the AI provider inside the original POST request.
- Added a Huey worker task that reloads Brand and ResearchFinding records by ID and rechecks owner, active brand and completed research state before invoking the existing generation service.
- Added terminal failure handling, bounded retry for recognized transient provider/network failures, and a periodic stale-job recovery task.
- Added an owner-protected status page and uncached JSON polling endpoint. The browser follows real queued/running/completed/failed state and opens the saved draft when ready; no fabricated completion percentage is displayed.
- Added local/production worker operating notes in `docs/content-generation-jobs.md`.
- Added tests for owner isolation, status payload privacy, queued-state reporting and post-commit enqueue behavior.

### Important operational requirement
- A separate long-running Huey consumer must run alongside the web application. A web request/serverless function does not itself execute the queue. Production worker deployment and database permissions must be verified before relying on background generation.
- Generation is not cancellable in this iteration. Worker-level progress is queued/running/completed/failed; provider-internal progress is not available.
- Existing synchronous regeneration and angle-rebuild actions on saved drafts remain synchronous in this slice; the new job workflow covers initial content creation only.

### Validation state
- Implementation and regression tests have been committed to the Phase 3 feature branch.
- GitHub Actions for this exact implementation head have not yet been checked. Do not treat migration, worker runtime, retry/recovery or full-suite validation as passed until CI and a local worker smoke test complete.
- Browser walkthrough should verify submit, poll, completion redirect, failed state and leaving/reopening the status URL.



## 6 December 2026 — Content-generation job test isolation

- Fixed `content.test_jobs.ContentGenerationJobViewTests.test_create_persists_job_and_enqueues_after_commit`.
- The test previously queried with `ContentGenerationJob.objects.get(owner=self.owner)`, which incorrectly assumed the owner had no other generation jobs. Existing setup or additional job records could make that query raise `MultipleObjectsReturned` even when the request correctly created a new job.
- The test now snapshots the owner's existing job IDs before the POST, filters for jobs created by that request, asserts exactly one new job exists, and validates that job's queued status, payload, enqueue call and redirect.
- Commit: `8b57dfaeb22241f78204a78e23706d5c546cce34` on `feature/content-engine-phase-3`.
- Local test execution and full-suite verification are pending; the change must not be marked verified until run locally and CI passes.


## 6 December 2026 — Approved content library and Content Studio UX

**Branch:** `feature/content-engine-phase-3`

### User acceptance feedback
- User confirmed the job-test correction locally: `content.test_jobs` passed 4/4 and the full Django suite passed 150/150.
- User requested that approved content be discoverable as a separate list, and asked for continued Phase 3 and interface improvements.

### Implemented
- Expanded the owner-scoped Content Studio library with All, Drafts, Approved and Archived filters.
- Added per-status counts, title/topic search, result counts and status-aware empty states.
- Added dedicated visual treatment for the library panel and responsive filter controls using existing Workbeam design tokens, including dark-mode-compatible variables.
- Added regression tests for approved-only listing, status separation, owner isolation, search and invalid-filter fallback.

### Security and behavior
- All list queries begin from the authenticated user's own drafts; status filters and search are applied after owner scoping.
- Approved means the existing explicit `ContentDraft.Status.APPROVED` state; this does not imply scheduled or published to a social platform.
- Existing approval action remains the way to move an item into the Approved list.

### Validation
- The previous user-reported 150/150 suite pass was before this library implementation.
- The new library tests, complete suite, template rendering, migration check and CI have not yet been run against the new commits. Do not mark this follow-up verified until those checks pass.
- Browser acceptance remains necessary for desktop/mobile layout and the approve-to-library workflow.

- Follow-up UX: approved cards now use a clear review action; the detail page shows the approved state and allows the owner to move content back to Drafts. Added regression coverage for this status transition and its detail-page affordance.


## 6 December 2026 — Phase 3 product expansion: capability-level AI controls and carousel visual engine

**Branch:** `feature/content-engine-phase-3`  
**PR:** #4 (open, draft, unmerged)  
**Baseline inspected:** `c024d3e3e04725ff19d34749dd2aa473dc88a2c9`.

### User direction
- Improve captions with a more human, audience-aware point of view.
- Include relevant hashtags with honest research provenance.
- Generate actual visual assets for carousel slides.
- Show a separate AI on/off switch on every capability that uses AI.

### Repository findings
- Initial creation uses the persisted `ContentGenerationJob` and Huey worker; saved-draft regeneration and angle selection still call the AI synchronously.
- The current JSON package has no hashtag structure or image asset references.
- The text generation provider factory exposes Gemini/OpenAI text generation only; it is not an image-generation interface.
- `setup/settings.py` currently enables local `MEDIA_ROOT`; the Cloudinary setup is commented out. Remote persistence must not be assumed.
- Current content generation is one combined provider call, so genuine per-capability switches require service-level gating and separate/manual execution paths, not decorative UI toggles.
- Research findings can support topic relevance but do not establish platform hashtag volume, reach or popularity.

### Owner-approved design
- Independent switches for idea discovery, carousel copy, caption, hashtag suggestions, talking-head script, carousel visuals and AI-assisted editing where offered.
- Defaults enabled for a new brief; disabled capabilities must not call a provider or enqueue work. Manual editing and manual-only creation remain available.
- Caption prompt emphasizes real audience tension, a clear human point of view, useful specifics and natural language; it must not invent personal experience or evidence.
- Hashtags carry explicit provenance. AI-suggested tags must not be presented as platform-validated or trending.
- Carousel images are generated as separate background/illustration assets, with shared art direction. Exact slide typography is rendered separately and deterministically.
- Use existing Huey infrastructure for asynchronous visual work, with per-slide status, retry, individual regeneration and asset persistence.
- Explicit user action and cost awareness are required before image generation; no fabricated cost estimates.

### Implementation and verification status
- Added this product/architecture addendum to the Phase 3 plan and expanded the acceptance checklist.
- This commit is documentation only. No application code, model or migration has been changed yet.
- OpenAI and Gemini official API documentation was reviewed for current image-generation interfaces and model lifecycle. The implementation must use current supported model IDs, not deprecated image model IDs.
- Local Django tests, provider smoke tests, image storage verification and browser tests have not been run for this expansion.
- Authentication diagnostic remains open: confirm whether clicking Content Studio redirects to `/accounts/login/?next=/content/create/` or remains on `/content/create/` while displaying a login screen.

### Next implementation sequence
1. Add validated capability flags and per-slide visual metadata to the data contract/job payload.
2. Implement provider-level gating and manual-only paths.
3. Improve caption/hashtag generation and tests.
4. Implement the image provider abstraction, async asset generation and storage.
5. Add UI switches, previews, per-slide regeneration and deterministic text composition.
6. Run local tests and browser verification; update this worklog with exact command/output evidence.


## 6 December 2026 — Clarification: AI switch means Gemini/OpenAI provider selector

- User clarified that by "AI switch" they mean choosing the AI provider (Gemini or OpenAI), not enabling/disabling AI.
- Product requirement corrected: a default provider selector in AI settings plus per-operation overrides, with the effective provider visible beside AI actions.
- Text and image generation are separate modalities; each requires a provider implementation that actually supports the requested output.
- No silent fallback between providers. Errors and unavailable configuration must be visible; any fallback policy must be explicitly configured and logged.
- Preserve provider/model metadata per job and usage record. Keep API credentials server-side.
- The earlier capability on/off switches are not part of this user requirement and must not be implemented as a substitute.
- This is a documentation clarification only. No application code or tests changed in this correction.


## 6 December 2026 — Gemini/OpenAI provider-selection foundation

**Branch:** `feature/content-engine-phase-3`  
**PR:** #4 (open, draft, unmerged)

### Baseline verification
- Checked PR #4 and confirmed it remains open, draft, unmerged and mergeable.
- GitHub Actions run #273 completed successfully for baseline commit `6461188d62568374fa129b9871b76c81a685014f`.
- Run: https://github.com/aalphablackk/social-setup/actions/runs/47639807294

### Implemented on the feature branch
- Added `AIProviderPreference`, a per-user preference model with a Gemini/OpenAI default and validated operation-specific overrides.
- Added migration `ai_providers.0002_ai_provider_preference`.
- Added server-side provider resolution precedence: explicit operation request, saved operation override, user's default, then site default when no user context is supplied.
- Kept the existing site-level `AIProviderSettings` as the administrator-controlled allowlist. A user cannot resolve a provider disabled by the administrator.
- Registered per-user preferences in Django admin.
- Added tests for default inheritance, user default selection, operation override precedence, explicit request precedence, disabled-provider rejection, invalid override validation and factory resolution.
- Corrected the Phase 3 plan and acceptance checklist: "AI switch" means Gemini/OpenAI provider selection, not AI enable/disable controls.

### Scope and verification boundary
- This is the provider-preference and resolver foundation only. The account settings page, create-form selector, per-action selectors, job/draft model attribution and provider/model pass-through are not yet wired.
- Text provider methods and image-generation interfaces have not yet been changed. Image generation remains unimplemented.
- The new migration and tests have not yet run locally or in CI. Run the full migration consistency check and test suite against the new branch head before treating this implementation slice as verified.
- Do not merge PR #4. Continue in this feature branch.

### Next implementation steps
1. Add the authenticated account AI settings page for default provider and operation overrides.
2. Add the selected provider to the initial content-generation form and persist it in the queued job.
3. Pass the exact provider/model through the Huey worker and record it on the completed draft and usage event.
4. Add a provider selector beside each saved-draft AI regeneration action and pass the choice through the relevant service call.
5. Extend tests to cover request tampering, disabled providers, job persistence and historical provider attribution.


## 6 December 2026 — Provider selection wired through text generation

### Implemented
- Added an authenticated AI Provider Settings page at `/settings/ai/` for the user's Gemini/OpenAI default and operation-specific overrides.
- The settings page only offers providers enabled by the administrator and configured with a server-side API key. API keys are never requested in the UI.
- Linked AI Provider Settings from the Content Studio library and content creation page.
- Added a provider selector to the initial content brief. The chosen provider and configured text model are snapshotted on `ContentGenerationJob` before enqueueing.
- Updated the Huey worker to pass the job's provider/model through the content generation service and store the same attribution on `ContentDraft`.
- Updated text provider methods to accept a pinned model ID, so a queued job is not silently redirected if the environment's default model changes before execution.
- Added per-action provider selectors to saved-draft package, carousel, caption, script and angle-rebuild actions. Each action resolves its own saved operation override when the request does not explicitly choose a provider.
- Saved the effective provider/model on the draft after a regeneration. Existing `AIUsageRecord` continues to record provider, model and task type for successful text requests.
- Added tests for queued job provider/model snapshots, generation-service provider/model pass-through, angle rebuild attribution and the account settings workflow.

### Migration conflict found and corrected
- The first CI attempt for the provider-preference slice (run #312, commit `9d60ccf`) failed at `makemigrations --check --dry-run` because `ai_providers` already had a separate `0003_aiusage_cached_input_tokens` migration. The new preference migration introduced a second leaf.
- Added `ai_providers.0004_merge_provider_preference`, depending on both migration leaves. Neither migration was deleted or rewritten.
- Run #312's PostgreSQL queue smoke job passed; its MySQL job stopped at migration consistency, so it did not run migrations or the test suite.
- CI for the corrected migration graph and the full provider-selection implementation is pending.

### Remaining scope and verification
- Local Django checks and tests have not been run from the developer's Windows checkout. Do not treat this slice as verified until the latest CI run and local migration/test commands pass.
- Real-provider API calls have not been made. Verify Gemini and OpenAI separately with valid server-side credentials before production use.
- Image-generation provider interfaces, asynchronous visual asset jobs, hashtag output and provenance, and deterministic carousel image composition remain unimplemented.
- Browser acceptance is still required for account settings, initial provider selection, action-level overrides, queued status display, and saved-draft regeneration.


### Provider-selection verification — GitHub Actions run #373
- Validated head: `273379acd643f9a4ceaacb5dd13afb728653273b`.
- MySQL 8.4 job passed Django system checks, `makemigrations --check --dry-run`, migration application and the complete suite: **170 tests passed in 18.815 seconds**.
- PostgreSQL 16 job passed queue schema provisioning and restricted-role queue operations.
- This run includes the provider preference migration merge, account settings UI, initial job provider/model snapshot, Huey pass-through, saved-draft action selectors, model pinning, provider attribution and their regression tests.
- Run: https://github.com/aalphablackk/social-setup/actions/runs/47643736570
- The latest documentation-only acceptance update follows this validated head. Local Windows checks, actual Gemini/OpenAI API smoke tests and desktop/mobile browser acceptance remain outstanding.


## 6 December 2026 — Provider selector visibility and handover

### User feedback
- User reported that the Gemini/OpenAI selector was difficult to find on the content-generation pages and requested that handover documentation remain intact and complete.

### UI changes
- Moved the existing initial-generation provider field out of the lower "Shape the outcome" section into a dedicated **Choose your AI provider** panel immediately below the Create Content hero.
- The panel provides a direct link to provider preferences and shows whether an AI provider is available or administrator configuration is required.
- Added visible "Provider" labels and increased the usable width of the provider controls beside full-package, carousel, caption, talking-head and angle-rebuild actions on the saved-draft page.
- Extended Content Studio tests to assert the provider panel and visible action-level controls are present in rendered HTML.

### Handover and documentation
- Added `docs/PHASE-3-HANDOVER.md` as a maintained handover index and operational guide.
- The handover links the existing repository audit, content-engine plan, acceptance checklist, generation-job documentation and chronological worklog. None of those documents were deleted or replaced.
- Documented provider selector locations, provider configuration, secret-handling rules, local Windows commands, worker/web process guidance, browser acceptance, incomplete work and safe continuation order.
- Existing historical worklog entries and verification evidence were preserved.

### Verification boundary
- These latest UI/test/documentation commits have been committed to `feature/content-engine-phase-3`.
- The GitHub Actions run that passed 170 tests validated the earlier provider implementation commit, not these newest selector-visibility changes.
- The latest UI changes still require CI, local Windows test execution and browser confirmation. No local tests or live provider API calls are claimed in this entry.


### Provider selector form-submission safeguard
- During review of the new prominent panel, caught that moving the provider field above the form would have left it outside the POST form. Corrected the placement so the selector is inside the generation form, immediately after the CSRF token, while remaining visually above the brief sections.
- Added a regression assertion that the rendered provider field occurs inside the initial generation form.
- This is a code review correction; the newest test has not yet been run locally or in CI.


## 6 December 2026 — Brand-scoped evidence, brief options, theme contrast and approved-angle safety

### User requirements
- Research evidence must follow the selected brand. When no brand is selected, findings should remain discoverable but be grouped under their originating brand (or Independent research).
- Brief inputs should provide useful predefined options, including tone, without removing the ability to express a custom voice.
- The Gemini/OpenAI configuration action must remain readable in light mode.
- Building content around another angle must never overwrite an already approved version.

### Implemented on `feature/content-engine-phase-3`
- Research findings in the Create Content form are now grouped by their Research Session brand. Independent research is explicitly grouped as **Independent research**.
- When a brand is selected, the form's server-side research queryset is restricted to completed findings from that brand. The selector also filters its visible brand group immediately when the user changes the brand.
- Added structured tone options (conversational, professional, authoritative, educational, thoughtful, storytelling, bold, empathetic, persuasive and witty), plus a custom-tone path.
- Changed the hero's Gemini/OpenAI configuration link from a light-only outline style to the Workbeam theme-aware secondary outline style. The link now uses the same design tokens as other controls in both themes.
- Selecting a different angle from an approved draft now creates a separate draft and copies its research-source links. The approved record, selected angle, package and Approved status are left untouched. Selecting an angle on an unapproved draft continues to update that draft.

### Verification received before this implementation slice
The developer's Windows checkout reported:
- `python manage.py check`: no issues.
- `python manage.py test content ai_providers --verbosity 2`: **48 tests passed** in 75.567 seconds.
These results validate the previously pulled commit `c72a9ac`; they do not validate the new commits recorded below.

### Regression coverage added; execution pending
- Added tests for brand-grouped research options and selected-brand queryset scoping.
- Added a regression test proving an approved draft remains unchanged when a different angle is rebuilt into a new draft.
- Extended the Content Studio page test to check tone options and the theme-aware provider settings link.
- The new tests and latest implementation have not yet been run locally or in GitHub Actions. Browser verification in light and dark themes is also pending.
- Additional work remains to offer guided choices for more brief fields (direction/audience/recognition goal) while retaining custom input, and to review whether every other mutation route should automatically branch approved content rather than requiring the user to duplicate or move it back to drafts.

### Latest implementation commits
- `905fd4cfc8b2aee9e58394456b6441ffe9564e91` — research grouping/scoping and tone choices.
- `1c11498073feb731d4660f6fdebe730064459d81` — preserve approved draft during angle rebuild.
- `c85da4a78dffc554f77846682d8723826b63d9a6` — provider link contrast and client-side research group filtering.
- `4297615cd4a436c30022f32f1727f009d02dff6d` — regression tests.


### Approved-content immutability expanded to all edit paths
- Added a shared editable-copy helper that copies the content fields and research provenance into a fresh Draft while leaving the approved source unchanged.
- Applied the fork behavior to angle rebuilds, manual content edits and section/full-package regeneration. This avoids a misleading Approved status remaining attached to changed content.
- Added a regression test proving edits to an approved record create a separate draft and preserve the original package and status.
- Added guided brief choices for content direction, audience and recognition goal, each with a custom-value path; tone also retains its custom-value path.
- Corrected custom-field cleaning to read the submitted custom value after form binding, since Django cleans each field in declaration order and the companion custom field appears later.
- New implementation commits: `c1ca264d273720341822078d18384685b755ad4a`, `b5b5865d2c5e7f6d8e4247be6ef5dd6ed1f7faa2`, `c1486889e86720d04977fdfdbc7e02f22f80d55d`, `4a5d5267d629d9c34ae13d1b9f8e6e13cb8e2d81`, `39c02fce3cb6c826d58ace5d08debc175f4ba15a`.
- Latest tests have not yet been run locally or in CI. No migration was added; all changes use existing models and JSON fields.


### Approved-copy transaction hardening
- Wrapped creation of the editable draft and copied research-source associations in a database transaction so a partial fork cannot be left behind if a provenance link fails.
- Commit: `8581bb376f30be35e63fe1e4d78232b2693b04ba`.
- This is included in the latest branch head; rerun the full suite locally and confirm the final CI run before acceptance.


### Approved package snapshot isolation
- Deep-copied the saved JSON package before applying manual edits. This avoids mutating nested Python objects on the in-memory approved record while constructing a working copy.
- Updated the approved-edit regression test to compare a true deep snapshot of the original package.
- Commits: `6b95178ec8648ac0524dac90002eb7a46d7b3b9c`, `44426cceaffa1149d334c97e8bdefee7d4f0bf7b`.
- Local execution and final CI remain pending.


### Handover refresh
- Refreshed `docs/PHASE-3-HANDOVER.md` with the latest branch head, no-migration note, current feature behavior, local verification boundary, and CI run #436 status.
- Commit: `9d9c822d6edac768396de576a0fe0de4dc5d2ad7`.


## 6 December 2026 — Visual Content Studio and interactive carousel preview

### User experience direction
The user asked to move the Content Studio away from a plain sequence of forms and make generated carousels feel like visual post cards with their slide details, navigation and interaction.

### Implemented on `feature/content-engine-phase-3`
- Replaced the static two-column carousel storyline with a responsive carousel workspace.
- Added a large visual slide card with a branded header, slide heading/body, footer context and platform label.
- Added previous/next controls, slide count, progress indicator and clickable slide thumbnails.
- Added a contextual details panel that switches the selected slide's visual direction and title.
- Added interactive choice cards for content direction and compact selectable chips for objective, platform, format, tone, audience and recognition goal. The existing Django select fields remain the submitted/validated source of truth; JavaScript progressively enhances them, and without JavaScript the native controls remain available.
- Added Workbeam-token-based styling for light and dark themes, responsive mobile layout and reduced-motion handling.
- Refreshed the static stylesheet cache key.
- Corrected the Content Studio detail page title block while touching the template.

### Regression coverage
- Content Studio tests now render a two-slide fixture and assert the carousel workspace, previous/next controls, slide selection controls and visual-direction details.
- Creation-page tests assert that interactive choice-card enhancement hooks are rendered.
- These tests have been added but have not yet been executed on the latest branch head. The previous local 48-test result in the uploaded terminal log applies to commit `c72a9ac`, before this visual UI work.

### Implementation commits
- `17b764ca1f81da768d5b45a76d339bac4ce8f5ef` — interactive carousel preview template and slide navigation.
- `c3346d11b580c201b7adb48a02cf9712bff9db29` — responsive carousel workspace styling.
- `30e7866c4da394c6da88b88e668a2be131132f00` — interactive brief choice cards.
- `b2ce8fab72d1533c96dce0fc4d383fd9b4beeec2` — theme-aware choice card/chip styles.
- `7a9bd88d71f248bfc8539d0be33d877d98e1a744` — stylesheet cache refresh.
- `98bb20a31c1b40b7597b96dbd4aa355f2ccf52fa` — UI regression assertions.
- `38c540018da345932a99361118916de0625087fb` — corrected field-to-choice-card mapping.

### Remaining acceptance
- Run the focused and full Django test suites on the final branch head.
- Inspect carousel slide sizing with long headings/body copy and one-slide packages.
- Browser-check slide navigation, keyboard interaction, mobile layout, light/dark themes and no-JavaScript fallback.
- Review generated card design with the user's actual brand palette and image assets in a later visual-asset implementation; the current card is a deterministic text preview, not a generated image or exported social graphic.


### Follow-up — preserve open-ended brief values and CI correction
- The first visual-choice implementation exposed a compatibility regression: converting tone, direction, audience and recognition goal to closed ChoiceFields rejected existing direct/custom values such as `Practical` and `Small business owners`.
- GitHub Actions runs #444 and #456 exposed the same failure in `test_create_persists_job_and_enqueues_after_commit` (the view returned the form with HTTP 200 instead of queueing the valid request with HTTP 302).
- Kept the guided presets, but disabled closed-choice validation for those four preference fields. Presets remain the visible UI options; server-side form validation continues to validate required fields and custom-value inputs, while existing custom values remain accepted.
- Added a regression test for custom values on all four fields.
- Fix commit: `0e27684172b62cedd21cabc02fd9663f073752ac`; regression test commit: `272df643392f131ebb530f03f7191ca016e6596d`.
- Latest CI run #465 is testing commit `272df643392f131ebb530f03f7191ca016e6596d`: https://github.com/aalphablackk/social-setup/actions/runs/47648881094. It was still in progress at the time of this documentation update.


### Follow-up — implement custom values with a real open ChoiceField
- The first compatibility attempt set a `validate_choice` attribute on Django ChoiceFields, but the project's Django version does not use that attribute to bypass the invalid-choice check. CI #465 exposed that the values were still rejected.
- Replaced the four guided preference fields with a small `OpenChoiceField` subclass. It retains required-field validation while allowing user-defined values outside the suggested options.
- This preserves existing submissions such as `Education`, `Practical`, `Small business owners` and `Useful AI educator`, while keeping the same visual preset cards/chips.
- Added `OpenChoiceField` implementation commit: `c79f777b0ab83cd27bc57a2ed2ef06e2feb32ac9`.
- Latest branch head must be rechecked for a new CI run; previous run #465 failed before this corrected implementation.


### Carousel progressive-enhancement fallback
- Removed server-rendered `hidden` attributes from non-active carousel slides and detail panels. With JavaScript enabled, the navigator initializes and shows one slide at a time; without JavaScript, all slide content remains visible rather than silently disappearing.
- Added a regression assertion for the second slide and its visual direction in the rendered page.
- Commits: `dfbb887c2c0a1bec96b2b5831f55fd43d97c35cf`, `096281df6e7420f97663dcdf645668769fe9ed0c`.


### Live brief summary and final visual UI handoff
- Added a live creative-brief panel to the create workspace. It reflects topic, direction, tone, platform, format, audience, brand and selected research evidence as the user changes the controls.
- Added responsive, theme-token-based styling for the summary panel and refreshed the app.css cache key to `20261206-contentstudio-cards2`.
- Added template regression assertions for the live summary and its JavaScript update hook.
- Custom choice fields now use `OpenChoiceField`, which preserves required validation without restricting users to the suggested list.
- Current code commits: `83e547da0d2e75ad795ed6e0cbf670854ca8911e`, `0cf0ec3aa0a76f1de3e087a019ff0ced1b47cbe5`, `95bf8285a975b8d9b21b00e44432a0320e69912a`, `5049b75bfa059261cec5dffb44a62babc31634e3`, `b1ba156e643a15f1346e0a3020f2e7587e49c521`, `c79f777b0ab83cd27bc57a2ed2ef06e2feb32ac9`.
- CI run #490 is queued for the later carousel fallback/test commit `096281df6e7420f97663dcdf645668769fe9ed0c`: https://github.com/aalphablackk/social-setup/actions/runs/47649193049.
- Local Django tests and real-browser visual checks remain pending.


### CI verification — interactive brief and carousel implementation
- GitHub Actions run #481 passed on commit `c79f777b0ab83cd27bc57a2ed2ef06e2feb32ac9`.
- Complete Django test suite: **175 tests passed** in 25.607 seconds.
- Django system check and migration consistency check passed.
- PostgreSQL queue smoke job passed.
- Run: https://github.com/aalphablackk/social-setup/actions/runs/47649113273
- This run includes the live brief panel, choice cards/chips, open-choice compatibility fix and interactive carousel preview, but predates the final no-JavaScript carousel fallback and its extra regression assertion.
- CI run #490 is still validating that final fallback/test change: https://github.com/aalphablackk/social-setup/actions/runs/47649193049.


### Live brief completeness
- Extended the live brief summary to reflect objective and recognition goal as well as topic, direction, tone, platform, format, audience, brand and research evidence.
- Added template regression assertions for the objective and recognition summary fields.
- Commits: `4b11da5f0275044e14313cf79ebeb596fc5b6ed3`, `a9d3ab8a947acb242a487777b016bd69b8138f10`.


### CI verification — carousel fallback and preview assertions
- GitHub Actions run #490 passed on commit `096281df6e7420f97663dcdf645668769fe9ed0c`.
- Complete Django test suite: **175 tests passed** in 25.108 seconds.
- Django system check, migration consistency and PostgreSQL queue smoke checks passed.
- Run: https://github.com/aalphablackk/social-setup/actions/runs/47649193049
- This verifies the carousel no-JavaScript content fallback and slide-detail assertions. The later live-summary expansion to include objective/recognition has its own run #504 in progress.

## 6 December 2026 — Simple-English and hook-first carousel generation

### Generation behavior
- Strengthened the shared content-package prompt so all generated ideas and assets use simple, everyday English, short sentences, familiar words and active voice. It explicitly avoids jargon, academic/corporate language and long introductions.
- Added a hook-first carousel rule for carousel and combined formats. Slide 1 must open with a specific, emotionally engaging hook; it cannot start with a greeting, definition, background or agenda. Slide 2 must begin paying off the opening promise, and later slides must build a connected story with new value.
- The first carousel slide heading is normalized to the validated package hook. This makes the hook the actual first slide rather than a separate field that can be disconnected from the carousel.
- The first-slide body remains the supporting copy and should deepen the opening in one or two short sentences. The generation prompt asks for curiosity and impact without unsupported claims, exaggerated promises or empty clickbait.

### Regression coverage
- Added validation coverage proving the first carousel heading always equals the package hook, even if the provider returns a different first-slide heading.
- Added prompt assertions for simple-English requirements, the slide-one hook rule and the prohibition on generic introductions.
- No database schema change or migration is expected.

### Verification state
- Before this change, the user ran the latest pulled branch locally: 175 tests passed; Django system check passed; migration consistency check reported no changes.
- The new generation and regression-test commits have not yet been run locally or in GitHub Actions. Treat the latest code as pending verification until the new CI run and local test output are available.
- Browser review and real Gemini/OpenAI output-quality checks are still required; prompt assertions verify the instruction contract, not subjective content quality.

## 6 December 2026 — Generated text cleanup and dedicated editor

### Generated text
- Added server-side normalization that removes separator-style double hyphens from generated text fields before they are saved. Ordinary hyphenated words are preserved.
- Added regression coverage for hook and slide-body cleanup.

### Editing experience
- Added a dedicated authenticated editor route at `/<draft-id>/edit/` and a separate `templates/content/edit.html` page.
- Removed the large inline editing form from the content detail page and replaced it with a clear Edit content action.
- Kept the carousel preview and content overview on the detail page. Editing fields now live on the separate page, with a focused layout and theme-aware styling.
- The existing save endpoint and its validation remain in place. Saving returns the user to the content detail page.
- Added tests for editor access and the detail-page editor link / absence of inline slide fields.
- Refreshed the stylesheet cache key.

### Visual output boundary
- The current carousel card remains a text-and-layout preview. The repository does not yet produce finished, export-ready slide artwork from this preview. Proper final graphics (brand-aware layouts, typography, image assets, spacing and export) remain a separate implementation milestone and must not be represented as already complete.

### Verification
- Regression tests were added, but this latest code has not yet been executed locally or confirmed by GitHub Actions.


### Follow-up verification fix — 6 December 2026
- The user's first local run after the dedicated-editor change exposed one stale assertion: the detail-page test still expected the save-loading attribute on the detail response.
- Updated the regression test to request the dedicated editor route and assert that the save form exposes `data-loading-text="Saving changes..."` there, while the detail-page checks continue to cover regeneration feedback and carousel preview.
- User-reported verification before this test correction: `python manage.py check` passed; the content app suite had 37/38 passing and the full suite had 177/178 passing. The sole failure was this assertion mismatch, not an application exception.
- Re-run the content tests and full suite after pulling this correction. Do not treat the previous 177/178 result as a pass.


## 6 December 2026 — Human-perspective captions and structured hashtags

### Implemented
- Strengthened the shared content-package prompt so captions start from a recognizable audience situation or tension, add a clear point of view and useful takeaway, and complement rather than repeat carousel copy.
- Explicitly prohibited invented first-person experience, personal anecdotes, client outcomes, statistics and unsupported claims.
- Added structured hashtag groups for niche/topic, audience/community, industry, brand and platform/context.
- Added server-side validation for group categories, duplicate categories, tag count, tag length and safe hashtag characters.
- Generated hashtag suggestions are labelled ai_suggested. The validator rejects platform_validated, because no live platform validation integration exists and the app must not imply popularity or trending evidence.
- Added a dedicated hashtag regeneration action with its own provider preference (hashtags) and visible provider selector.
- Added hashtag display and editor controls for all five groups. Manually edited suggestions are labelled user_edited.
- No database migration is required; hashtag groups are stored in the existing JSON content package.

### Regression coverage added
- Structured hashtag normalization and provenance.
- Rejection of unsupported platform-validation claims and invalid hashtag characters.
- Caption/hashtag prompt requirements.
- Hashtag editing and manual-edit provenance.
- Detail-page hashtag display and provider-specific regeneration control.

### Verification boundary
- Implementation and regression tests are committed on feature/content-engine-phase-3.
- This work has not yet been run in the developer's local Windows checkout or confirmed by a GitHub Actions run at the new branch head.
- Real Gemini/OpenAI sample review is still required to assess caption quality and hashtag relevance beyond prompt and schema tests.
- No claim is made that hashtags have measured popularity, reach or trending status.


## 6 December 2026 — Carousel visual-generation workflow

### Implemented
- Added separate Gemini and OpenAI image-generation adapters. The image operation resolves its own provider/model through the existing per-operation preference system and does not silently switch providers.
- Added persistent CarouselVisualJob and CarouselSlideAsset records, with owner/draft scope, provider/model snapshots, slide selection, art direction, status, prompt version/hash, dimensions, retry count and activity timestamps.
- Added queued per-slide generation through the shared Huey worker, partial-failure handling, retry of transient provider failures and stale-job recovery.
- Added Gemini 3.1 Flash Image and OpenAI image model configuration through server-side settings.
- Added independent source-artwork and final-composition files. Pillow produces a consistent 1080 × 1350 PNG and renders the exact editable slide heading/body separately from the generated background.
- Manual copy edits recompose the saved source artwork locally without another image-generation call. Visual-direction changes and AI carousel/angle rebuilds mark old artwork stale so it cannot be exported as if it matched the new copy.
- Added per-slide regeneration, upload replacement, remove, status polling and ZIP export. Replacement uploads are validated and normalized before composition.
- Approved-draft forks and duplicate drafts copy source and composed artwork into independent owner/draft-scoped files. Direct and cascading deletion clean both stored files.
- Added optional Cloudinary media storage configuration. Vercel visual generation/upload is blocked until durable media storage credentials are configured; local development retains filesystem storage.
- The UI displays provider/model, shared art direction, slide selection, background job status, preview, replacement/removal actions and a clear provider-billing caveat. Workbeam does not invent an account-specific image cost estimate.

### Regression coverage added
- Gemini/OpenAI image adapter payload decoding and provider resolution.
- Prompt art direction, text-free background instructions and deterministic 4:5 composition.
- Job ownership, slide validation, selected-slide queueing, duplicate-job prevention and approved-content forking.
- Per-slide asset persistence, replacement/removal, ZIP export, stale-image exclusion, local text recomposition, independent file copying and cascading file cleanup.
- Worker partial failure, previous-image preservation and stale-job recovery.

### Verification boundary
- CI run #605 passed 196 tests for the earlier visual implementation snapshot.
- Further source-artwork, stale-state, file-cleanup, provider-selector and recovery changes have been added since that run. A fresh CI run on the current head is required before calling this slice verified.
- Real Gemini/OpenAI image API smoke tests, provider billing review, desktop/mobile browser acceptance and production Huey/Cloudinary deployment verification remain outstanding.


## 6 December 2026 — Visual pipeline CI and pricing guidance

- GitHub Actions run #696 passed on commit 03507b6a5ae2b9e243306d0d412fbdb6fdd9d4ec: 212 Django tests, Django system checks, migration consistency/application, and PostgreSQL least-privilege queue smoke checks.
- After that run, added provider-specific published pricing guidance to the visual-generation UI and tests. Gemini 3.1 Flash Image Standard pricing is shown as approximately $0.067 per 1K image plus $0.50 per 1M input tokens; OpenAI gpt-image-2.6-flare is shown with token rates ($8 per 1M image input, $30 per 1M image output, $5 per 1M text input). Exact OpenAI per-image cost varies with token use and resolution. Actual account billing, taxes and currency conversion can differ.
- Pricing references checked 6 December 2026: Google Gemini API pricing https://ai.google.dev/gemini-api/docs/pricing and OpenAI API pricing https://platform.openai.com/pricing/.
- The pricing UI/test changes are newer than run #696; a fresh CI run on the current branch head is still required.


## 6 December 2026 — Pricing and replacement test correction

- CI run #723 ran 213 tests but failed 2 assertions and 1 error. The failures were in test setup/assertions: the replacement-save mock was attached to the successful-upload test instead of the failure-path test, and the pricing assertion expected a published Gemini price while the test intentionally configured a custom model ID for which the UI correctly withheld an estimate.
- Corrected the mock scope and split pricing coverage into supported default-model estimates versus custom-model no-estimate behavior. Added explicit OpenAI standard Images API rate coverage.
- Corrected OpenAI direct Images API Standard rates shown by the UI to $8 per 1M image-input tokens, $30 per 1M image-output tokens and $5 per 1M text-input tokens. These differ from Batch rates and must not be confused with the direct Images API used by this app.
- New CI run #739 was queued against the corrected branch head. Do not mark the newest head verified until it completes.


## 6 December 2026 — Gemini pricing assertion correction

- CI run #739 passed Django system checks, migration consistency/application and PostgreSQL queue smoke checks; the full suite ran 213 tests with one failing assertion.
- The sole failure expected the shorter label "$0.50 per 1M input tokens", while the UI accurately displays "$0.50 per 1M text/image input tokens". Corrected the test expectation to match the displayed pricing note; no application code change was needed.
- Follow-up CI run #740 is required for the corrected head.


## 6 December 2026 — Phase 3 visual pipeline verification passed

- GitHub Actions run #747 passed on the current implementation snapshot: 215 Django tests in 44.596 seconds, Django system check, migration consistency, migration application and PostgreSQL least-privilege queue smoke checks.
- Run: https://github.com/aalphablackk/social-setup/actions/runs/47665730582
- This run includes the corrected replacement-save tests, provider/model/cost UI assertions, Gemini and OpenAI pricing cases, visual worker/recovery, source-artwork recomposition, stale-artwork behavior, file cleanup and approved-draft asset-copy coverage.
- Real provider API calls were intentionally not made in CI; these require the user's own configured keys and incur charges. Browser/mobile acceptance and production worker/Cloudinary verification remain external acceptance tasks.


## 6 December 2026 — Final current-head verification

- GitHub Actions run #754 passed on the latest branch head 9d6ff1f0a5a3814e7fc4adb0011f71d25854ce1a: 215 tests in 44.826 seconds, Django system checks, migration consistency/application, and PostgreSQL least-privilege queue smoke checks.
- Run: https://github.com/aalphablackk/social-setup/actions/runs/47666023280
- No live Gemini/OpenAI provider calls were made in CI. Local Windows verification, real provider smoke tests, browser acceptance and production Huey/Cloudinary checks remain outstanding.


## 6 December 2026 — Documentation-head CI verification

- GitHub Actions run #759 passed on the latest documentation-updated branch head 6d8264b4f4d6c03c64b12bbf7d66f0fdb2d45a0e: 215 tests in 36.181 seconds, Django system checks, migration consistency/application, and PostgreSQL least-privilege queue smoke checks.
- Run: https://github.com/aalphablackk/social-setup/actions/runs/47666302403
- No code changes were made after the #754 implementation verification; this run also verifies the final handover/checklist updates.

## 6 December 2026 — Windows verification and generation runtime investigation

### User-reported local verification
- Applied content.0004_carousel_visual_assets successfully with python manage.py migrate.
- python manage.py check: no issues (0 silenced).
- python manage.py makemigrations --check --dry-run: no changes detected.
- python manage.py test --verbosity 2: 215 tests passed in 611.550 seconds.
- The test output includes expected simulated provider/storage exceptions in failure-path tests; the suite completed with OK.

### Code-path review
- Initial content creation persists a ContentGenerationJob and enqueues it after transaction commit.
- Carousel visual generation persists CarouselVisualJob records and enqueues work on the same Huey instance.
- research/management/commands/run_research_worker.py is the shared consumer command. content/apps.py imports content.tasks during app startup, so the shared worker registers content and visual tasks as well as research tasks.
- The web server alone cannot execute queued generation. The worker must be running with the same checkout, virtual environment, environment variables and queue/database configuration.
- Detailed Windows worker commands and job-state diagnosis are recorded in docs/content-generation-jobs.md.

### Authentication review
- Content creation, visual generation, visual job polling and content job polling are protected by login_required.
- Draft and job retrieval remains owner-scoped.
- The generation-status and visual-status polling scripts explicitly use credentials: same-origin.
- No evidence in the inspected view/template code supports removing authentication or ownership checks. If the browser still redirects an already signed-in user to login, the next diagnostic is the exact request URL/status and whether the browser sent the session cookie. Do not share cookie values or secrets.

### Verification boundary / next action
- The 215 passing tests confirm automated behavior but do not exercise a real Gemini/OpenAI API call or prove that the user's Huey worker is running.
- Next runtime acceptance: run python manage.py run_research_worker alongside runserver, then test one real text-generation job and one single-slide image-generation job. Record whether each job stays queued, reaches running, or fails, and capture the safe error/worker output.
- Browser session continuity still needs an end-to-end check with an already authenticated user.


## 6 December 2026 — visible generation loading and visual job progress

### User-reported UX gap
- The user reported that generation did not visibly communicate that work was happening.
- The shared loading overlay existed, but the shared script had an old cache-busting version; the UI also gave limited live feedback for queued visual jobs.

### Changes
- Hardened the global form-submit loading handler: capture-phase handling, explicit submitter fallback, accessible busy state, immediate button spinner/label, and forced overlay paint before navigation.
- Bumped the shared app.js asset version so browsers request the updated loader instead of reusing a cached script.
- Expanded queued/running carousel visual job UI with a visible spinner, animated progress indicator, current status label, and explanatory background-processing message.
- Visual status polling now updates the displayed state and resolves terminal states before refreshing the page.

### Verification boundary
- Changes are committed on feature/content-engine-phase-3.
- GitHub Actions must validate the updated head. Browser acceptance is still required to confirm the overlay is visible on form submission and that queued/running/completed/failed visual states are represented correctly.
- Progress animation is intentionally indeterminate; no fake percentage is shown because the worker does not expose provider-level progress.


## 6 December 2026 — Dedicated Carousel Visual Studio, image delivery and session continuity

### User-reported issues
- Generated carousel artwork showed a broken image placeholder despite the asset being marked Ready.
- The user could not conveniently open/view and download individual slide artwork.
- Artwork management was embedded in the long content-detail page rather than a dedicated workspace.
- The carousel visuals should use the same slide-by-slide navigation pattern as the text carousel.
- The user reported being signed out after a short idle period.

### Changes on feature/content-engine-phase-3
- Added an owner-scoped dedicated Carousel Visual Studio page at `/content/<draft-id>/visuals/`.
- Added slide-by-slide navigation, preview, original text/visual-direction panel, status labels, regeneration controls and live job polling.
- Added protected individual slide downloads; retained ZIP export for all generated slide images.
- Linked the existing content-detail artwork section to the dedicated Visual Studio and added per-slide download links.
- Added Django development media URL serving when `DEBUG=True`. This addresses local `/media/` requests that otherwise return 404 and display broken image icons. Production continues to use configured durable media storage.
- Extended the session inactivity window to 14 days, refreshes the session expiry on each request, and does not expire the session merely because the browser is closed. Users are still signed out after the configured inactivity window or explicit logout.
- Added regression tests for Visual Studio rendering/navigation, individual image download and cross-user access denial.

### Verification boundary
- Code and tests are committed to the existing feature branch.
- CI and local test execution are pending for this head.
- Browser verification is still required for actual media URL delivery, full-size preview, individual/ZIP downloads, slide navigation, worker updates and idle-session behavior.
- No provider generation result is claimed by this UI change.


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


## 6 December 2026 — centered carousel typography and content quality refinement

### User feedback and inspected export
- Reviewed the user's latest seven-slide ZIP export. The generated backgrounds were usable, but the text treatment was left-weighted and the story/copy needed to feel more audience-specific, coherent and useful.

### Changes
- Centered the complete heading/body text block horizontally on each 1080 × 1350 export, including centered line alignment and centered accent rule.
- Shifted the text-safe image-generation guidance toward a calm central zone so centered type can remain legible without obscuring faces, products or key story details.
- Updated the contrast gradient to support the centered text composition.
- Bumped the visual prompt version to carousel-visual-v3 so newly generated assets are distinguishable from the earlier composition prompt.
- Strengthened shared content-generation instructions across ideas, carousel, captions, explanations, CTAs and talking-head scripts: start from the audience's actual situation, communicate one clear point, use natural plain language, offer a useful next step, remove filler/repetition, and keep each slide's visual direction precisely aligned with its message.
- Added explicit carousel story-arc guidance and concise heading/body recommendations. Added safeguards against unsupported claims, fabricated personal experiences and forced slang.
- Added a regression test that checks the rendered typography's horizontal center and updated prompt assertions.

### Verification boundary
- Code and regression tests are committed on feature/content-engine-phase-3.
- Run the content visual tests and full Django suite locally/CI before acceptance.
- Inspect a fresh seven-slide export after recomposition; existing downloaded ZIP files are snapshots and do not change retroactively.
- Review real provider-generated copy across multiple topics and audiences. Prompt improvements guide the provider but do not guarantee every generated response is high quality; human review and iteration remain necessary.


## 6 December 2026 — idle-tab session continuity fix

### User-reported issue
- User reports Workbeam signs them out too quickly while the page is idle.
- Repository settings already define a sliding 14-day session, `SESSION_SAVE_EVERY_REQUEST=True`, and persistent browser cookies. However, the shared browser UI had no dedicated authenticated keep-alive request while the user left a page open.

### Changes
- Added `accounts:session_keepalive`, a GET-only endpoint that returns JSON and refreshes the authenticated session through Django's session middleware.
- Anonymous requests receive JSON 401, not a login redirect. The keep-alive request cannot unexpectedly navigate the browser.
- Added a shared-layout URL and a browser heartbeat every four minutes while the Workbeam tab is open, plus an immediate refresh when the tab becomes visible or regains focus.
- Network failures do not sign the user out. A confirmed 401 stops further heartbeat attempts.
- Preserved authentication decorators, explicit POST logout, owner checks and the 14-day persistent-session policy.
- Added regression tests for authenticated refresh, anonymous 401/no redirect, GET-only behavior and refreshed cookie max-age.
- Bumped the shared JavaScript cache key.

### Verification boundary
- Changes and tests are committed on feature/content-engine-phase-3.
- Automated tests and browser acceptance are pending. Confirm the heartbeat request returns 200 in the browser Network panel and the session cookie is renewed; verify explicit logout and expired-session behavior still work.
- The heartbeat keeps a visible/open Workbeam tab alive. A browser/device fully closed or suspended for longer than the 14-day cookie lifetime can still require sign-in.


## 6 December 2026 — hashtag provenance validation fix

- Fixed a prompt/validator mismatch that rejected the valid `research_supported` hashtag provenance value.
- `_validate_package` now accepts an explicit `has_research_context` flag. `ai_suggested` remains valid in all cases; `research_supported` is allowed only when the generation request includes research context.
- `generate_content_package` passes the request's actual research context into validation.
- `platform_validated` remains rejected because no live platform validation is performed.
- Added regression tests for research-supported provenance with and without research context and for AI-suggested provenance without research. Existing platform-validation rejection coverage remains in place.
- Verification: code and tests committed on `feature/content-engine-phase-3`; run the focused ContentOutputValidationTests and full CI suite before acceptance.


## 6 December 2026 — Full-suite carousel visual regression fixes

### User-reported local verification
- The focused `ContentOutputValidationTests` suite passed: 11/11.
- Django system check passed and `makemigrations --check --dry-run` reported no changes.
- The full suite exposed 2 failures and 2 errors among 227 tests, all in carousel visual behavior.

### Findings and corrections
- Uploaded visual replacement passed an undefined `art_direction` into the composition service. The view now reuses the slide asset's saved art direction, falling back to Editorial for a first-time upload.
- The image prompt stated the upper 65% composition rule but did not explicitly reserve the lower 35% typography zone. The prompt now states both zones directly.
- The asset storage path discarded the requested filename, making composed-image names impossible to distinguish. Storage paths now preserve a sanitized filename label while retaining a UUID for collision resistance and owner/draft/slide isolation.
- Added regression coverage for safe, descriptive asset filenames.

### Validation status
- Changes are committed to `feature/content-engine-phase-3`; rerun the focused visual tests and full suite locally before treating this regression set as verified.
- No migrations are expected because these changes affect view logic, prompt text and upload-path generation only.


## 6 December 2026 — Phase 3 generation runtime confirmed by owner

**Branch:** `feature/content-engine-phase-3`  
**Verified code head before this documentation update:** `a8edc9d871552416aeb762cf8dfc7ebf6ff6298b`

### Automated verification reported by the user
- Focused carousel visual suite: **35/35 tests passed**.
- Full Django suite: **228/228 tests passed**.
- `python manage.py check`: no issues.
- `python manage.py makemigrations --check --dry-run`: no changes detected.

### Runtime confirmation
- The user subsequently confirmed that generation is working in the application.
- This is recorded as owner-reported runtime confirmation, distinct from the automated test results.
- The confirmation does not by itself establish every individual acceptance detail (for example, exact job-state transitions, all download paths, cross-user denial, idle-session duration, production media storage or production worker deployment). Those checks remain open unless separately observed and recorded.

### Remaining Phase 3 work
1. Finish the browser acceptance checklist for desktop/mobile, light/dark themes, loading states, editing/recomposition, per-slide regeneration/replacement/removal, image preview and individual/ZIP downloads.
2. Verify authentication continuity during a representative idle period, explicit logout, anonymous access and cross-user denial.
3. Verify real provider/model attribution and safe failure behavior for the configured text and image providers; do not expose API credentials.
4. Verify production Huey worker operation and durable media storage (Cloudinary) before deployment claims.
5. Review fresh generated outputs against the documented content-quality scenarios and fix any concrete quality defects.

No new application-code behavior or migration is introduced by this documentation update.


## 6 December 2026 — human-angle editorial quality and prompt efficiency research

### Research-informed direction
- Stronger content should start from a recognizable audience moment, identify a specific tension or unmet need, take a defensible point of view and deliver a concrete payoff.
- Human-sounding copy must not fabricate lived experience, vulnerability, testimonials, customer outcomes or evidence. When a personal example is needed, Workbeam should invite the user to supply one or leave an explicit placeholder.
- Hooks should create curiosity that the body actually resolves. Avoid stock hooks, fake urgency, exaggerated stakes and empty engagement bait.
- Preserve a human review boundary for credibility, brand alignment and final endorsement. AI can accelerate ideation and refinement; it cannot validate an unsupplied personal story or factual claim.

### Research basis
- Kirk & Givi, *The AI-authorship effect* (Journal of Business Research, January 2025): experiments report that perceived AI authorship can reduce positive word-of-mouth and loyalty for emotional marketing messages, with effects differing for factual/editorial assistance. DOI: https://doi.org/10.1016/j.jbusres.2024.114984.
- *Harnessing generative AI for evidence-informed content creation* (Marketing Intelligence & Planning, 2025/2026 publication): describes a hybrid workflow in which AI supports synthesis, ideation and refinement while human oversight remains important for credibility, strategic and brand alignment. DOI: https://doi.org/10.1108/MIP-03-2025-0271.
- OpenAI Prompt Caching documentation: stable shared prompt prefixes can reduce repeated input processing and eligible cached input charges; savings depend on supported model, prefix stability, traffic and actual cache-hit telemetry. https://developers.openai.com/api/docs/guides/prompt-caching.

### Implemented in this slice
- Consolidated repeated prompt instructions and removed a duplicated simple-English rule to reduce prompt bloat without removing the existing audience, safety, hook or carousel requirements.
- Added a human-angle editorial framework: recognizable moments, a specific point of view, useful payoff, respectful audience treatment, truthful first-person boundaries, curiosity with payoff and a silent editorial self-review.
- Added prompt regression assertions for the new requirements.

### Cost-control findings / next work
- Text provider usage already records input/output/cached token counts when the provider supplies them; cost estimates are intentionally omitted when model pricing is not configured reliably.
- Image generation is a separate provider call per selected slide. The deterministic text overlay/recomposition path does not need another image-provider call and should remain the default after text edits.
- Next audit: measure end-to-end tokens/cost by operation, add user-visible generation scope/usage history, protect against duplicate visual submissions, and add configurable usage budgets/limits only after defining fair per-user quotas and billing semantics. Do not add an arbitrary hard cap or silently switch providers/models.
- Prompt caching must be verified from provider usage metadata; do not assume cache savings or alter the Gemini path based on OpenAI-specific caching guidance.

### Verification boundary
- Prompt and test changes are committed on the Phase 3 feature branch.
- Local focused/full tests and real-provider output evaluation must be run after pulling this commit. No live API call or measured cost saving is claimed by this documentation entry.


## 6 December 2026 — owner-directed multi-profile, engagement and monetization expansion

### User direction
- Workbeam must support multiple profiles/brands, not a single assumed identity.
- Content must deliberately invite meaningful audience interaction (especially useful comments and follow-up conversations).
- Engagement and monetization must work together: content should support discovery, recognition, trust, intent and appropriate commercial or community outcomes.
- The product should connect social profiles to their associated brands when the official platform integration is implemented.

### Research-informed decisions
- Buffer's 2026 analysis of 52M+ posts across 10 platforms reports that posts with creator/brand replies were associated with stronger engagement across six platforms. The report explicitly cautions that this is observational and not proof of causation, and that platform metrics/formats differ. https://buffer.com/resources/state-of-social-media-engagement-2026/
- A 2025 Journal of Marketing Management study distinguishes informational, entertaining, remunerative and contextual branded content, and examines how these content types motivate active engagement such as comments and shares. Its authors caution that findings may not generalize to every audience/industry. https://doi.org/10.1080/0267257X.2025.2544808
- Sprout Social's 2026 consumer/marketer report emphasizes human-generated content, platform-specific behavior and personalized customer experiences. https://sproutsocial.com/insights/data/2026-social-media-content-strategy-report/
- Product implication: optimize for meaningful interactions and audience value, not empty comment bait or generic CTA repetition. Design conversion paths without forcing every post to sell.

### Product contract added to Phase 3 plan
- One user can manage multiple personal/business/creator/freelancer/client brand contexts; generation and learning must remain isolated by selected brand/profile.
- Every post gets an intentional primary engagement action, with a specific answerable comment prompt where appropriate.
- Each package should identify purpose, audience stage, intended interaction, monetization fit and configured next step.
- Monetization models include own products/services, lead generation, affiliate/referral, sponsorship/partnership, memberships/subscriptions, events/education and platform-native programs where eligibility is actually confirmed.
- No fabricated offers, pricing, earnings, testimonials, affiliate destinations, platform eligibility or sales attribution.
- Add a comment/reply playbook for human-reviewed community management; do not auto-reply or DM without explicit authorization.
- Design social profile connections as brand-linked OAuth entities with encrypted credential handling, scopes, status, expiry/revocation and audit history. Actual platform OAuth/publishing remains an integration slice requiring official API feasibility/security review; no false "connected" state.
- Add profile-aware usage attribution, separate text/image spend, explicit visual scope, duplicate-action protection, measured costs only and fair quota policy before enforcement.

### Immediate regression correction
- CI run #862 on commit 28980b8 failed only in the full test job because the prompt's consolidated language standard no longer contained the exact compatibility phrase asserted by the existing provider-selection test. The PostgreSQL queue smoke job passed.
- Restored the explicit wording "simple, everyday English" in the language standard while retaining the improved human-angle framework. No product behavior or schema change is intended by this compatibility correction.

### Verification status
- The user's local output reports 227/228 full-suite tests passing, with the same single prompt assertion failure in the focused and full runs; Django system check passed.
- The CI failure is confirmed at workflow run #862: https://github.com/aalphablackk/social-setup/actions/runs/47702893857
- The compatibility correction and this plan/worklog expansion are committed to the existing feature branch. Re-run focused content tests and full CI before treating the corrected head as green.
- No OAuth connection, publishing, analytics, real monetization eligibility or measured revenue feature is claimed as implemented by this planning/documentation update.


## 7 December 2026 — follow-up regression diagnosis

- Owner pulled commit 1def624 and reran the focused and full Django suites.
- Focused content validation: 10 passed, 1 failed. Full suite: 227 passed, 1 failed.
- Both failures are the same assertion in `test_generation_uses_requested_provider_and_pinned_model`: the prompt lacked the exact required phrase `could be mistaken for a real personal experience`.
- Django system check passed and `makemigrations --check --dry-run` reported no changes.
- Root cause: the previous prompt wording expressed the safeguard as a question but did not preserve the explicit phrase asserted by the regression test. Also found and removed an accidental duplicated phrase in the language-standard sentence.
- Corrected the editorial self-review wording to explicitly prohibit details that could be mistaken for a real personal experience unless the user supplied them. This preserves the substantive no-fabrication rule and satisfies the existing prompt contract.
- This correction is pushed on the existing feature branch. Awaiting owner local focused/full suite and CI confirmation; no passing result is claimed yet.


## 7 December 2026 — profile and research context isolation hardening

### Finding
- Architecture review found that the content brief's unbound form grouped research findings by brand, but a submitted independent/no-brand draft could still select a finding from a brand-specific research session.
- The generation service checked research ownership and completion, but did not require the research session's brand to match the selected content brand. A same-user finding from Brand B could therefore be supplied while generating Brand A content through a direct service/job path.
- Brand context validation checked ownership but did not reject an archived/inactive brand when the service was called outside the normal form path.

### Changes
- When a submitted brief explicitly selects Independent / no brand, its research queryset now includes only independent research sessions. Unbound forms continue showing grouped research choices so the user can select a brand first.
- The generation context service now requires research-session brand identity to exactly match the selected content brand (including both being independent).
- The service now rejects inactive brands as well as brands owned by another user.
- Added dedicated regression coverage for independent-vs-brand research, cross-brand research selection, valid matching context and archived-brand rejection.

### Validation boundary
- Changes are committed on the existing `feature/content-engine-phase-3` branch.
- Local focused tests, full suite and CI must run before acceptance. No migration is expected; this is form/service validation only.
- This hardening does not implement monetization configuration, engagement metadata, social OAuth or publishing.


## 8 December 2026 — saved research-source profile isolation

### Audit finding
- The generation service already rejects cross-brand and independent/brand research mismatches, but `ContentDraftResearchSource.clean()` previously checked only that the finding belonged to the same user.
- Normal `objects.create()` calls do not invoke `full_clean()`. The synchronous generation view and editable-copy workflow create source links through this path, so model validation alone was not being applied consistently.
- Background generation also resolves findings by owner and completion before calling the generation service; the service remains the authoritative check for matching the selected brand context.

### Change
- Strengthened the saved research-source relationship to require: same owner, completed research session and exact brand-context match (including independent-to-independent).
- Added model-save validation so ordinary `save()` and `objects.create()` writes execute the relationship checks. This closes the normal application write-path gap; direct bulk operations and raw SQL remain outside Django model validation and must not be used for this relationship.
- Added regression tests for matching brand research, matching independent research, cross-brand rejection, branded/independent mismatch and incomplete sessions.

### Validation
- Code and tests are committed on `feature/content-engine-phase-3`.
- Local focused/full Django tests, system check, migration check and GitHub Actions are pending. No schema change is intended.
- This slice does not add engagement/monetization fields or social OAuth. It strengthens the profile isolation foundation first.


## 8 December 2026 — Phase 3 AI usage attribution audit

- Audited the text usage recorder, provider adapters, content generation service, queued content-generation worker, carousel image-generation service, and content/visual job models on `61c29fc`.
- Confirmed text token usage is recorded only when provider usage metadata is returned; cost estimation is deliberately nullable when model pricing or cached-token details are incomplete.
- Confirmed usage records have no direct user, brand, content draft, content-generation job, or visual-job attribution. Research analysis may be linked indirectly through `ResearchRun`.
- Confirmed image generation is not currently represented in the usage ledger. Each selected slide triggers an individual image-provider request; local recomposition and user uploads do not.
- Documented the missing attribution, retry/idempotency, historical retention, cost provenance and reconciliation requirements in `docs/phase-3-usage-attribution-audit.md`.
- No application code, schema, migration, quotas, or billing behavior changed in this audit.
- Next: design the request-level usage event and context propagation across synchronous generation, queued generation, research analysis and per-slide image jobs; implement with tests before using the ledger for customer-facing spend or entitlements.


## 8 December 2026 — Engagement and monetization strategy contract

**Branch:** `feature/content-engine-phase-3`

- Extended generated packages with validated per-post strategy metadata: audience stage, engagement action, meaningful conversation prompt, monetization fit, conversion destination, conversion note, offer reference and success metric.
- Updated generation instructions to prohibit empty engagement bait and forced sales, and to prohibit fabricated offers, prices, discounts, affiliate links, sponsorships, memberships, customer outcomes, revenue and platform-native eligibility.
- Kept the contract inside the existing package JSON; no schema migration was required.
- Added regression tests for the no-forced-sales path, invalid strategy enum rejection and prompt guardrails.
- Remaining acceptance: expose/edit these fields in the saved-draft UI; run focused/full local tests and verify CI on the exact implementation commit. AI usage attribution remains a separate implementation gate and is not claimed complete.


### Saved-draft strategy review and editing UI

- Added a strategy summary to the saved-draft review page, including a clear no-guarantees disclaimer.
- Added editable controls for audience stage, engagement action, conversation prompt, monetization fit, conversion destination, conversion note, offer reference and success metric.
- Added server-side enum and length validation while preserving the existing strategy data during ordinary content edits.
- Automated regression and browser acceptance remain pending until local and CI verification.


## 8 December 2026 — Request-level AI usage attribution

- Extended AI usage records with text/image usage kind, image request count and deletion-safe user, brand, draft and job identifier snapshots.
- Propagated attribution context through queued text generation and per-slide image generation. Synchronous initial content generation now records owner and selected brand context.
- Successful image-provider requests create one image usage event; local image composition, typography refresh, upload replacement and export do not create provider usage events.
- Image cost remains null because the current adapter response path does not provide a verified provider-billed amount. Text cost continues to use the existing conservative estimate only when complete configured token pricing is available.
- Usage writes remain best-effort and must not break successful generation. This does not yet establish a customer-facing bill, quota or entitlement system.
- Migration and provider tests are required before this change is accepted. Synchronous regeneration and angle rebuild attribution still need review.


### Strategy editor regression coverage

- Added tests for the saved-draft strategy summary and editor controls.
- Added persistence coverage for changing audience stage, engagement action, conversation prompt and success metric.
- Added a negative test confirming unsupported strategy values are rejected without mutating the stored strategy.


## 8 December 2026 — Consolidated Phase 3 status and owner checklist

- Added `docs/PHASE_3_IMPLEMENTATION_STATUS.md` to consolidate implemented profile isolation, engagement/monetization strategy, usage-attribution foundations, current CI evidence, owner browser checks and merge gates.
- Inspected the latest push and PR workflow logs for `9179b84`: both Django test jobs failed (249 tests: 1 failure, 2 errors); PostgreSQL queue smoke passed in both.
- Recorded the exact blockers: undefined `usage_context` in both image adapter methods and a strategy-detail assertion/rendered-ampersand mismatch.
- Phase 3 is explicitly not signed off. PR #4 remains open/draft/unmerged. The checklist distinguishes code changes already present from runtime and owner acceptance still required.


## 19 December 2026 — Integrated research/content workflow candidate

**Branch:** `integration/workbeam-full-workflow`

- Created an integration candidate from `feature/text-agentreach-comfyui-expansion`, which already descends from the Phase 3 Content Engine branch and contains the Agent Reach primary collector with Tavily fallback.
- Added a narrowly scoped Groq compatibility retry: only an HTTP error whose response code is `json_validate_failed` triggers one retry without the JSON-mode request parameter. No model or provider switch is performed. Downstream Workbeam JSON parsing and package validation remain mandatory.
- Added regression tests for the Groq retry and for ensuring the Groq-specific retry does not apply to OpenRouter.
- Added `docs/INTEGRATED_WORKFLOW_ACCEPTANCE.md` covering research collection, provider selection, content generation, configuration, automated tests, live acceptance and merge gates.
- **Validation pending:** no local Windows test run, exact-head CI run, live Agent Reach/Tavily smoke test, Groq live generation, or browser acceptance is claimed by this commit.
- The separate provider-configuration PR remains unmerged. Its OpenRouter free-only policy, admin/configuration improvements and migrations must be reconciled and tested on this integration candidate before final merge.

## 2026-12-20 — Release readiness follow-up

Baseline fdc804bf: recorded CI success, 291 tests and PostgreSQL queue smoke. Added an owner-scoped, read-only Word content export and regression tests. New CI result pending. Document contains saved copy, not embedded images (existing PNG/ZIP export remains separate). No live providers contacted; no production deployment authorized.

- Follow-up: bounded retry exception traversal, session polling stop on denied/missing/redirected responses, restricted localStorage handling, sanitized document XML text and private download cache headers. Added retry regression tests. Source audit identified Cloudinary privacy and live worker verification as release gates. See RELEASE_READINESS.md; no visual browser or live provider test claimed.

## Staging preparation — 20 December 2026

Created staging/workbeam from 95cbe79 after both push and pull-request CI passed. Added staging CI trigger and isolated Vercel preview setup guide (STAGING_VERCEL.md). No production merge, manual deployment, credentials changes or paid provider calls performed. Automatic preview behavior depends on existing Vercel Git integration.


## 22 December 2026 — Local startup and Word-export dependency resilience

- Investigated Windows `ModuleNotFoundError: No module named 'docx'` during URL checks. Both fix and staging already pin python-docx 1.2.0; an existing virtual environment must install refreshed requirements following a pull.
- Moved dependency loading into the export operation. Missing or broken imports now produce a Django system-check warning (`content.W001`) and an owner-only, uncached 503 for Word export instead of crashing the application. Other workflows are not gated on this optional-at-runtime feature.
- Added regression tests for warning, accessible content, preserved draft, successful export after dependency restoration and ownership. CI explicitly verifies installed Word support and checks startup URL resolution with docx deliberately unavailable.
- Prior staging CI run 50562553230 passed 298 tests and PostgreSQL queue smoke. New commits require fresh CI. Live provider, Vercel and browser acceptance remain separate gates.


## 23 December 2026 — Creator-native content and image job diagnostics

- Owner reported stiff TikTok copy and failed images. Reworked repetitive editorial instructions into platform-native social copy guidelines, with concrete hypothetical examples, no unsupported statistics and no invented first-person stories. Existing drafts are unaffected until edited or regenerated.
- Shortened and bounded artwork prompts; aligned the text-free rule with the content prompt; fixed saved visual prompt version.
- Added safe, actionable slide/job errors and protected failure cleanup. Identified Pollinations local cooldown as a reproducible batch failure path; explicitly selected Pollinations now defers and resumes remaining slides without duplicating completed artwork. No paid fallback added.
- Added tests for editorial prompt contract, bounded artwork prompt, cooldown resume, and non-leaking access errors. Exact reported provider/error and live acceptance are pending. Previous 301-test baseline passed on 20802d4 and 2a9081c; new CI required.
### 22 December 2026 — Isolated workflow verification

- Review branch from staging/workbeam at 87258b7. Existing staging CI run 50562553230 and PR #7 CI run 50561380798 were successful.
- Fixed shared research/visual status polling, missing slide downloads/ZIP handling and optional Tavily startup; tests and follow-up instructions in [workflow verification](WORKFLOW_VERIFICATION_2026-12-22.md).
- No production merge, deployment or paid requests. Live staging/provider/storage acceptance remains separate.

## 29 December 2026 — Complete-workflow dashboard review

Reconciled PR #8 with current staging (preserving later Word, creator copy and image-recovery fixes). Added owner-scoped workspace selection, truthful six-stage continuation, resumable generation status, visual record counts and export links. Added ownership, queued/failed job and stale/partial image tests and extended the brand-to-images automated journey. See [29 December walkthrough](WORKFLOW_REVIEW_2026-12-29.md) for local review and unresolved live acceptance gates.

- Follow-up real local Chromium review at 320/390/768/1280 px passed the brand selection, queued-job resume, prefilled research submission, independent script and actual local ZIP/Word download journey with synthetic fixtures. Corrected pending-work marker and decorative icon accessibility. Live provider and deployed storage/worker checks remain outstanding.

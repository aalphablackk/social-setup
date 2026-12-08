# Workbeam Phase 3 — Engineering Handover

**Repository:** `aalphablackk/social-setup`  
**Working branch:** `feature/content-engine-phase-3`  
**Pull request:** [#4 — Phase 3 Content Engine](https://github.com/aalphablackk/social-setup/pull/4)  
**Base branch:** `feature/research-engine-phase-2`  
**Delivery state:** Open draft PR; do not merge without explicit approval and Phase 2 integration.

This is the handover index for the Phase 3 Content Engine. It supplements the existing plan, audit, job documentation, acceptance checklist and worklog; it does not replace them.

## 1. Documentation map — keep all of these intact

| Document | Purpose |
|---|---|
| [Repository audit](phase-3-repository-audit.md) | Existing architecture, code findings, risks and constraints discovered before implementation |
| [Content Engine plan](phase-3-content-engine-plan.md) | Product requirements, data contracts, architecture, delivery slices and deferred scope |
| [Acceptance checklist](phase-3-acceptance-checklist.md) | Automated checks, manual browser scenarios, quality review and security acceptance |
| [Generation jobs](content-generation-jobs.md) | Huey job lifecycle, status polling, retries/recovery and worker operation |
| [Worklog](WORKLOG.md) | Chronological record of implementation, fixes, CI evidence and remaining work |
| [Implementation status](PHASE_3_IMPLEMENTATION_STATUS.md) | Current implemented scope, CI blockers, owner verification checklist and merge gates |
| **This handover** | Current state, local setup, configuration, operational workflow and next steps |

When a requirement changes, update the plan and acceptance checklist. When code changes, update the worklog and relevant technical document. Never delete historical findings or replace the worklog with a summary.

## 2. Current feature summary

### Content Studio
- Authenticated, owner-scoped content creation and saved draft management.
- Optional Brand and completed Research Finding context.
- Structured ideas/angles, carousel copy, hook, caption, CTA, explanation, presentation guidance and optional talking-head script.
- Saved draft editing, approval, duplication, deletion and section regeneration.
- Initial content creation is queued using the shared Huey infrastructure; saved-draft regeneration and angle rebuilding are synchronous.

### Gemini/OpenAI selection
- Account preference page: `/settings/ai/`.
- Administrator allowlist: Django Admin → AI Provider Settings.
- Server-side provider availability requires both administrator enablement and a configured server-side API key.
- User default and operation overrides are stored in `AIProviderPreference`.
- Initial content creation snapshots provider/model on `ContentGenerationJob`.
- Huey worker passes the pinned provider/model into text generation and the resulting `ContentDraft` retains provider/model attribution.
- Saved-draft package, carousel, caption, talking-head and angle-rebuild actions expose provider overrides.
- API keys must never be put in templates, JavaScript, committed settings or browser storage.
- No silent Gemini↔OpenAI fallback is permitted.

**Important scope truth:** the preference form currently includes future operations (hashtags, AI-assisted editing and carousel visuals). Their preferences can be stored, but those operations are not implemented and therefore do not yet execute with those overrides. Do not represent them as complete.

## 3. Where users find the provider selector

- **New generation:** Content Studio → Create Content. The provider selector is now placed in a dedicated **Choose your AI provider** panel immediately below the hero and before the brief sections. It shows a provider-ready state or an administrator-configuration warning.
- **Saved draft:** open a draft. The regeneration controls have a visible **Provider** label beside the full-package, carousel, caption and talking-head regeneration actions.
- **Angle rebuild:** each angle card has its own visible Provider selector.
- **Account defaults:** use the **Provider preferences** / **AI providers** link or open `/settings/ai/`.

Only configured providers appear in the selectors. If a provider is missing, check both the Django Admin allowlist and its environment API key, then restart the Django process/worker after environment changes.

## 4. Configuration and secrets

Configure provider credentials in the server environment (or the project's ignored local environment file, according to the existing settings loader):

- `GEMINI_API_KEY`
- `OPENAI_API_KEY`

Configured text model variables:

- `GEMINI_MODEL`
- `OPENAI_MODEL`

Never paste real credentials into GitHub issues, commits, documentation, screenshots or chat logs. The application must use server-side settings only.

In Django Admin, configure the singleton **AI Provider Settings** record:
- enable Gemini and/or OpenAI;
- select a site default that is enabled;
- ensure at least one provider remains enabled.

A provider is selectable only if it is both enabled and has a non-empty server-side API key. User preferences cannot override the administrator allowlist.

## 5. Local Windows setup and verification

From the existing checkout, preserve the feature branch and pull fast-forward only:

```cmd
cd C:\Socialpost\workbeam\setup
git status --short --branch
git branch --show-current
git checkout feature/content-engine-phase-3
git pull --ff-only origin feature/content-engine-phase-3
```

Confirm the branch is exactly `feature/content-engine-phase-3`. Do not switch to or commit on `main`/ `master`.

With the project's virtual environment active:

```cmd
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
python manage.py migrate
python manage.py test ai_providers content --verbosity 2
python manage.py test --verbosity 2
```

The latest documented GitHub Actions verification before the provider-selector visibility follow-up passed 170 tests on MySQL 8.4, with PostgreSQL restricted-role queue smoke checks passing. That is CI evidence for the validated commit recorded in the worklog, not proof that later commits or the local checkout have been tested. Re-run CI and local tests after pulling the latest changes.

## 6. Worker and web process

Run the Django web server and the Huey worker in separate terminals, using the project's existing documented worker command. Confirm the command in `docs/content-generation-jobs.md` and `python manage.py help` before starting it; do not invent a new worker entry point.

A queued request can remain queued if the worker is not running. The status page polls the persisted job state. Do not diagnose a provider failure until checking whether the worker has claimed the job.

## 7. Manual browser acceptance for provider UI

1. Open Create Content and verify the provider panel appears before the brief sections.
2. Confirm the selector contains every enabled/configured provider and defaults to the user's effective content-package preference.
3. Change provider, submit a generation request and verify the status page shows the snapshotted provider/model.
4. Open the saved draft and verify Provider selectors are visible for each implemented regeneration action.
5. Choose a different provider for one operation and confirm only that operation is regenerated.
6. Confirm the draft's last-generation attribution updates to the provider/model actually used.
7. Save an account default and operation override; verify inheritance and override precedence.
8. Disable a provider or remove its server-side key and verify it becomes unavailable without silent provider switching.
9. Check desktop and mobile widths, form validation, loading overlays and keyboard labels.

## 8. Known incomplete work

- Real Gemini and OpenAI API smoke tests using valid deployment credentials.
- Local Windows migration and full-suite test confirmation after latest pull.
- Browser acceptance on desktop and mobile.
- Human-angle caption prompt improvements.
- Structured hashtag suggestions and honest provenance.
- Actual image-generation adapters for supported modalities.
- Asynchronous carousel visual jobs, per-slide asset persistence/retry/regeneration, preview and replacement.
- Deterministic text composition over generated visual assets.
- Production remote media storage verification.
- AI-assisted editing controls once that feature exists.
- Verify any operation-specific provider override only after the operation's actual code path is implemented.

## 9. Safe continuation order

1. Pull the latest feature branch and run the local checks above.
2. Resolve any CI/local failures before adding features.
3. Complete browser acceptance of the provider selector placement and all current text-generation actions.
4. Improve caption generation and add structured hashtags with provenance and tests.
5. Implement image-generation provider adapters as a distinct modality; validate current provider API/model support before coding.
6. Add queued visual asset lifecycle, storage, per-slide regeneration and deterministic slide composition.
7. Update this handover, plan, acceptance checklist, job docs and worklog with every implementation slice.
8. Only request review/merge after all acceptance criteria and integration prerequisites are met.

## 10. Handover rules

- Keep all work on `feature/content-engine-phase-3`.
- Do not merge PR #4 or retarget its base without explicit approval.
- Preserve existing documentation and historical worklog entries.
- Record exact commit, changed files, migrations, commands, output and CI run links.
- Clearly separate implemented, tested, browser-verified and deferred features.
- Never claim local tests or real-provider calls passed unless the evidence is available.


## 11. Latest provider-selector visibility update

- Latest branch head at handover update: `9d7850f909c6bd27da8d86c312b06070506b9971`.
- Provider panel is placed inside the Create Content POST form, directly after its CSRF token, so the chosen provider is submitted with the brief.
- The panel is visually before the brief sections; saved-draft provider controls have visible labels.
- A regression test checks that the rendered provider input is inside the initial generation form.
- GitHub Actions run #397 is queued for this latest head: https://github.com/aalphablackk/social-setup/actions/runs/47644840095
- Do not claim this newest UI/test change passed until that run completes and local tests/browser checks are performed.


## 12. Latest brand-context and approval-safety update

- Research choices on Create Content are grouped by source brand (and Independent research). Selecting a brand filters the available findings; the server-side queryset is also scoped to that brand.
- Tone now has common presets and a custom-tone option.
- The Gemini/OpenAI configuration link now uses a theme-aware secondary outline style instead of a light-only outline style.
- Choosing a new angle, editing manually, or regenerating a section/package from approved content creates a new draft and copies research-source associations, leaving the approved source unchanged.\n- The brief now offers guided choices for direction, audience, recognition goal and tone, with custom-value inputs for each.
- Regression tests have been added, but must be run locally and in CI before this slice is considered verified.
- Manual browser acceptance is still required in light and dark modes, including switching brands and confirming the research selector options update.


### Approved-copy transaction detail
The shared approved-content fork helper creates the editable draft and copies all linked research sources inside one database transaction. This prevents an incomplete copy with missing provenance if the operation fails.


## 13. Current implementation handoff — 6 December 2026

- Current branch head: `590347fb0040885e096a532802b690c0f3b16e20`.
- No database migration was introduced by the brand-aware research, guided brief, theme-contrast or approved-snapshot changes.
- The guided brief now has presets for direction, tone, audience and recognition goal, with custom-value inputs; topic and additional context remain free-form by design.
- Research options are grouped by source brand when no brand is selected, and the form queryset is scoped to the selected brand on submission.
- Approved records are forked atomically before angle rebuilds, manual edits or regeneration; their original content and research-source associations are preserved.
- The content JSON package is deep-copied before manual field edits to avoid shared nested-object mutation.
- Regression tests cover research grouping/scoping, approved angle branching and approved edit branching.
- Developer local verification before these changes: `manage.py check` clean and 48 tests passed on the previous head. The new tests have not yet been run in the developer checkout.
- GitHub Actions run #436 is in progress: https://github.com/aalphablackk/social-setup/actions/runs/47647678028. Do not treat the latest changes as CI-verified until it completes successfully.
- Manual browser checks still required: light/dark theme contrast, brand switching and research group filtering, custom brief values, and verifying approved content remains unchanged after branching.


## 14. Interactive Content Studio update — 6 December 2026

- Create Content now progressively enhances structured preferences into interactive cards/chips: direction, objective, platform, format, tone, audience and recognition goal. Django fields remain the source of truth; native selects remain available if JavaScript does not load.
- Saved carousel content is shown in a slide-by-slide preview workspace with previous/next navigation, a progress indicator, clickable slide thumbnails and a selected-slide visual-direction panel.
- The current carousel card is a designed text preview using Workbeam theme tokens. It is not a generated image, a final exported graphic or a claim of exact social-platform rendering.
- Updated stylesheet cache key to `20261206-contentstudio-cards1`.
- Regression tests were extended for choice enhancement hooks and a two-slide preview fixture. Run them on the latest pulled head before acceptance.
- Manual checks: desktop and mobile, light and dark themes, keyboard navigation, single/multiple slides, long copy and reduced-motion preference.


### Follow-up — compatibility of visual brief choices
The choice-card UI is a progressive enhancement of the existing Django fields. Tone, direction, audience and recognition goal keep accepting user-defined values (including values posted by existing clients); their preset list is guidance, not a closed vocabulary. The earlier CI runs #444 and #456 exposed a closed-choice validation regression. It was corrected and a regression test added. Latest validation run #465 is pending: https://github.com/aalphablackk/social-setup/actions/runs/47648881094.


### Open-choice implementation correction
The compatibility fix uses a dedicated `OpenChoiceField` subclass for direction, tone, audience and recognition goal. A prior attempt to set `validate_choice=False` did not bypass ChoiceField validation in the project's Django version and CI #465 remained red. The subclass now calls the base Field required-value validation without restricting values to the suggested choices. Verify the current branch head in CI.


The carousel is progressively enhanced: all slide copy is present in the server-rendered HTML. JavaScript turns it into a one-slide navigator; without JavaScript, the slide content remains visible in sequence.


### Live brief preview and current CI state
The creation page includes a live summary panel that updates as the user edits topic, brand, evidence and structured preferences. The static CSS cache key is `20261206-contentstudio-cards2`. The latest UI regression assertions include the summary panel and carousel fallback. CI run #490 is queued for commit `096281df6e7420f97663dcdf645668769fe9ed0c`: https://github.com/aalphablackk/social-setup/actions/runs/47649193049. Do not mark the visual slice verified until this run passes and desktop/mobile browser checks are completed.


### Verification update
GitHub Actions run #481 passed: full Django suite **175 tests passed**, system check and migration consistency passed, and PostgreSQL queue smoke checks passed. It covers the interactive brief, open-choice fields and carousel workspace. Run #490 is still pending for the subsequent no-JavaScript carousel fallback and added assertion. Local Windows verification and browser review remain outstanding.


The live brief summary now includes the selected objective and recognition goal in addition to topic, direction, tone, platform, format, audience, brand and research evidence.


CI run #490 passed with **175 tests**, Django system check, migration consistency and PostgreSQL queue smoke checks. This run covers the carousel no-JavaScript fallback. The latest live-summary expansion (objective and recognition goal) is being checked separately in run #504: https://github.com/aalphablackk/social-setup/actions/runs/47649347353.

## 15. Simple-English and hook-first generation update — 6 December 2026

- The content-generation prompt now requires simple, everyday English across ideas and generated assets: familiar words, short sentences, active voice, plain explanations for necessary technical terms and no unnecessary jargon or corporate/academic phrasing.
- For carousel and combined formats, slide 1 is explicitly the hook slide. The prompt requires a strong, specific opening and forbids greetings, generic introductions, definitions or background-first openings.
- The first slide heading is normalized to the package hook after response validation. The package hook therefore appears as the actual first carousel heading.
- Slide 1 body should deepen the hook in one or two short sentences; slide 2 must pay off the promise; later slides should add new value and form a connected story.
- The prompt explicitly avoids fake claims, exaggerated promises and empty clickbait.
- Regression tests cover hook normalization and prompt instructions. The new changes still require CI and local test execution; the previously reported 175-test local pass predates this update.
- Real Gemini/OpenAI sample review is required to judge output quality beyond prompt-contract tests.

## 16. Dedicated editor and generated-text cleanup — 6 December 2026

- Generated text normalization removes separator-style double hyphens before saving while preserving ordinary hyphenated words.
- Content detail now focuses on the generated package, carousel preview and actions. The large inline edit form has been moved to a dedicated `/<draft-id>/edit/` page.
- The editor is authenticated and owner-scoped; it uses the existing POST save endpoint and validation.
- The current carousel stage is still a text/layout preview, not the final export-ready image artwork. A designed slide renderer/export workflow remains outstanding.
- New tests cover double-hyphen cleanup, editor access, and the reduced detail page. Run the full test suite and manually review the editor on desktop/mobile and in both themes after pulling.


### Follow-up: editor save feedback test — 6 December 2026
The user's first local verification after the editor-page extraction found one stale test assertion. The save form and its `Saving changes...` loading label now live on the dedicated editor route, not the content detail route. The regression test now requests `content:edit` and checks the loading label there. The detail page remains responsible for regeneration/loading feedback and carousel preview. The user's reported full-suite result before this test-only correction was 177 passed / 1 failed; re-run locally after pulling the correction.


## 17. Caption and hashtag slice — 6 December 2026

- Implemented a human-perspective caption prompt: recognizable audience tension, specific point of view, practical takeaway, complementary caption rather than slide repetition, and no invented personal experience, client outcomes or statistics.
- Added five structured hashtag categories and strict output validation. Suggestions are labelled ai_suggested; the app does not claim platform validation or popularity.
- Added independent hashtag regeneration with provider override resolution, display grouped by category, and editing for all categories. Manual edits are marked user_edited.
- Stored hashtag groups inside the existing ContentDraft.package JSON; no schema migration is expected.
- Regression tests were added for normalization, provenance, invalid tag characters, false platform-validation claims, prompt contract, editor persistence and detail UI.
- Implementation commit range begins at 7886bdb9d668f6d01aec67a8458b1d593f25bf04 and includes follow-up UI, validation, tests and newline/provenance corrections. The current branch head must be fetched from GitHub before local pull or CI claims.
- Verification is pending: no local Windows test output or GitHub Actions result for the latest head is recorded here. Real provider output review and browser checks remain required.


## Phase 3 carousel visual handover — 6 December 2026

Implemented the Phase 3 visual pipeline on feature/content-engine-phase-3. The branch now contains Gemini/OpenAI image adapters, provider/model snapshots, shared art direction, Huey per-slide jobs, transient retry and stale-job recovery, independently persisted source artwork and final PNG compositions, manual text re-composition, per-slide retry/replacement/removal, preview and ZIP export. Artwork is marked stale and excluded from export when AI carousel copy or art direction changes. Approved-draft forks and duplicates copy artwork to independent files; cascading deletion cleans both files.

Cloudinary storage is optional for local development and enabled by explicit environment credentials. Vercel image generation/upload is blocked without durable media storage. Production worker and Cloudinary verification remain deployment tasks.

Verification: CI run #605 passed 196 tests on an earlier implementation snapshot. The latest source-image, stale-state, cleanup, and recovery changes still need a fresh CI run and local Windows verification. Real provider smoke tests and desktop/mobile browser acceptance are outstanding.


## Verification and pricing handover — 6 December 2026

Run #696 passed 212 tests plus Django system checks, migration consistency/application and PostgreSQL queue smoke tests on commit 03507b6a5ae2b9e243306d0d412fbdb6fdd9d4ec. Pricing-display and related UI/test refinements were added afterwards; rerun CI against the current branch head before marking Phase 3 accepted.

Image pricing guidance is based on published Standard API rates checked 6 December 2026: Gemini 3.1 Flash Image about $0.067 per 1K image plus $0.50 per 1M input tokens; OpenAI gpt-image-2.6-flare $8 per 1M image input, $30 per 1M image output and $5 per 1M text input. The OpenAI UI shows token rates rather than a guessed per-image total. See https://ai.google.dev/gemini-api/docs/pricing and https://platform.openai.com/pricing/.


## Latest CI correction — 6 December 2026

Run #723 failed 2 test assertions and 1 test error across 213 tests. The issues were test harness placement and a pricing expectation mismatch for a deliberately custom model ID; the application correctly avoided presenting a default-model price for that custom model. The replacement failure mock is now scoped to the failure test, and pricing tests distinguish Gemini's published default model, OpenAI direct Images API standard token rates, and custom models without a reliable estimate. Run #739 is queued for the corrected head.


Run #739 passed checks, migrations and PostgreSQL queue smoke tests; 212 of 213 tests passed. The remaining failure was a test-string mismatch: the UI says "$0.50 per 1M text/image input tokens", while the test expected a shorter phrase. The assertion has been corrected; run #740 must verify the new head.


## Local acceptance and deployment setup — 6 December 2026

The current branch has a successful CI run (#747: 215 tests, Django checks, migrations and PostgreSQL queue smoke). To verify in the local Windows checkout:

1. Confirm the intended branch and working tree before pulling: git status --short --branch.
2. Pull the feature branch with git pull --ff-only origin feature/content-engine-phase-3.
3. Apply migrations and checks: python manage.py migrate; python manage.py check; python manage.py test.
4. Start the Huey worker in a separate terminal with python manage.py run_huey so queued text and image jobs are consumed.
5. Configure GEMINI_API_KEY and/or OPENAI_API_KEY in the local environment. Image model defaults are GEMINI_IMAGE_MODEL=gemini-3.1-flash-image and OPENAI_IMAGE_MODEL=gpt-image-2.6-flare; .env.example now documents them.
6. Test one selected slide first. Image generation calls paid provider APIs. Compare the provider-specific pricing note in the UI before submitting more slides.
7. For Vercel, configure CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET. The visual endpoints intentionally reject generation/uploads when Vercel is detected without durable Cloudinary storage.
8. Complete the browser acceptance checklist: light/dark mode, desktop/mobile, loading and job status, text re-composition after edits, stale-image invalidation after AI carousel rebuild, per-slide regeneration, replacement, removal, and ZIP export.

Do not paste API secrets into chat or commit them. Real provider tests and production Huey/Cloudinary checks remain pending until the user's environment is configured.


Final current-head CI: run #754 passed 215 tests, Django checks, migration consistency/application and PostgreSQL queue smoke checks on commit 9d6ff1f0a5a3814e7fc4adb0011f71d25854ce1a. Real provider calls, local Windows checks, browser acceptance and production worker/storage verification remain pending.


Final documentation-head CI run #759 passed 215 tests in 36.181 seconds, Django system checks, migration consistency/application and PostgreSQL least-privilege queue smoke checks on commit 6d8264b4f4d6c03c64b12bbf7d66f0fdb2d45a0e. Real provider calls, local Windows tests, browser acceptance and production Huey/Cloudinary verification remain outstanding.

## 17. Local Windows verification and generation/authentication follow-up — 6 December 2026

The user ran the following checks from the Windows development checkout after pulling the latest Phase 3 branch:

- python manage.py migrate: applied content.0004_carousel_visual_assets successfully.
- python manage.py check: no issues.
- python manage.py makemigrations --check --dry-run: no changes detected.
- python manage.py test --verbosity 2: 215 tests passed in 611.550 seconds.

This confirms migration consistency and automated application behavior on that checkout. It does not prove live provider calls or a running background worker.

### Generation runtime
Both initial text generation and carousel visual generation are queued through the shared Huey instance. The worker entry point already present in this repository is python manage.py run_research_worker; it consumes the shared queue and loads Content tasks through ContentConfig.ready(). The web server alone is insufficient. See content-generation-jobs.md for exact Windows commands and the single-terminal run_local option.

The remaining runtime check is to start the worker, submit one text-generation request, then submit one single-slide visual-generation request using configured provider credentials. Record the job state transitions and worker/provider logs without exposing secrets.

### Authentication continuity
The creation, visual-generation and polling views already use Django's authenticated-session checks. The status polling scripts explicitly send same-origin credentials, and draft/job lookups remain owner-scoped. Do not weaken these checks. Browser acceptance must verify that a user who is already signed in can navigate from the workspace to Create Content, submit generation, open an owned draft, queue visuals and poll job status without another login prompt. If a redirect to login occurs, capture the request URL/status and confirm whether the session cookie is sent; never copy cookie or CSRF values into a report.

### Current status
- Automated local tests: passed (215/215).
- Migration/system checks: passed.
- Live text provider call: not yet verified.
- Live image provider call: not yet verified.
- Background worker execution on the user's machine: not yet verified.
- Browser authentication continuity: not yet verified.


## Current Phase 3 status — 6 December 2026

**Active branch:** `feature/content-engine-phase-3`  
**PR:** [#4 — open, unmerged](https://github.com/aalphablackk/social-setup/pull/4)  
**Latest code head at verification:** `a8edc9d871552416aeb762cf8dfc7ebf6ff6298b`

### Latest local verification reported by the user
- Focused visual tests: **35/35 passed**.
- Full Django suite: **228/228 passed**.
- Django system check: clean.
- Migration consistency check: no changes detected.
- The user has since confirmed that generation is working in the application.

The automated results and owner-reported runtime confirmation are separate evidence. The latter does not automatically verify every browser, security, provider-attribution or production deployment acceptance item.

### Next work, in priority order
1. Complete the remaining desktop/mobile browser walkthrough and confirm loading/status, editor, visual refresh, per-slide actions, previews and exports.
2. Verify idle-session continuity, explicit logout, anonymous behavior and cross-user authorization.
3. Verify provider/model attribution and failure handling using the configured real providers.
4. Verify production Huey worker consumption and durable Cloudinary media storage.
5. Review fresh real-provider content against the quality scenarios and resolve any concrete defects.

### Out of Phase 3 scope
Social publishing, scheduling, analytics, connected social accounts and rendered video/voice remain later-phase work. Do not expand Phase 3 into these areas without an explicit scope decision.

Continue on the existing feature branch. Do not switch to or merge into main/master without explicit approval.


## 18. Current handover update — 8 December 2026

**Branch:** `feature/content-engine-phase-3`  
**Handover baseline before this update:** `7332102f2758b5a6a1f1df5ec4d9e7f8fde63437`  
**PR #4:** remains open, draft and unmerged. Do not merge or change its base without explicit approval.

### New consolidated status document

Read [Phase 3 Implementation Status](PHASE_3_IMPLEMENTATION_STATUS.md) first for the current feature-by-feature status and owner checklist. This handover remains the operational guide; the status document is the concise implementation/acceptance snapshot. The chronological record remains in [WORKLOG.md](WORKLOG.md).

### Implemented scope recorded at the current baseline

- Multi-profile/brand context foundations, with owner and active-brand validation.
- Research-source isolation: a draft's selected brand must match its research session's brand; independent content must use independent research. Saved research-source links validate owner, completed session and exact brand context on ordinary model saves.
- Per-post engagement and monetization strategy metadata, including audience stage, intended interaction, meaningful conversation prompt, monetization fit, conversion destination, offer reference and success metric.
- Saved-draft strategy summary and editable controls with server-side validation.
- Initial AI usage-attribution foundations for text and image events, including usage kind, image request count and deletion-safe user/brand/draft/job snapshots. Successful image-provider calls are recorded separately from local composition and uploads. Unknown image cost remains null; this is not a billing or quota system.
- Regression tests for profile isolation, strategy persistence/validation and usage attribution are present in the branch.

These are implementation facts, not a declaration that the full Phase 3 acceptance process is complete. In particular, synchronous regeneration/angle-rebuild attribution, retry/idempotency and reconciliation still require review or explicit deferral.

### CI status and known blockers

The latest implementation commit with reported test results is `9179b846f471941f475d6b20b46a8b52535195d9`. Both its push and pull-request workflow runs failed in the Django test job:

- Push run #862: https://github.com/aalphablackk/social-setup/actions/runs/48042310770
- Pull-request run #862: https://github.com/aalphablackk/social-setup/actions/runs/48042322558
- Each Django job ran 249 tests and reported 1 failure plus 2 errors.
- The PostgreSQL queue smoke job passed in both runs.
- Reported blockers: undefined `usage_context` in both Gemini and OpenAI image adapter paths, and a saved-draft detail assertion that expected an escaped ampersand while the rendered heading contains a literal ampersand.

The subsequent commit `7332102f2758b5a6a1f1df5ec4d9e7f8fde63437` consolidated documentation only. It does not fix those application-code failures. CI for the documentation-only head has not been confirmed here. **Do not describe the current branch as green.** Re-run the workflows after the code fixes and record the exact passing head and run URLs.

### Owner's next local verification

The owner has pulled `7332102` successfully and reported a clean working tree on `feature/content-engine-phase-3`. After the CI blockers are fixed and the next verified code commit is pulled, run from the Windows checkout:

```cmd
git status --short --branch
git pull --ff-only origin feature/content-engine-phase-3
python manage.py migrate
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
```

Then complete the browser/runtime checks in [PHASE_3_IMPLEMENTATION_STATUS.md](PHASE_3_IMPLEMENTATION_STATUS.md) and [phase-3-acceptance-checklist.md](phase-3-acceptance-checklist.md), including brand isolation, saved strategy edits, authentication continuity, queued text/image jobs, real-provider behavior, usage attribution, desktop/mobile and light/dark themes.

### Scope and merge gate

Social OAuth/account connection, publishing/scheduling, analytics ingestion, automatic replies, customer billing and quota enforcement are not claimed as delivered by this Phase 3 slice. Keep monetization recommendations distinct from actual platform eligibility, connected accounts, published posts, analytics and attributable revenue.

Merge remains blocked until application failures are corrected, CI passes on the exact latest head, local migration/system/full-suite checks pass, owner browser/runtime acceptance is recorded, and the user explicitly approves merge. Continue only on `feature/content-engine-phase-3`; do not switch to or modify `main`/`master`.

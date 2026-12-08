# Phase 3 implementation status and owner verification

**Updated:** 8 December 2026  
**Branch:** `feature/content-engine-phase-3`  
**Recorded branch head at time of writing:** `9179b846f471941f475d6b20b46a8b52535195d9`  
**Status:** Implementation in progress; not approved for merge or Phase 3 sign-off.

This document consolidates what has been implemented, what CI currently proves, the failures that still need correction, and the checks required from the product owner.

## 1. Implemented work

### Brand/profile context isolation
- Reuses the existing Brand model for multiple personal, creator, business, freelancer/agency and other brand contexts.
- Research findings are constrained to the same owner, completed research session and exact brand context as the draft. Independent drafts cannot consume branded research and vice versa.
- Model save validation prevents ordinary saves from linking a draft to another profile's research. Bulk operations/raw SQL bypass model validation and are not supported for this relationship.
- Regression coverage was added for matching and mismatching brand contexts.

### Engagement and monetization strategy
Generated content packages carry strategy metadata for:
- Audience stage.
- Primary engagement action.
- A post-specific conversation prompt.
- Monetization fit.
- Conversion destination and note.
- User-supplied offer reference.
- Success metric.

The strategy is not a mandate to sell. Educational, trust-building and community posts may have no direct monetization goal. Prompt guidance prohibits empty engagement bait. Generation instructions prohibit inventing prices, offers, discounts, affiliate links, sponsorships, testimonials, revenue, customer outcomes or platform monetization eligibility.

The saved-draft detail view displays the strategy and its no-guarantees disclaimer. The edit page exposes the strategy fields. Server-side validation checks supported enum values and text lengths.

### AI usage attribution foundation
- AI usage records now distinguish text from image operations.
- Snapshot fields capture user, brand, draft and generation-job identifiers without requiring those related records to remain in the database.
- Queued content generation passes user/brand/job context to text usage recording.
- Carousel visual generation passes user/brand/draft/visual-job context to image provider adapters.
- Successful image-provider requests are intended to record one image event per provider request. Local composition, text placement, image replacement and export are not provider image requests.
- Image cost remains unknown/null unless verified provider billing data is available. Existing text cost remains an estimate only where configured model pricing and token data are sufficient.
- Usage recording is best-effort and must not turn a successful generation into a failed user operation.

**Important limitation:** this is not a complete billing ledger. Retry/idempotency, recovery when usage persistence fails, synchronous regeneration and angle-rebuild coverage, and provider cost provenance still require review. Do not expose these records as customer invoices or use them for quotas yet.

## 2. Current automated verification

Latest recorded branch head: `9179b846f471941f475d6b20b46a8b52535195d9`.

GitHub Actions:
- Push CI: [run 48042310770](https://github.com/aalphablackk/social-setup/actions/runs/48042310770) — **failed**.
- Pull-request CI: [run 48042322558](https://github.com/aalphablackk/social-setup/actions/runs/48042322558) — **failed**.
- PostgreSQL queue smoke job passed in both runs.
- Main Django test job failed in both runs after running 249 tests.

Failures extracted from the test logs:
1. Gemini image adapter: `NameError: name 'usage_context' is not defined`.
2. OpenAI image adapter: same undefined `usage_context` name.
3. Saved-draft detail UI test expected the escaped text `Engagement &amp; growth plan`, while the rendered template contains the literal ampersand text. Align the assertion with actual intended rendering or escape the template content consistently.

The test summary was **249 tests, 1 failure and 2 errors**. Django system checks reported no issues in the CI test job, but that does not make the test suite green.

These are known blockers. Correct the provider method signatures so the optional context is defined (and remains optional for existing callers), correct the assertion/rendering mismatch, rerun the suite, and only then reassess CI. Do not mark Phase 3 complete while either workflow is red.

## 3. Owner verification checklist

After the CI failures have been fixed and a green commit is available, pull the feature branch and run the following from the project root in the active virtual environment:

```cmd
git pull --ff-only origin feature/content-engine-phase-3
git status --short --branch
python manage.py migrate
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
```

Then perform the browser/runtime walkthrough:

### A. Profile isolation
- [ ] Create or select two different Brand profiles under the same user.
- [ ] Generate a draft for Brand A and another for Brand B.
- [ ] Confirm Brand A research sources are not offered to or used by Brand B.
- [ ] Confirm an independent/no-brand draft uses only independent research.
- [ ] Confirm the selected brand voice, audience and knowledge are reflected in each output.

### B. Engagement and monetization
- [ ] Generate one educational/trust post and confirm it can choose no monetization.
- [ ] Generate a post for a brand with a real user-supplied offer and verify the offer reference is accurate.
- [ ] Confirm the conversation prompt is specific to the actual post, not generic engagement bait.
- [ ] Edit the strategy, save, reopen and verify persistence.
- [ ] Try an unsupported strategy value through a crafted POST and confirm it is rejected without mutating the saved strategy.
- [ ] Confirm no invented prices, discounts, testimonials, revenue, affiliate URLs or platform eligibility claims.

### C. Content and visual generation
- [ ] Generate text using each configured provider that is available to the account.
- [ ] Queue a carousel visual job and confirm status transitions to a terminal state.
- [ ] Verify selected slides, generated assets, full-size preview and downloads.
- [ ] Edit slide text and confirm local recomposition does not trigger another image-provider request.
- [ ] Test one-slide failure in a multi-slide job and confirm successful slides remain usable and the failed slide is clearly reported.
- [ ] Verify ZIP export contains the expected completed assets.

### D. Usage attribution
- [ ] Inspect usage records for a queued text-generation job and verify owner, brand and job snapshots.
- [ ] Inspect each successful image-provider request and verify one image usage record per request, including draft and visual-job snapshots.
- [ ] Confirm image cost is null/unknown when no verified provider billing amount exists.
- [ ] Confirm local recomposition, uploads, replacements and exports do not create image-provider usage events.
- [ ] Exercise retries and partial failures; verify every real provider request is represented and no duplicate record is created for a single request.
- [ ] Confirm usage-record persistence errors are observable without breaking successful content generation.

### E. Security, operations and UX
- [ ] Test anonymous access and cross-user access to drafts, jobs, assets and downloads.
- [ ] Test idle session, logout and expired-session behavior.
- [ ] Test desktop/mobile layouts, light/dark themes, loading feedback and error recovery.
- [ ] Confirm production Huey workers and durable media storage are configured and functioning.

## 4. Out of scope for Phase 3

Unless the agreed product scope changes, these should be delivered in later phases:
- Official social account OAuth connections and token lifecycle.
- Direct publishing and scheduling to social platforms.
- Platform analytics ingestion and attribution.
- Video/voice generation.
- Customer billing, subscriptions, quotas and entitlement enforcement.

The strategy contract may recommend a conversion destination, but it does not mean that a social account is connected, a post is published, analytics are available, or platform monetization eligibility is verified.

## 5. Merge gate

Do not merge PR #4 until:
- [ ] Both push and pull-request CI are green on the exact latest branch head.
- [ ] The full Django suite and migration checks pass.
- [ ] Owner browser/runtime checklist is completed.
- [ ] Usage attribution gaps and failure behavior are either resolved or explicitly accepted as deferred, with no customer billing claims.
- [ ] Documentation and handover are reviewed.
- [ ] The product owner explicitly approves the merge.

Keep all work on `feature/content-engine-phase-3`. Do not switch to or modify `main`/`master` as part of this work.

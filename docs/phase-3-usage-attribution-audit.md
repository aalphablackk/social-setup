# Phase 3 — AI usage attribution audit

**Branch:** `feature/content-engine-phase-3`  
**Audited head:** `61c29fc4fde306186168ca361ad576a8ba1e558f`  
**Scope:** Text-provider usage, image-provider calls, background jobs, and the data needed for per-user/per-profile cost visibility.

## Executive finding

Workbeam records some provider-reported text token usage, but it does not yet have a complete, attributable AI usage ledger. Do not present the current records as a user's complete spend, do not infer image costs from token counts, and do not enforce paid quotas against this incomplete data.

## Current implementation

### Text generation and research

- `ai_providers.services._record_usage()` creates an `AIUsageRecord` after a successful text response when the provider returns usage metadata.
- The record includes provider, model, task type, input/cached/output/total tokens, an optional estimated USD cost, and an optional `ResearchRun`.
- Cost is only estimated when the configured model matches the configured primary model, all required token counts and rates are available, and cached-token pricing is known. Otherwise cost remains null. This is the correct conservative behavior.
- The record has no direct owner, brand, content draft, content-generation job, or visual-job foreign key.
- Research analysis invokes the same provider service with a `research_run`, so research usage can sometimes be associated indirectly through the run/session. That does not solve direct attribution for content generation.

### Content generation

- `ContentGenerationJob` already stores the owner, selected provider/model, request payload, status and resulting draft.
- `execute_content_generation()` calls `generate_content_package()`, but the provider usage call does not receive the job or the owner/brand/draft context.
- Synchronous content operations also call the same generation service without a durable job record. Attribution must support both synchronous and queued calls.
- The resulting `ContentDraft` stores owner and optional brand, but these identifiers are not copied into the usage record.

### Image generation

- `CarouselVisualJob` stores owner, draft, provider/model, selected slides and job status.
- `execute_carousel_visual_job()` generates one image per selected slide through `generate_composed_slide()`.
- `GeminiImageProvider.generate_image()` and `OpenAIImageProvider.generate_image()` return decoded image bytes only. They do not currently persist image-generation usage or cost.
- Each selected slide is a distinct billable provider request. A job-level count alone is insufficient to diagnose partial failures or retries; usage should be recorded per successful provider request and linked to the visual job, draft, owner and brand.
- Local recomposition, typography changes, image upload/replacement and export do not call the image provider and must not be counted as generated-image usage.

## Gaps and risks

1. Current text usage records cannot be reliably grouped by user or brand.
2. Image provider requests are absent from the usage ledger.
3. Retries can produce multiple successful provider requests for one logical job; the ledger needs request-level records and idempotency semantics rather than assuming one job equals one charge.
4. Provider-reported usage, configured-price estimates, and unknown cost must remain distinct. Unknown is not zero.
5. A failed usage-ledger write must not fail a successful generation request, but it must be observable and recoverable; silent exception-only logging is not a durable reconciliation strategy.
6. A job may be deleted or its draft/brand later removed. Historical billing records should preserve the necessary attribution snapshot or use deletion-safe nullable relations plus immutable identifiers.
7. No subscription entitlement, quota, or customer-facing spend display should be based on the incomplete ledger.

## Recommended data contract before migration

Use a request-level usage event with:

- **Identity:** event UUID/idempotency key, provider, exact model, operation/task, usage kind (`text` or `image`), creation time, success state.
- **Attribution:** nullable user, brand, content draft, research run, content-generation job and carousel-visual job relations where applicable; retain immutable owner/brand/job identifiers or safe snapshots for historical reporting.
- **Text measurements:** provider-reported input, cached-input, output and total tokens, each nullable.
- **Image measurements:** successful image count (normally one per provider request), returned dimensions/quality when available, and provider-reported billing metadata only where the API exposes it.
- **Cost:** nullable estimated cost, currency, pricing source/version and calculation timestamp. Never infer missing usage or pricing.
- **Reliability:** unique provider-request/idempotency identifier when available, recording status, and a reconciliation path for provider success followed by local persistence failure.

The data model may be one unified ledger or separate text/image event tables. Choose after reviewing the actual provider response contracts and migration/reporting needs; do not force image billing into token columns.

## Implementation sequence

1. Add attribution context propagation from synchronous content generation, queued content generation, research analysis and image jobs.
2. Capture one event per successful provider request, including each generated slide.
3. Add tests for attribution, null/unknown pricing, cached tokens, partial visual jobs, retries and logging failures.
4. Add an admin/reconciliation view before exposing customer-facing cost totals.
5. Only then design plan entitlements and fair-use limits.

## Explicit non-goals in this audit

- No schema migration or quota enforcement.
- No subscription/payment integration.
- No OAuth, social publishing or platform analytics.
- No claim that current records represent total customer spend.

## Validation status

This is a source-code architecture audit. No runtime behavior was changed. The existing local test and CI results for the audited head remain the relevant verification baseline; this documentation-only change requires its own CI run.

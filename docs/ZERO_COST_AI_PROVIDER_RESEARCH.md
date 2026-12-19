# Zero-Cost AI Provider and Research Alternatives

**Status:** Implementation in progress; CI and quality benchmark pending  
**Branch:** `fix/ai-provider-admin-configuration`  
**Base branch:** `feature/zero-cost-ai-provider-research`

## Objective

Reduce Workbeam's operating cost for personal use without weakening the existing content-generation workflow or removing providers that already work. Keep Gemini and OpenAI selectable. Add alternative providers and research sources through the existing abstractions. Do not introduce paid fallback behavior.

This phase excludes any broad redesign or rewrite.

## Existing implementation inspected

The base branch already contains:

- `AIProviderPreference` with account defaults and per-operation overrides.
- `ai_providers.factory` for resolving text and image providers.
- Gemini and OpenAI text adapters.
- Gemini and OpenAI image adapters.
- `AIUsageRecord` for text token usage and image request counts.
- A Tavily-backed `WebResearchService`.
- A carousel visual pipeline that requests one image per slide and composes typography locally.

Important gaps:

- Provider choices and model resolution are currently limited to Gemini and OpenAI.
- Image requests are recorded with unknown cost; the usage ledger cannot currently demonstrate that image generation is free.
- Tavily is a separate paid research dependency and is not made free by changing the text model.
- A local inference endpoint is not automatically reachable from the hosted Workbeam deployment or a phone.

## Device and deployment strategy

Workbeam must remain usable from both desktop and mobile browsers.

1. **Hosted access is the default.** A phone can use the same deployed Workbeam backend and the same account-level provider preferences.
2. **Ollama is local-only and conditional.** Show it only when Workbeam positively detects a reachable local Ollama endpoint with at least one usable model. Hide it otherwise. A remote connection is permitted only when the user explicitly configures a secure authenticated bridge; it must never be presented as a hosted provider.
3. **Do not point the hosted production backend at `localhost`.** In production, localhost refers to the serverless instance, not the user's computer.
4. **No public unauthenticated tunnel.** Any remote bridge to a user's computer must use authentication, TLS, narrow endpoint permissions, rate limits, and explicit user opt-in.
5. **Mobile fallback.** When the user's computer/local runtime is offline, Workbeam should continue using a selected hosted provider. It must not silently switch to a paid provider.

## Provider candidates

### Text generation

| Candidate | Intended role | Conditions |
|---|---|---|
| Existing Gemini | Keep as selectable provider | Verify the selected model and account's actual free-tier eligibility; do not assume every Gemini model is free. |
| Existing OpenAI | Keep as selectable provider | Explicitly paid unless the account has a separately verified credit/grant; never classify as free by default. |
| Groq | Optional hosted alternative | Enforce model-specific free-tier quotas; never upgrade or use paid billing. |
| OpenRouter free models | Optional hosted alternative | Pin only models explicitly identified as free; enforce the current free-tier request limit; never buy credits or route to paid model IDs. |
| Ollama | Local-only alternative, shown only when detected | No per-token API charge, but uses the user's hardware/electricity. Hide it when no local endpoint and usable model are reachable. Never let the hosted backend mistake its own `localhost` for the user's machine. |
| FreeLLMAPI | **Selectable text-generation provider** alongside Gemini, OpenAI, Groq and OpenRouter | Implement it as a first-class adapter through its OpenAI-compatible API. It must be selectable as the account default and as a per-operation override using the existing provider-preference system. It is a self-hosted router, not a magically unlimited hosted API: configure its base URL and credentials, verify the upstream provider pool, model availability, quotas, reliability and security, and show clear connection/availability status. The marketing claim of 7 billion free tokens / 600 models is not treated as a guaranteed entitlement. Do not silently fall back to paid providers when its upstream pool is exhausted or unavailable. |



### Automatic free-first routing policy

Workbeam should choose a provider automatically for normal text-generation operations, while retaining manual provider selection for users who want it.

**Routing principle:** use the best eligible provider that has a verified zero-cost route and remaining free capacity; when it is unavailable, rate-limited, unhealthy, or out of quota, try the next eligible free provider. Never route to a paid provider as an automatic fallback.

The router must not assume that a provider is free merely because its name appears in this document. Eligibility is evaluated at runtime from the configured endpoint, selected model, account/free-tier status where available, quota/rate-limit response, and explicit model allowlists.

Initial candidate priority (subject to live eligibility and model-quality checks):

1. **Ollama** — first when a local endpoint is detected, a usable model is installed, and it passes the task's capability/quality requirements. No inference API charge; local hardware and electricity still apply. Hide it when unavailable.
2. **FreeLLMAPI** — next when its configured self-hosted gateway is reachable and its selected upstream/model is verified as free with remaining capacity. The gateway itself does not guarantee free upstream inference.
3. **Groq free-tier models** — use only explicitly eligible free models within current limits.
4. **OpenRouter free models** — use only pinned/allowlisted free model IDs and only while the account's free request allowance remains.
5. **Gemini free-tier models** — use only models and accounts whose current free eligibility is verified. Existing Gemini selection remains available manually as well.

This is an initial routing preference, not a claim that these providers always have free capacity. If runtime checks show a higher-ranked provider is unavailable or not actually free, skip it and try the next eligible provider. The router should also consider task capability, output quality, latency, and context limits; it must not choose a technically free model that cannot perform the requested operation adequately.

**Failure handling:**
- Retry only transient failures, with bounded attempts and backoff; do not loop endlessly.
- Treat quota/rate-limit responses as provider unavailable for the relevant cooldown window.
- Record the selected provider/model, attempted fallbacks, reason for each skip/failure, usage, and quota evidence.
- Do not send the same sensitive prompt to additional providers unless the user has enabled cross-provider fallback and the provider privacy settings permit it.
- Never auto-select OpenAI or any other paid model in free-first mode. If every eligible free provider fails, stop and explain that no free provider is currently available. The user can explicitly choose a paid provider for that operation if desired.
- Manual provider overrides remain respected, but free-only mode must reject paid model IDs even when manually configured.

**Research-specific rule:** Agent Reach is the default evidence-collection layer for every research job. It should search the relevant available channels and return sourced evidence. The AI model is only needed for tasks such as summarising, deduplicating, comparing, and synthesising collected evidence; those tasks use the same free-first router. OpenAI is not required by default for research and must never be invoked automatically for research. OpenAI remains available for explicit manual selection in other operations (or explicit user override where policy permits), but is excluded from the automatic free-first chain.

### Image generation — guarded free-first provider rollout

Image generation is a separate modality and must be costed separately from text.

- Keep existing Gemini/OpenAI image providers available, but do not label them free.
- Keep Gemini and OpenAI image generation available for explicit manual selection; neither is part of automatic free routing.
- Add Cloudflare Workers AI `@cf/black-forest-labs/flux-1-schnell` as the first hosted free candidate, gated by explicit Workers Free account confirmation, credentials, and a conservative daily Neuron cap.
- Add Pollinations only through its classic no-key image endpoint. Do not use the newer key/credit-based API for the free route.
- Add Stable Horde as a community-powered last hosted fallback, with bounded queue polling and a privacy warning.
- Keep ComfyUI as the planned local image engine, but do not point a Vercel backend at `localhost` or expose an unauthenticated PC tunnel. A secure bridge is a separate implementation requirement.
- Never enable automatic paid upgrade, prepaid credits, or pay-as-you-go fallback.
- Record actual provider/model, output dimensions, image count, and known quota consumption. Keep monetary cost unknown where it is not reliably available.

**Acceptance requirement:** No image provider is described or configured as zero-cost until the account/model/quota gates above pass. In addition, the candidate must meet or exceed the current accepted Gemini/OpenAI image quality in a representative side-by-side benchmark covering composition, realism/style, brand consistency, text-safe space, 1080x1350 output, reliability and latency. If it fails either gate, keep it hidden and preserve the existing image workflow; never trade away the quality the user is already receiving merely to advertise a free provider.


### Additional free image-generation candidates

The local and hosted options must be evaluated separately. A local model has no per-image API fee, but it still consumes the user's hardware, electricity, disk space, and time.

| Candidate | Type | Why evaluate it | Constraints / decision |
|---|---|---|---|
| **ComfyUI + FLUX.1 schnell** | Local | Strong open-weight image-generation candidate; FLUX.1 schnell is Apache 2.0 and designed for 1–4 inference steps. ComfyUI supports local workflows and API execution. | The model is 12B parameters; full precision is demanding. Evaluate quantized variants and actual GPU VRAM before selecting. Best quality candidate to benchmark, not an assumed fit for every PC. |
| **ComfyUI + SDXL / SDXL Turbo** | Local | More established, flexible workflows; SDXL Turbo is explicitly included in Stability AI's Community License. Potentially more practical on modest GPUs than full FLUX. | Quality may be below the existing Gemini/OpenAI baseline for some photorealistic/brand-art tasks. Benchmark at the exact 4:5 output size. Check the model-specific license and derivative restrictions. |
| **ComfyUI + Stable Diffusion 3.5** | Local | Stability AI's current Community License lists the SD3.5 suite and allows individuals/small organisations under the stated USD $1M annual-revenue threshold to self-host. | Higher hardware demand varies by model/variant; verify the exact checkpoint, license and VRAM needs before choosing. |
| **Pollinations classic image API** | Hosted no-key fallback | Classic `image.pollinations.ai/prompt/{prompt}` endpoint is available without an account or API key and uses the `sana` model. | Shared per-IP rate limit is approximately one image every 45 seconds; output is scaled within a 768×768 area. Do not confuse it with the newer credit-based API. |
| **Stable Horde** | Hosted community fallback | Free volunteer GPU network with asynchronous API access. | Queue time and worker/model availability vary. Anonymous access is low priority; avoid confidential prompts and assets. |
| **Cloudflare Workers AI FLUX.1 schnell** | Hosted primary free candidate | Official pricing lists 10,000 Neurons/day on Workers Free; current model pricing is 4.80 Neurons per 512×512 tile plus 9.60 Neurons per step. | The model accepts prompt and steps, not caller-selected width/height. Its free allocation is shared with other Workers AI usage. Keep a conservative app cap and ensure the account remains on Workers Free.

**Local installation approach:** Use the official ComfyUI Desktop application on Windows as the preferred first evaluation path. ComfyUI also documents portable and CPU-only options, but CPU-only generation should be treated as a compatibility fallback, not a practical high-volume workflow. Current ComfyUI documentation supports multiple GPU vendors and describes low-VRAM/offloading techniques; actual speed and usable resolution still depend on the specific hardware and workflow.

**Model/licensing notes:**
- FLUX.1 schnell is published under Apache 2.0, including commercial use, subject to the license terms and model card.
- Stability AI's current Community License covers SDXL Turbo and the SD3.5 suite, with free self-hosting for individuals and organisations below the stated USD $1M annual-revenue threshold. Check exact model and derivative terms.
- Stable Horde is community/volunteer compute, not local inference; requests are assigned to volunteer workers and queue times vary with capacity and priority.
- NVIDIA's free NIM developer access is for prototyping, research, development and experimentation; do not assume it is a production free tier.

**Recommendation:** Use Cloudflare as the first automatic hosted free candidate and Pollinations as the slower fallback. Stable Horde is available for manual selection, and joins automatic fallback only after an explicit privacy opt-in. Keep Gemini/OpenAI manually selectable. Benchmark all new providers against the current accepted output before enabling them by default. ComfyUI remains the local path, pending a secure bridge and hardware verification.

## Research and social discovery

### Agent Reach — default research capability

Agent Reach is a local CLI/tool collection, not a hosted Workbeam API. **It should participate by default in every Workbeam research run**, not appear as an optional provider that users must remember to enable. The research orchestrator should invoke the Agent Reach worker for each research job, use all currently healthy and relevant channels, and include its returned evidence in the unified results. Its documentation describes a read-only research capability and separates channels into default, optional, and experimental states. Some sources need login sessions; X and Instagram are experimental and may break as platforms change.

Integration requirements:

1. Run Agent Reach in a dedicated research worker, not inside a Vercel request.
2. Invoke it automatically for every research run. Select relevant channels based on the research topic and source availability; do not run irrelevant channels just to inflate the source count.
3. Start with sources that work without account cookies (web, GitHub, YouTube metadata/transcripts where available, and other verified default sources).
3. Treat LinkedIn, Reddit, X, Instagram, Facebook, and other authenticated sources as opt-in connectors with channel health checks and explicit session setup.
4. Never ask users to paste browser cookies into Workbeam chat or store raw cookies in normal research records.
5. Normalize collected results into the existing research evidence format: title, URL, source platform, author if available, publication time, excerpt/content, retrieval time, and provenance.
6. Keep Tavily available as a separate fallback/source adapter during migration, but Agent Reach must be attempted on every research job. If its worker is unavailable or a channel fails, report the unavailable channel and continue with other healthy sources; do not silently imply Agent Reach covered it.
7. Respect site terms, robots/access restrictions, rate limits, and account risk. Agent Reach is read-only; do not add publishing, liking, messaging, or other account actions.

A local Agent Reach worker will not be reachable by a mobile user when the computer is offline. Since Workbeam must work from both phone and computer, the preferred deployment is a continuously reachable, secured research worker/connector. A personal-computer worker may be used only when explicitly configured and online; mobile research must still work through the hosted worker. Agent Reach is open source, but source access is not universally free or guaranteed: authenticated channels need user-authorized sessions, experimental channels may fail, and infrastructure/proxy costs must be disclosed.

## Development tools (not Workbeam runtime providers)

These tools improve the engineering workflow. They should not be added as production dependencies to the Django application.

- **Ponytail:** evaluate as a Claude Code/Codex coding-agent plugin to reduce unnecessary reads and overbuilt implementations. Treat claimed savings as hypotheses; benchmark on our actual tasks and do not sacrifice security, tests, accessibility, or correctness.
- **NVIDIA SkillSpector:** use static scanning (`--no-llm`) to inspect third-party skills/plugins before installation. It does not execute the scanned skill and can still query OSV.dev with dependency coordinates. It is a defence-in-depth scanner, not a sandbox.
- Keep developer-tool evaluation separate from runtime image providers. No unrelated generation modalities are included in this implementation.

## Implementation plan

### Phase 1 — provider cost visibility and safety

- [ ] Inventory every text, image, embedding, and research API call in the current branch.
- [ ] Show per-provider, per-model, per-operation usage and cost/quota status.
- [ ] Add a free-first automatic router with a runtime-verified eligibility list, ordered candidate preferences, health checks, quota/rate-limit cooldowns, bounded retries, and task capability/quality checks.
- [ ] Add a free-only selection policy and reject paid model identifiers in that mode.
- [ ] Make provider availability, selected fallback, and quota exhaustion explicit in the UI and usage ledger.
- [ ] Ensure failed/limited free calls never silently fall back to paid providers; stop with a clear message when no eligible free provider remains.
- [ ] Keep OpenAI out of automatic free-first routing and research defaults; retain it for explicit manual selection.
- [ ] Add tests for provider ordering, runtime free eligibility, paid-provider blocking, free model allowlists, quota exhaustion, cooldowns, bounded retries, privacy constraints, and no silent paid fallback.

### Phase 2 — text alternatives

- [x] Add Groq adapter using the existing provider interface; live free-tier eligibility and model access still require account verification.
- [x] Add OpenRouter adapter using the existing provider interface and usage metadata. A free-model allowlist and automatic free-first routing remain separate, unfinished work.
- [ ] Add Ollama adapter with runtime discovery; display it only when a local endpoint and usable model are reachable, otherwise omit it from provider choices.
- [ ] Implement FreeLLMAPI as a selectable first-class text provider through its OpenAI-compatible endpoint; support account default and per-operation overrides, configurable endpoint/credentials, connection validation, model discovery or explicit model configuration, usage/error reporting, and no paid fallback.
- [ ] Extend provider settings/preferences without removing Gemini or OpenAI.
- [ ] Add per-operation provider/model benchmarking using the same prompts and brand context.
- [ ] Add the free-first router to all supported text operations, with explicit operation-level capability and quality thresholds.

### Phase 3 — image alternatives

- [ ] Verify Cloudflare FLUX.1 Schnell free-plan eligibility and no-card/account requirements.
- [ ] Establish a reference benchmark from the current Gemini/OpenAI image outputs, then measure Neuron usage, visual quality, composition, brand consistency, text-safe space, output dimensions and latency for Workbeam's 1080x1350 carousel artwork.
- [ ] Do not expose a new image provider unless blind/side-by-side evaluation shows it meets or exceeds the current accepted output quality across a representative test set. If it does not, keep it hidden; never downgrade existing output quality just to claim a free option.
- [x] Add the Cloudflare adapter behind a Workers Free confirmation, daily quota guard and per-provider quality-approval gate. It remains hidden until the quality benchmark passes.
- [ ] Evaluate ComfyUI as the local image-generation runtime, with FLUX.1 schnell, SDXL Turbo and SD3.5 as candidate models; select only after detecting the actual GPU/VRAM and benchmarking quality, speed and memory use.
- [x] Add Pollinations classic and Stable Horde hosted adapters behind explicit opt-in and quality-approval gates.
- [x] Add Cloudflare Neuron accounting, a conservative daily cap and focused adapter tests; CI and live quota verification remain pending.
- [x] Keep existing Gemini/OpenAI image providers selectable.
- [ ] Add a user-facing quota status display and verify the actual account's remaining Workers AI allocation.

### Phase 4 — research alternatives

- [ ] Build the Agent Reach worker as a default part of every research run, not an optional user-selected connector.
- [ ] Begin with public/default channels and explicit per-channel health checks; include all relevant healthy channel evidence in the unified research result.
- [ ] Add authenticated/experimental social channels only after security and terms review.
- [ ] Normalize evidence into existing research models without changing the research UX.
- [ ] Compare against Tavily for source coverage, freshness, provenance, and reliability; Agent Reach remains the default collection layer, with Tavily retained only as a separately configured source fallback while required coverage is validated.
- [ ] Route research synthesis/summarisation through the free-first text router; do not invoke OpenAI automatically for research.

### Phase 5 — development workflow safeguards

- [ ] Trial Ponytail in the coding-agent environment and benchmark token/time/correctness.
- [ ] Add SkillSpector static scans for new third-party skills/plugins.
- [ ] Keep these developer tools out of Workbeam runtime dependencies.

## Non-negotiable constraints

- Preserve the existing end-to-end generation workflow and UI.
- Preserve Gemini and OpenAI as optional providers.
- Make FreeLLMAPI a selectable text-generation provider, not merely an internal gateway or research-only candidate.
- Use a runtime-verified free-first provider chain for automatic text generation, falling through only to other eligible free options.
- Never automatically invoke OpenAI or another paid provider as a fallback; stop clearly when all free options are unavailable.
- Do not require OpenAI for research: Agent Reach collects evidence, and synthesis uses the free-first text router.
- Extend existing provider abstractions rather than replacing them.
- Ollama is shown only when local availability is positively detected; no dead or misleading local provider option.
- Agent Reach is attempted for every research run, with transparent per-channel availability and provenance.
- No mandatory local-only inference.
- No image-quality regression compared with the existing accepted Gemini/OpenAI output; free image alternatives stay hidden until they pass the benchmark.
- Local image generation must use a supported, detected hardware profile; CPU-only mode is compatibility-only unless performance tests prove it is usable.
- No payment card, billing activation, paid plan, paid model, prepaid credits, or pay-as-you-go requirement for a provider labelled free.
- No silent paid fallback.
- Work only on feature branches; do not modify `main` or `master`.
- Document every implementation change and its verification evidence.
- Do not claim implementation or tests are complete until run and recorded.

## References reviewed

- FreeLLMAPI: https://github.com/apollodb/FreeLLMAPI
- Ponytail: https://github.com/DietrichGebert/ponytail
- Agent Reach: https://github.com/Panniantong/Agent-Reach
- NVIDIA SkillSpector: https://github.com/NVIDIA/SkillSpector
- Lemo-Opuscar: https://github.com/lemomo-ai/lemo-opuscar
- Cloudflare Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- Cloudflare FLUX.1 Schnell: https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/


## Image-provider implementation status — December 2026

The implementation branch `feature/image-provider-expansion` adds three hosted image adapters behind the existing provider abstraction:

- **Cloudflare Workers AI / FLUX.1 schnell** — available only when the administrator enables it, account credentials are configured, and `CLOUDFLARE_WORKERS_FREE_ONLY=True` explicitly confirms the account is intended to remain on Workers Free. The adapter sends only the documented `prompt` and `steps` fields because this model does not accept caller-selected width/height. It reserves an estimated 96 Neurons per request (four 512×512 tiles plus eight steps) against a configurable daily cap that is clamped to 10,000 Neurons. The default application cap is 9,000 to leave headroom. Failed attempts remain reserved conservatively. This is an application-side guard, not a way to verify Cloudflare account billing status; the operator must not enable the provider on a Workers Paid account.
- **Pollinations classic image endpoint** — uses only `https://image.pollinations.ai/prompt/{prompt}`, without a key or the newer credit-based API. It is opt-in, uses the `sana` classic endpoint, and requests a 4:5 image within the documented 768×768 area. The shared per-IP rate limit (one image every 45 seconds) makes it a slow fallback, not a carousel primary for high-volume use. The classic route burns in a Pollinations wordmark, which may fail Workbeam's brand-quality gate.
- **Stable Horde** — uses its asynchronous public generation API and worker-selected model pool. It polls for a bounded period and records successful image usage. It is available for manual selection after the quality gate; automatic fallback is disabled unless `STABLE_HORDE_AUTO_FALLBACK_ENABLED=True` is explicitly configured. This is a community queue with variable latency and quality; confidential prompts, unreleased brand assets and private materials should not be sent to it.

The user-facing image preference is now independent of the text provider preference. **Automatic (free providers only)** tries Cloudflare, then Pollinations, and tries Stable Horde only after the explicit community-worker privacy opt-in. It records the actual provider/model that completed each slide and never falls back to Gemini/OpenAI. Gemini and OpenAI remain manually selectable as before. Provider adapters are opt-in and do not become available merely because their names appear in the UI.

The existing local ComfyUI path remains a separate follow-up: a Vercel-hosted backend cannot reach the user's PC through `localhost`. It must not be enabled until a secure, authenticated bridge or a same-machine deployment path is available. No unauthenticated tunnel or implicit remote PC access is introduced.

**Verification status:** provider adapters and focused tests have been added, but the branch still requires CI execution, Django migration checks, and real image-quality benchmarking against the existing Gemini/OpenAI baselines before any new provider is enabled in production. No image-quality equivalence is claimed yet.



## Text-provider adapter implementation status — December 2026

The branch `fix/ai-provider-admin-configuration` now adds Groq and OpenRouter as optional text-generation adapters through the existing `generate_text()` contract.

- Groq uses its OpenAI-compatible endpoint and a configurable model ID. Its default model is `openai/gpt-oss-120b`; the previously used Llama 3.3 70B model has been deprecated for developer/free-tier use.
- OpenRouter uses its OpenAI-compatible endpoint and configurable model ID, defaulting to `openai/gpt-oss-120b`.
- Both providers require an administrator enablement switch and a server-side API key. Their keys are not stored in database records or exposed to the browser.
- User defaults and per-operation overrides resolve through the existing provider preference model. The selected model is available through the existing model-snapshot function.
- Provider-reported prompt, completion and total tokens are recorded in the existing usage ledger. Monetary cost remains unknown unless verified rates are explicitly configured.
- The adapters retain Workbeam's existing prompt, JSON parsing, content-package validation, generation job persistence and UI status lifecycle. No alternate content-generation pipeline was introduced.

**Not yet implemented:** FreeLLMAPI, Ollama runtime discovery, a free-model allowlist, quota-aware automatic free-first routing, cross-provider fallback policy, and live account/model eligibility checks. Groq or OpenRouter must not be described as guaranteed free; eligibility and limits depend on the actual account, selected model and current provider terms.

**Validation status:** adapter and preference-resolution tests have been added, but the complete GitHub Actions suite and live API generation have not yet been verified. Keep the PR in draft until CI and the final integration checks pass.


## Branch verification and next steps — 2026-12-18

### Verified on `fix/ai-provider-admin-configuration` at `1e033168f7640d00d94e4fe6cf0a8a3dc98b48de`
- Local working tree was clean; local HEAD and `origin/fix/ai-provider-admin-configuration` pointed to the same commit.
- The owner ran the full Django suite against that checkout: **269 tests passed, 0 failures**, in 313.452 seconds.
- The test database applied `ai_providers.0009_add_groq_openrouter` successfully; Django reported no system-check issues.
- GitHub Actions workflow run #1014 for the PR commit completed successfully.
- PR #5 remains open, unmerged and draft. These checks do not constitute live Groq/OpenRouter API verification or production deployment verification.

### Implemented text-provider scope
- Groq and OpenRouter adapters are implemented through the existing OpenAI-compatible `generate_text()` contract.
- Both require administrator enablement and server-side credentials; user defaults and operation overrides are supported.
- Provider-reported token usage is recorded. Cost remains unknown unless verified pricing is explicitly configured.
- The current implementation does **not** implement a free-model allowlist, runtime free-tier eligibility checks, automatic free-first text routing, quota-aware fallback, Ollama discovery, or FreeLLMAPI.
- No guarantee of zero-cost use is made for Groq or OpenRouter. Provider pricing, model availability and account limits must be checked for the actual account and selected model.

### Cost-safety finding
- The current OpenRouter default is `openai/gpt-oss-120b`, not a free-only model route. The code accepts a configured model ID and does not enforce a free-only allowlist.
- Therefore, enabling OpenRouter is not equivalent to enabling a guaranteed-free provider.
- The current code has no automatic cross-provider fallback in these new adapters. Keep them disabled until the operator deliberately configures the account, model and cost policy.
- If a future free-only mode is implemented, it must reject paid model identifiers, use an explicit free-route allowlist, handle free-tier rate limits, and stop clearly when no eligible free route remains. It must never silently fall back to a paid model.

### Remaining work, in recommended order
1. Decide and implement the OpenRouter free-route policy (for example, whether to use the provider's free-model router or a maintained explicit model allowlist). Verify current provider semantics before changing defaults.
2. Add tests proving free-only mode rejects paid model IDs and never falls back to paid routes.
3. Add Groq account/model eligibility checks and document its free-tier limits separately from paid pricing.
4. Implement runtime quota/rate-limit handling and transparent provider/model/fallback telemetry for a future free-first router.
5. Implement and test Ollama runtime discovery and FreeLLMAPI only after their connection, security, upstream-cost and no-paid-fallback requirements are defined.
6. Run live, credentialed smoke tests only after the owner configures provider secrets; record the exact provider/model and usage response. Do not commit secrets.
7. Keep PR #5 in draft until the agreed cost-safety scope and any required live smoke tests are complete. Do not merge without explicit owner approval.


## 18 December 2026 — OpenRouter free-only enforcement

- Set the default OpenRouter model to `openrouter/free` and enabled `OPENROUTER_FREE_ONLY=True` by default.
- Enforced the policy inside the OpenRouter adapter, not only in admin/configuration. This also rejects a paid model supplied by a queued job's pinned model before the provider API is called.
- Allowed only the `openrouter/free` router or explicit model IDs ending in `:free` while free-only mode is active. No paid-model fallback is configured by this adapter.
- Paid usage requires an explicit server-side opt-out (`OPENROUTER_FREE_ONLY=False`) and an intentional model selection. This is not the default and must be treated as potentially billable.
- Added regression tests for the free router, paid configured-model rejection, paid pinned-model rejection, explicit free variants and deliberate paid-mode opt-out.
- OpenRouter documents `openrouter/free` as a router that selects from available free models. Free variants are subject to rate limits and availability; this policy prevents paid model IDs from being sent by this adapter but does not guarantee uptime, model quality or unlimited usage. See https://openrouter.ai/openrouter/free and https://openrouter.ai/collections/free-models.
- Local test execution, Django checks and CI on the new commit remain pending. No live API call is claimed.

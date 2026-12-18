# Zero-Cost AI Provider and Research Alternatives

**Status:** Research and implementation plan  
**Branch:** `feature/zero-cost-ai-provider-research`  
**Base branch:** `feature/content-engine-phase-3`  
**Base commit:** `7d1f4675a5b967244787fce8848666670b691f09`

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
| FreeLLMAPI | **Selectable text-generation provider** alongside Gemini, OpenAI, Groq and OpenRouter | Implement it as a first-class adapter through its OpenAI-compatible API. It must be selectable as the account default and as a per-operation override using the existing provider-preference system. It is a self-hosted router, not a magically unlimited hosted API: configure its base URL and credentials, verify the upstream provider pool, model availability, quotas, reliability and security, and show clear connection/availability status. The video claim of 7 billion free tokens / 600 models is not treated as a guaranteed entitlement. Do not silently fall back to paid providers when its upstream pool is exhausted or unavailable. |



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
- Evaluate Cloudflare Workers AI `@cf/black-forest-labs/flux-1-schnell` as an optional hosted image provider. Cloudflare documents a Workers Free allowance of 10,000 Neurons per day; requests exceeding the free allowance fail on Workers Free, while Workers Paid can incur charges. Some models require paid billing, so the exact selected model and account setup must be verified before enabling it.
- Do not assume every FLUX model in Cloudflare's catalogue is eligible for the free plan. In particular, do not select partner/third-party models merely because they appear in the catalogue.
- Evaluate local ComfyUI/Stable Diffusion as an optional local image provider. This avoids inference API charges but depends on hardware, storage, electricity, and secure connectivity from the hosted app.
- Before an image provider is marked **Free**, verify: model eligibility on Workers Free, whether a payment method is required for account activation, per-image Neuron consumption, daily capacity, image quality at Workbeam's 4:5 carousel size, output format, latency, and terms/licence.
- Add a hard free-quota guard. Never enable automatic paid upgrade, prepaid credits, or pay-as-you-go fallback.
- Keep image usage visible in the ledger. Record provider, exact model, dimensions, request count, and known/estimated quota consumption. If exact monetary pricing is not applicable on free usage, display quota consumption and label monetary cost as unknown rather than falsely displaying $0.

**Acceptance requirement:** No image provider is described or configured as zero-cost until the account/model/quota gates above pass. In addition, the candidate must meet or exceed the current accepted Gemini/OpenAI image quality in a representative side-by-side benchmark covering composition, realism/style, brand consistency, text-safe space, 1080x1350 output, reliability and latency. If it fails either gate, keep it hidden and preserve the existing image workflow; never trade away the quality the user is already receiving merely to advertise a free provider.


### Additional free image-generation candidates

The local and hosted options must be evaluated separately. A local model has no per-image API fee, but it still consumes the user's hardware, electricity, disk space, and time.

| Candidate | Type | Why evaluate it | Constraints / decision |
|---|---|---|---|
| **ComfyUI + FLUX.1 schnell** | Local | Strong open-weight image-generation candidate; FLUX.1 schnell is Apache 2.0 and designed for 1–4 inference steps. ComfyUI supports local workflows and API execution. | The model is 12B parameters; full precision is demanding. Evaluate quantized variants and actual GPU VRAM before selecting. Best quality candidate to benchmark, not an assumed fit for every PC. |
| **ComfyUI + SDXL / SDXL Turbo** | Local | More established, flexible workflows; SDXL Turbo is explicitly included in Stability AI's Community License. Potentially more practical on modest GPUs than full FLUX. | Quality may be below the existing Gemini/OpenAI baseline for some photorealistic/brand-art tasks. Benchmark at the exact 4:5 output size. Check the model-specific license and derivative restrictions. |
| **ComfyUI + Stable Diffusion 3.5** | Local | Stability AI's current Community License lists the SD3.5 suite and allows individuals/small organisations under the stated USD $1M annual-revenue threshold to self-host. | Higher hardware demand varies by model/variant; verify the exact checkpoint, license and VRAM needs before choosing. |
| **AI Horde** | Hosted community fallback | Free public image generation, including anonymous access; no model hosting or GPU required by Workbeam. | Volunteer GPU queue, variable wait times and model availability; anonymous requests have lowest priority. Do not use for confidential prompts/assets without an explicit privacy decision. Not suitable as the quality-critical primary generator. |
| **NVIDIA NIM API Catalog** | Hosted developer testing | NVIDIA Developer Program offers free access to NIM API endpoints for prototyping and downloadable microservices for research/development/testing. | Access is explicitly for prototyping/research/development/testing, not an assumed production entitlement. Confirm each image model is available and allowed before use. |
| **Cloudflare Workers AI FLUX.1 schnell** | Hosted free-tier candidate | Official pricing lists a daily 10,000-Neuron free allocation. FLUX.1 schnell currently costs 4.80 Neurons per 512×512 tile plus 9.60 Neurons per step. | The free allocation is shared across Workers AI usage. On Workers Free, exceeding the daily allocation causes requests to fail; do not activate paid billing or allow a paid fallback. Calculate actual consumption for Workbeam's output dimensions and steps. |

**Local installation approach:** Use the official ComfyUI Desktop application on Windows as the preferred first evaluation path. ComfyUI also documents portable and CPU-only options, but CPU-only generation should be treated as a compatibility fallback, not a practical high-volume workflow. Current ComfyUI documentation supports multiple GPU vendors and describes low-VRAM/offloading techniques; actual speed and usable resolution still depend on the specific hardware and workflow.

**Model/licensing notes:**
- FLUX.1 schnell is published under Apache 2.0, including commercial use, subject to the license terms and model card.
- Stability AI's current Community License covers SDXL Turbo and the SD3.5 suite, with free self-hosting for individuals and organisations below the stated USD $1M annual-revenue threshold. Check exact model and derivative terms.
- AI Horde is community/volunteer compute, not local inference; requests are assigned to volunteer workers and queue times vary with capacity and priority.
- NVIDIA's free NIM developer access is for prototyping, research, development and experimentation; do not assume it is a production free tier.

**Recommendation:** Build the local image adapter around ComfyUI's HTTP/API workflow rather than tying Workbeam to one model. First benchmark FLUX.1 schnell (including a quantized build if needed), SDXL Turbo and SD3.5 on the actual computer. Keep the chosen workflow configurable by model and hardware profile. Use Cloudflare FLUX as the preferred hosted free candidate after quota/account verification, with AI Horde only as an explicitly lower-priority optional fallback. Keep all new providers hidden until they pass the same image-quality gate as the existing workflow.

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

- [ ] Add Groq adapter using the existing provider interface.
- [ ] Add OpenRouter adapter using an explicit free-model allowlist and usage metadata.
- [ ] Add Ollama adapter with runtime discovery; display it only when a local endpoint and usable model are reachable, otherwise omit it from provider choices.
- [ ] Implement FreeLLMAPI as a selectable first-class text provider through its OpenAI-compatible endpoint; support account default and per-operation overrides, configurable endpoint/credentials, connection validation, model discovery or explicit model configuration, usage/error reporting, and no paid fallback.
- [ ] Extend provider settings/preferences without removing Gemini or OpenAI.
- [ ] Add per-operation provider/model benchmarking using the same prompts and brand context.
- [ ] Add the free-first router to all supported text operations, with explicit operation-level capability and quality thresholds.

### Phase 3 — image alternatives

- [ ] Verify Cloudflare FLUX.1 Schnell free-plan eligibility and no-card/account requirements.
- [ ] Establish a reference benchmark from the current Gemini/OpenAI image outputs, then measure Neuron usage, visual quality, composition, brand consistency, text-safe space, output dimensions and latency for Workbeam's 1080x1350 carousel artwork.
- [ ] Do not expose a new image provider unless blind/side-by-side evaluation shows it meets or exceeds the current accepted output quality across a representative test set. If it does not, keep it hidden; never downgrade existing output quality just to claim a free option.
- [ ] Implement the Cloudflare adapter only after both the free-plan gate and image-quality gate pass.
- [ ] Evaluate ComfyUI as the local image-generation runtime, with FLUX.1 schnell, SDXL Turbo and SD3.5 as candidate models; select only after detecting the actual GPU/VRAM and benchmarking quality, speed and memory use.
- [ ] Evaluate AI Horde as an optional hosted community fallback, with queue-time and privacy warnings; never send confidential prompts or assets without explicit permission.
- [ ] Evaluate NVIDIA NIM image endpoints for prototyping only, not as a production free-tier assumption.
- [ ] Add quota-aware image usage records and tests, including hard daily limits, visible quota remaining, and fail-closed behavior when quota is exhausted.
- [ ] Keep existing Gemini/OpenAI image providers selectable.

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
- No video work in this phase.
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
- **Pollinations classic image endpoint** — uses only `https://image.pollinations.ai/prompt/{prompt}`, without a key or the newer credit-based API. It is opt-in, uses the `sana` classic endpoint, and requests a 4:5 image within the documented 768×768 area. The shared per-IP rate limit (about one image every 45 seconds) makes it a slow fallback, not a carousel primary for high-volume use.
- **Stable Horde** — uses its asynchronous public generation API and worker-selected model pool. It polls for a bounded period and records successful image usage. This is a community queue with variable latency and quality; confidential prompts, unreleased brand assets and private materials should not be sent to it.

The user-facing image preference is now independent of the text provider preference. **Automatic (free providers only)** tries Cloudflare, then Pollinations, then Stable Horde. It records the actual provider/model that completed each slide and never falls back to Gemini/OpenAI. Gemini and OpenAI remain manually selectable as before. Provider adapters are opt-in and do not become available merely because their names appear in the UI.

The existing local ComfyUI path remains a separate follow-up: a Vercel-hosted backend cannot reach the user's PC through `localhost`. It must not be enabled until a secure, authenticated bridge or a same-machine deployment path is available. No unauthenticated tunnel or implicit remote PC access is introduced.

**Verification status:** provider adapters and focused tests have been added, but the branch still requires CI execution, Django migration checks, and real image-quality benchmarking against the existing Gemini/OpenAI baselines before any new provider is enabled in production. No image-quality equivalence is claimed yet.

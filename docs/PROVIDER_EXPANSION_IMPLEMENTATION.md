# Workbeam provider expansion — implementation and validation guide

## Scope

This branch adds hosted OpenAI-compatible text adapters (Groq, OpenRouter, FreeLLMAPI), a guarded free-first router, and a Workbeam adapter for a separately hosted Agent Reach worker. Existing Gemini/OpenAI providers and all existing image-provider adapters remain available.

Local ComfyUI and local image generation are intentionally excluded. The detected development machine uses Intel Iris Xe integrated graphics with approximately 2 GB reported graphics memory; local image generation would be too slow and memory-constrained for the required workflow.

## Text provider configuration

All providers are disabled in Django admin by default. Enable only providers that have been configured and reviewed.

| Provider | Environment variables | Free-first eligibility |
|---|---|---|
| Groq | `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_FREE_MODELS`, `GROQ_FREE_TIER_CONFIRMED=True` | Model must exactly match the explicit allowlist and administrator enablement |
| OpenRouter | `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `OPENROUTER_FREE_MODELS`, `OPENROUTER_FREE_TIER_CONFIRMED=True` | Pin exact free model IDs; never use unqualified/paid model aliases |
| FreeLLMAPI | `FREELLMAPI_BASE_URL`, `FREELLMAPI_API_KEY` (if required), `FREELLMAPI_MODEL`, `FREELLMAPI_FREE_MODELS`, `FREELLMAPI_FREE_TIER_CONFIRMED=True` | Operator must verify the gateway's upstream route is free and fixed to the allowlisted model |
| Ollama | `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_FREE_MODELS` | Only offered when its local OpenAI-compatible `/models` endpoint responds; excluded from Vercel |
| Gemini | Existing `GEMINI_API_KEY`, `GEMINI_MODEL`, plus `GEMINI_FREE_MODELS`, `GEMINI_FREE_TIER_CONFIRMED=True` | Operator must verify account/model free-tier eligibility |

Set `FREE_AI_PROVIDER_ORDER` to a comma-separated order. Default: `ollama,freellmapi,groq,openrouter,gemini`. The router attempts only administrator-enabled providers with exact model allowlists and explicit free-tier confirmation. Cross-provider prompt fallback is disabled by default; set `FREE_AI_CROSS_PROVIDER_FALLBACK_ENABLED=True` only after reviewing the privacy implications of sending a prompt to multiple providers. When enabled, quota/rate-limit and transient errors advance to the next eligible free candidate. OpenAI is never in this chain. If fallback is disabled or all eligible free candidates fail, generation stops with a clear error; it does not fall back to paid inference.

The confirmation variables are operator assertions, not live billing-plan APIs. A provider being reachable does not prove its account is on a free tier. Recheck account terms, model eligibility and quotas before enabling a provider.

Manual Groq/OpenRouter/FreeLLMAPI/Ollama selection is separate from automatic free eligibility. Manual selection may use any configured model and may incur provider charges. Do not enable a provider for users until its model and account cost status are understood.

## Agent Reach worker contract

Agent Reach is a separate CLI/tool ecosystem, not a Django library API. Workbeam does not execute arbitrary shell commands inside web requests and does not import personal browser cookies. Deploy a secured, always-on worker that runs Agent Reach and exposes this adapter contract:

- `POST /v1/search`
- Authorization: `Bearer <AGENT_REACH_API_TOKEN>`
- Request JSON: `{"query":"...","limit":5,"channels":["web","github","youtube"],"include_domains":[]}`
- Response JSON: `{"results":[{"title":"...","url":"https://...","content":"...","platform":"web","author":"...","published_at":"ISO-8601","retrieved_at":"ISO-8601","provenance":"agent-reach:<tool>"}],"channel_status":{"web":"ok","github":"ok","youtube":"unavailable"}}`

The Workbeam adapter validates URLs, normalizes evidence, records collector/platform/author/retrieval/provenance metadata, and sends the query to Agent Reach before Tavily. Tavily is used when the worker is unconfigured, unavailable, or returns no usable evidence. Run-level `collection_status` records whether Agent Reach was available and whether Tavily was used.

Default channels are public/read-only: web, GitHub, YouTube, Bilibili and V2EX. Configure `AGENT_REACH_ENABLED_CHANNELS` explicitly. Authenticated and experimental platforms (LinkedIn, Reddit, X/Twitter, Instagram, Facebook) must remain disabled until their access method, terms, session isolation, rate limits and account risk have been reviewed. Never put browser cookies or passwords in Workbeam requests, logs, database rows or support chats.

The worker endpoint must use HTTPS, authentication, request-size limits, rate limits, bounded execution time and network egress restrictions. Do not expose an unauthenticated Agent Reach service to the public internet. The worker's own deployment, CLI installation and source-channel dependencies must be verified independently; a configured URL alone does not prove Agent Reach is installed or working.

## Image providers and final validation

Cloudflare Workers AI, Pollinations and Stable Horde remain behind existing administrator enablement and quality-approval gates. They are not automatically approved by this code change. Gemini/OpenAI image generation remains available manually.

Before approving a hosted image provider, generate the same representative prompt set through the candidate and current accepted baseline. Record exact model, dimensions, latency, failures, output format, known quota consumption, licence/usage terms and human quality scores for:
- composition and layout;
- photorealism/style fidelity;
- brand consistency;
- legibility and text-safe space;
- exact 1080x1350 final output;
- repeatability and failure rate.

Do not send confidential client briefs or unreleased brand assets to community/shared-worker services. Keep Stable Horde out of automatic routing unless the privacy opt-in is explicitly enabled. Pollinations' watermark and output-size constraints must be included in human review.

Cloudflare's app-side daily Neuron cap is not proof that billing is disabled. Confirm the account is on the intended free plan and has no automatic paid upgrade or pay-as-you-go exposure before enabling it.

## Migrations and test checklist

1. Run `python manage.py migrate`.
2. Run `python manage.py makemigrations --check --dry-run`.
3. Run `python manage.py check`.
4. Run the complete Django test suite.
5. Test each text provider against a dedicated non-production account/model, including a deliberate quota/rate-limit failure.
6. Verify free-first fallback order and confirm no OpenAI/paid provider call occurs when free candidates fail.
7. Verify Agent Reach worker health, public channels, normalized evidence and provenance; then stop the worker and confirm Tavily fallback.
8. Verify authenticated channels remain unavailable until explicitly configured.
9. Benchmark hosted image providers against Gemini/OpenAI baselines before changing any quality approval flag.
10. Run the complete content-generation and research workflows locally before any deployment.

## Current limitations

- The Agent Reach Workbeam adapter is implemented, but the separate Agent Reach worker must still be deployed and configured using the contract above.
- Provider credentials, account plan eligibility and real quotas are environment/account-specific and cannot be verified from repository code alone.
- No real image-quality equivalence is claimed until the human benchmark is completed.
- No production provider is automatically enabled by these changes.

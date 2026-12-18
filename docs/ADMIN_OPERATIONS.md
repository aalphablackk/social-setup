# Admin operations and observability

This guide describes the Django admin controls for AI providers, usage auditing and research-run monitoring.

## AI provider settings

The singleton AI provider settings record is grouped into three sections:

- **Text generation:** site default and administrator enablement for Gemini, OpenAI, Groq, OpenRouter, FreeLLMAPI and Ollama.
- **Image generation:** image default, provider enablement and separate quality-approval flags for Cloudflare, Pollinations and Stable Horde.
- **Usage and quota telemetry:** read-only Cloudflare Neuron usage/date and Pollinations last-request timestamp.

Provider enablement is not proof that a provider is configured, free, available or quality-approved. Runtime availability still depends on environment configuration and provider-specific gates documented in the provider implementation guide. The free-first text router must never automatically select OpenAI. Image providers must pass both enablement and quality approval before they are exposed.

The telemetry values are application-side counters. They do not verify the provider account's billing plan or remaining provider-side allocation.

## AI usage records

AI usage records are an audit trail created by successful provider operations. The admin exposes provider, model, operation type, task, user and brand snapshots, associated research run, token counts, estimated cost, quota units and image count.

Usage records are read-only in Django admin: staff cannot add, change or delete them. Estimated cost may be empty when the provider does not return reliable pricing information; an empty value must not be interpreted as zero cost. Snapshot identifiers are stored as audit context and are not live foreign-key relationships.

## User provider preferences

The preference admin supports searching by username/email and filtering by text and image defaults. Per-operation overrides remain stored in the preference model's validated JSON fields.

## Research operations

Research run administration exposes status, current stage, query/result counts, Tavily fallback request count, attempt count and last activity. Collector collection status, completed/planned query metadata, task ID and error details are read-only operational evidence.

Collection status records collector availability and fallback provenance. It must never contain API tokens, browser cookies, passwords or other credentials. Research run admin is an operational view, not a replacement for the user-facing research experience.

## Verification

Admin configuration tests assert that usage records cannot be added, edited or deleted; usage type and user/brand audit context are visible and searchable; provider settings are deliberately grouped with read-only quota telemetry; and research-run collector and execution health fields are visible and protected as read-only.

Run the full Django test suite and the Django system check after pulling the branch.

# Workbeam Integrated Workflow — Implementation and Acceptance

**Integration branch:** `integration/workbeam-full-workflow`  
**Starting point:** `feature/text-agentreach-comfyui-expansion`  
**Status:** Integration candidate. Automated and live acceptance are not yet signed off. Do not merge to `main` until every required gate below is evidenced.

## 1. Intended end-to-end workflow

### Research collection
1. Workbeam plans research queries using the AI provider selected for the research run.
2. Agent Reach is the primary external research collector, accessed through the separately deployed authenticated HTTPS worker.
3. Agent Reach results are normalized and validated before being stored as research evidence. Collector, platform and provenance metadata are retained.
4. If Agent Reach is not configured, is unreachable, returns an error, or returns no usable results for a query, Workbeam uses Tavily for that query.
5. The run records collector status, channel status, the primary collector where applicable, and Tavily fallback usage. Tavily request counts count actual fallback requests.
6. The existing evidence persistence, deduplication, retry-safe query progress, analysis, findings and content-opportunity workflow continues after collection.

Agent Reach is not a substitute for the Tavily fallback. Configure both services if fallback resilience is required. The Agent Reach worker must use HTTPS outside localhost and a bearer token; Workbeam must not execute the worker's shell commands or expose browser cookies/sessions.

### AI text generation
- The selected provider remains explicit and must be enabled in Django admin and configured with server-side credentials and a model.
- Groq, OpenRouter, Gemini and OpenAI use the same Workbeam text-generation contract.
- Groq constrained-JSON compatibility: when Groq returns HTTP `json_validate_failed` for a request using JSON mode, Workbeam retries that request once without the provider-side `response_format` constraint. It does not switch providers or models. The consuming Workbeam service must still parse and validate the returned JSON before persistence.
- Other Groq errors are not retried by this compatibility path.
- OpenRouter's free-only policy and explicit model restrictions must remain enforced on the final integration branch.
- Automatic free-provider routing is a separate opt-in path. Cross-provider prompt fallback must remain disabled unless the operator has explicitly reviewed the privacy implications and enabled it.

### Content Studio
1. A user submits a content brief, optional brand context and optional completed research finding.
2. The job snapshots the selected provider/model and ownership context.
3. The selected provider generates the structured content package.
4. Workbeam parses the JSON, validates the ideas and package schema, and rejects malformed or incomplete output.
5. A valid package is persisted and its job status becomes successful; failures must remain failed and must not be reported as completed.
6. Visual generation, per-slide assets, deterministic text composition, retry/recovery and export remain part of the broader Phase 3 acceptance and must be checked separately from text generation.

## 2. Required server configuration

Set values only in the local environment or deployment secret manager. Never commit credentials.

- `AGENT_REACH_API_URL`: authenticated worker base URL; HTTPS outside localhost.
- `AGENT_REACH_API_TOKEN`: bearer token shared with the worker.
- `AGENT_REACH_TIMEOUT_SECONDS`: bounded worker timeout.
- `AGENT_REACH_ENABLED_CHANNELS`: channels enabled on the worker.
- `TAVILY_API_KEY`: fallback web-search credential.
- `GROQ_API_KEY`, `GROQ_BASE_URL`, `GROQ_MODEL`: Groq credentials, endpoint and supported model.
- Enable Groq in Django admin only after server configuration is present.
- Configure other provider credentials and model IDs only for providers that are deliberately enabled.

A provider's marketing label does not establish that its usage is free. Verify account/model pricing, quotas and terms independently. Do not configure unverified rates as cost estimates.

## 3. Automated verification

Run from the repository root with the project's virtual environment active:

```cmd
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test ai_providers
python manage.py test research
python manage.py test content
python manage.py test
git diff --check
```

The targeted tests must include:
- Groq successful JSON-mode response and usage accounting.
- Groq `json_validate_failed` retry without `response_format`.
- No Groq-specific retry for OpenRouter or unrelated provider errors.
- Empty/malformed provider responses rejected before persistence.
- Agent Reach normalization, authentication, URL validation and configured channels.
- Agent Reach success uses the primary collector.
- Agent Reach unavailable and no-results paths use Tavily fallback.
- Fallback provenance, channel status, request counts, deduplication and retry-safe query reuse.
- Research evidence analysis and findings preserve provenance.
- Content package JSON parsing, schema validation, ownership and research-evidence constraints.
- Job failure is never marked complete; successful output persists and appears in the UI.

CI must run on the exact candidate head. A prior run on a parent commit is not evidence for this candidate.

## 4. Live and browser acceptance

Mocked tests do not prove that external accounts, models or worker deployment are operational. Before merge:
1. Configure a real Agent Reach worker and verify authenticated search.
2. Temporarily make the worker unavailable and verify Tavily fallback succeeds.
3. Make Agent Reach return an empty result set and verify Tavily fallback is used.
4. Verify the ResearchRun collector status, channel status, result count and Tavily request count in the database/admin.
5. Generate content using Groq with a valid server-side key and the configured model. Verify the saved package is valid and the job completes.
6. Verify the Groq JSON-validation retry path with a deterministic mocked response; do not deliberately depend on a live provider producing the error.
7. Verify at least one other enabled text provider still works.
8. Walk through Content Studio, research selection, generated draft, edit/save, carousel visuals, retry, status polling and export in desktop and mobile browsers.
9. Verify the deployed worker actually consumes queued tasks and that restart/recovery does not mark failed jobs complete.

Record the date, candidate commit SHA, environment, test command, result and any limitations for each check.

## 5. Merge gates

Do not merge while any of these are unresolved:
- Migration drift or a missing `collection_status` field.
- CI failure on the exact candidate head.
- Agent Reach-to-Tavily fallback not verified.
- Groq live smoke test or structured-output validation failure.
- Research provenance or content ownership regression.
- Failed jobs being shown as completed.
- Production worker/storage behavior not verified for the deployment target.

This document deliberately distinguishes implementation and mocked regression coverage from live-provider, worker and browser acceptance. A green unit-test suite alone is not a production sign-off.

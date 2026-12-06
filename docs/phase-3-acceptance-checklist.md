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
- Generation is synchronous in this delivery; asynchronous jobs, cancellation and retry UX are not included yet.
- The editor uses field-level controls for the title, hook, carousel slide copy and visual direction, caption, CTA, talking-head script, speaking beats, on-screen text cues, explanation, presentation and evidence notes. The local browser walkthrough must verify these controls on desktop and mobile.
- No auto-publishing, scheduling, social-account integrations, analytics, project ingestion or rendered video/voice is part of Phase 3.


## Expanded acceptance — AI switches, caption quality, hashtags and carousel images

### Capability switches and no-AI behavior
- [ ] Each AI-assisted capability has its own visible, accessible on/off control: ideas, carousel copy, caption, hashtags, talking-head script, visuals and AI editing assistance where offered.
- [ ] New briefs default to AI enabled, but users can disable capabilities independently.
- [ ] Disabling one capability does not disable unrelated capabilities.
- [ ] Server-side tests prove a disabled capability never calls the AI provider or queues an AI task.
- [ ] Manual-only content can be created, saved, edited and reopened without provider credentials.
- [ ] AI actions are explicit; saving a manual edit never triggers hidden generation.

### Caption and hashtag quality
- [ ] Captions use a concrete human perspective, recognizable audience tension and a useful takeaway.
- [ ] Captions complement rather than repeat carousel slide copy.
- [ ] Prompts do not invent personal anecdotes, first-person experience, client results, statistics or unsupported claims.
- [ ] Hashtags are grouped by niche/topic, audience/community, industry, brand and platform/context.
- [ ] Each hashtag group carries provenance; AI suggestions are not labelled platform-researched.
- [ ] No hashtag volume, reach, popularity or trending claim appears without a dated platform/analytics source.

### Carousel visual workflow
- [ ] Text-only carousel creation remains available without image-generation calls.
- [ ] User explicitly starts image generation and sees the selected slide count/scope.
- [ ] Each slide receives an independently stored image asset and generation status.
- [ ] Visual style remains coherent across slides using shared art direction.
- [ ] Exact slide text is rendered separately from the generated visual and remains editable.
- [ ] A user can regenerate one slide visual without changing slide copy or other slide assets.
- [ ] Failed image generation is recoverable and does not discard text content or successful images.
- [ ] Image assets persist across server restarts and are owner-scoped.
- [ ] Preview, image replacement/removal and final export work in a real local browser workflow.
- [ ] Production remote storage is configured and verified before deployment claims are made.



## Provider selection acceptance — Gemini and OpenAI

- [ ] Account/workspace AI settings allow selecting Gemini or OpenAI as the default provider.
- [ ] Each AI-assisted operation clearly displays its effective provider.
- [ ] Per-operation provider overrides work independently for ideas, carousel copy, captions, hashtags, talking-head scripts, AI editing and visuals.
- [ ] Operations without an override inherit the account/workspace default.
- [ ] Image generation resolves to a supported image-generation implementation for the selected provider; text-generation methods are never misused for image output.
- [ ] Missing credentials, unsupported models, rate limits and provider errors are surfaced clearly.
- [ ] No silent provider fallback occurs; any fallback requires an explicit, visible setting and is recorded.
- [ ] Job and usage records retain effective provider/model metadata even if the default provider is changed later.
- [ ] Provider API keys remain server-side and are never exposed in rendered HTML or client-side JavaScript.

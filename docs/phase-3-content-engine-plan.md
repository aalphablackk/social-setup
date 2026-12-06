# Phase 3 — Content Engine

**Branch:** `feature/content-engine-phase-3`  
**Base:** `feature/research-engine-phase-2` (stacked until Phase 2 is merged)  
**Status:** Initial Content Studio implementation committed; validation and remaining acceptance work pending  
**Product authority:** Workbeam PRD v1.0 and the owner's Phase 3 direction  
**Audit:** [phase-3-repository-audit.md](phase-3-repository-audit.md)

## 1. Why this phase matters

Phase 3 is the core value-validation phase for Workbeam. It must prove that Workbeam can help a person or business decide what to say, discover a distinctive perspective, build recognition around a subject, and turn that perspective into useful content they can confidently review and publish manually.

This is not a generic caption generator. The system should act like a thoughtful content strategist and creative partner: discover ideas, develop original angles, understand why an audience would care, create platform-aware content and explain how to present it.

The product must not promise virality or fabricate evidence. It should improve the quality and usefulness of decisions through brand understanding, research, human context and disciplined creative reasoning.

## 2. Existing capabilities to reuse

Do not duplicate:
- `Brand` and `BrandKnowledge` from the Brand Brain.
- `ResearchSession`, `ResearchFinding`, `ResearchItem`, `ResearchSource` and `ResearchRun` from Research.
- `AIProviderSettings`, provider factory/services and `AIUsageRecord` from ai_providers.

The repository audit confirms there is currently no content app, content model, content-generation service, Content Studio route or saved-content workflow. Phase 3 will introduce these.

## 3. Product engines and responsibilities

These are logical services/capabilities. They do not require one Django app per engine.

### 3.1 Idea Discovery Engine

Help users who do not arrive with a complete idea. Use brand context, audience, goals, active Brand Knowledge and optional saved research to propose relevant topics, questions, series ideas and content opportunities.

Support entry points such as:
- "What should I talk about this week?"
- "I want to start covering AI news."
- "Give me business content ideas that can attract clients."
- "Help me explain a technical subject to beginners."
- "Give me a motivational topic with a real lesson, not a generic quote."

For current-news ideas, use recent evidence from Research and expose source dates. Do not invent live trends or claim freshness without evidence.

### 3.2 Distinctive Angle and Differentiation Engine

For a topic, generate meaningfully different perspectives, for example:
- overlooked insight or hidden cost
- myth versus reality
- contrarian argument (with fair reasoning)
- first-person experience or lesson
- beginner mistake or practical breakdown
- audience frustration or unmet need
- case-study or transformation narrative
- local/contextual perspective
- future implication or informed prediction, clearly labelled

Explain the audience tension, why the angle may stand out, the brand fit and what makes it different. Detect near-duplicate angles; do not pass off synonym changes as creative variety.

### 3.3 Recognition and Positioning Lens

Let the user provide or select what they want to become known for, the expertise they want to demonstrate, the audience they want to attract and the point of view they want to reinforce.

Use this as a generation constraint so content builds coherent recognition rather than random topical reach. Keep this lightweight in Phase 3; full content pillars, strategic positioning management and calendar planning remain Phase 5.

### 3.4 Human Connection Engine

Ask why a real person would care. Use specific audience problems, ambitions, fears, curiosity, lived experiences, mistakes and transformations. Avoid generic motivational filler, robotic language and empty marketing phrases.

### 3.5 Hook Engine

Create specific openings appropriate to the topic, audience, angle, platform and objective. Avoid misleading clickbait and unsupported claims.

### 3.6 Carousel Engine

Produce a logical, useful sequence:
- Slide 1: hook.
- Slide 2: problem/context.
- Middle slides: story, evidence, explanation or actionable insight.
- Final slide: natural CTA.

Choose slide count based on the idea. Each slide should advance the narrative and have a clear purpose. Where useful, provide concise visual/presentation direction for how the slide could be showcased; do not render final graphics in this phase.

### 3.7 Caption Engine

Create a caption that complements rather than repeats the carousel. Add context, reinforce the angle, invite conversation and use an objective-appropriate CTA.

### 3.8 CTA Engine

Choose among comment, save, share, follow, DM, website visit, product trial or business contact when relevant. Do not force a sales CTA into every post.

### 3.9 Business Awareness Engine

Align content to awareness, trust, authority, engagement, leads, sales, partnerships or community. Explain the intended role of each content idea without making every post promotional.

### 3.10 Content Variation Engine

Generate genuinely different angles or treatments for one idea. Variations should differ in point of view, narrative, audience problem or intended outcome—not just wording.

### 3.11 Content Explanation Engine

Explain why Workbeam selected the angle, what audience need it addresses, how it supports the brand's positioning and what the user should learn from it.

### 3.12 Talking-Head Script and Presentation Companion

When appropriate, create a face-to-camera script that expresses the same core idea as the carousel without simply reading the slides aloud. Include:
- opening spoken hook
- natural, conversational script
- beat/section transitions
- supporting example or story prompt
- suggested on-screen text or visual cues
- closing CTA consistent with the carousel
- practical delivery/presentation notes

This is a text/script companion only. Video recording, voice generation, scene rendering and actual video generation remain Phase 8.

## 4. Supported Phase 3 workflows

### Workflow A — Start with an idea

1. Select an optional brand or continue independently.
2. Enter a topic or goal.
3. Choose platform, objective, tone and content format.
4. Add optional audience and "what I want to be known for" context.
5. Ask Workbeam to develop angles and select one.
6. Generate the content package.
7. Review, edit, regenerate, approve and save.

### Workflow B — Discover what to post

1. Select a brand or independent context.
2. Choose a direction such as news, education, motivation, business growth, authority or audience questions.
3. Workbeam proposes topics and ideas grounded in available brand/research context.
4. User compares distinct angles and chooses one.
5. Generate and manage the content package.

### Workflow C — Research to content

1. Select an owned Research Finding/content opportunity.
2. Workbeam retrieves its parent session and supporting evidence under owner authorization.
3. Workbeam distinguishes verified facts from interpretation and creative opinion.
4. Generate a differentiated content package with source traceability.
5. User reviews and saves.

### Workflow D — Multi-format content package

From one selected idea/angle, generate:
- carousel structure and slide copy
- complementary caption
- hook and CTA
- optional face-to-camera script
- practical visual/presentation guidance
- explanation of the angle and its intended audience/business purpose

## 5. Content brief

Collect only what is useful:
- optional brand
- manual topic or selected research finding
- content direction/category
- goal: awareness, engagement, authority, leads, sales or education
- audience (default from Brand Brain, editable)
- platform
- format/package
- tone
- key message or experience
- optional "what I want to be known for" and point of view
- CTA preference (optional)

Independent generation must work without forcing a brand or research session.

## 6. Structured output and validation

Define versioned server-side schemas for:
- idea recommendations
- angle recommendations
- carousel
- caption
- CTA
- explanation
- talking-head script
- presentation guidance

Validate required fields, lengths, supported enum values, slide order/count, source IDs and asset consistency. Invalid model output must produce a controlled error or bounded repair attempt; never persist malformed output as a successful draft.

For evidence-backed work, retain finding and evidence references. Label factual claims, interpretation, opinion and hypotheses distinctly. Never turn a research opportunity into an asserted fact.

## 7. Data design

Audit before migration. Introduce a focused `content` app with owner-scoped records equivalent to:
- **ContentDraft:** owner, optional brand, title, objective, platform, format/package, audience, brief, positioning/recognition context, structured content, status and timestamps.
- **ContentDraftResearchSource:** explicit links to selected ResearchFinding records; supporting ResearchItems remain reachable through findings.
- **ContentDraftVersion:** only if edit/regeneration history requires it; avoid premature versioning.

Use relational links where ownership and provenance matter. Do not duplicate research text or brand knowledge unnecessarily. Use transactions and database constraints where appropriate.

## 8. Provider and usage integration

Use the existing AI provider factory and configured provider selection. Do not hardcode provider keys or create a second provider registry. Use meaningful task types for idea discovery, angle development and each generated asset. Existing `AIUsageRecord.research_run` is nullable; content calls should be recorded without fabricating a ResearchRun. Estimated cost stays unset unless exact model pricing and token metadata are configured.

## 9. Human review and management

Users must be able to:
- edit the complete draft and individual assets/slides
- regenerate selected sections and full packages
- compare alternatives without losing existing content
- approve content
- save and reopen drafts
- duplicate drafts
- delete their own drafts

Generation is a starting point, never automatic publication. State-changing requests must use appropriate HTTP methods and CSRF protection.

## 10. UI/UX deliverables

- Content Studio entry in the existing navigation.
- Idea discovery and content brief screens.
- Angle comparison/selection.
- Clear content-package review screen.
- Editable carousel and caption.
- Optional talking-head script and presentation guide.
- Saved Content list and detail/editor.
- Clear evidence/source context for research-backed content.
- Loading, empty, validation, error and success states.
- Responsive Bootstrap UI using existing Workbeam design tokens/components.

## 11. Delivery slices

| Slice | Deliverable | Acceptance |
|---|---|---|
| 3.1 | Repository audit and data contract | Existing apps/providers/models mapped; ownership/provenance invariants documented |
| 3.2 | Content app and brief | Independent or brand-connected draft can be created safely |
| 3.3 | Brand/research context and idea discovery | Correct context, optional research and owner authorization |
| 3.4 | Distinctive angles and recognition lens | Different, explainable angles reinforce intended positioning |
| 3.5 | Carousel, hook, caption and CTA | Valid, useful, editable structured assets |
| 3.6 | Human connection, business awareness, variations and explanation | Content is specific, audience-aware and purposeful |
| 3.7 | Talking-head script and presentation companion | Script aligns with same idea/carousel and is natural to speak |
| 3.8 | Editing, regeneration, approval and saved content | Full draft lifecycle works without data loss |
| 3.9 | UI/UX, quality, security and regression audit | Manual scenarios and automated tests pass; documentation complete |

## 12. Quality evaluation

Manual review must use different brand types and scenarios:
- current news and timely industry explanation
- technical education and developer authority
- motivation grounded in a real experience or practical lesson
- business/client acquisition and customer pain points
- product/service education
- personal storytelling and project lessons

Score and record:
- factual accuracy and source freshness
- audience relevance
- angle originality and diversity
- specificity and usefulness
- brand/positioning fit
- human/conversational quality
- hook strength without clickbait
- carousel narrative progression
- caption complementarity
- CTA fit
- talking-head naturalness and consistency
- practical showcase guidance

A successful test is not merely valid JSON or a 200 response. Outputs must be manually reviewed for usefulness and distinctiveness. Never claim guaranteed reach, virality or conversion.

## 13. Explicitly deferred

- Project URL, image, screenshot, document and GitHub ingestion pipeline (Phase 4).
- Full content pillars, content strategy and content calendar (Phase 5).
- Social account connections, scheduling and publishing (Phase 6).
- Analytics and performance learning loop (Phase 7).
- Actual video, voice and scene generation/rendering (Phase 8).
- Production deployment verification deferred from Phase 2.

## 14. Definition of done

A user can start with a manual idea, ask Workbeam for ideas, or select an owned research opportunity; choose a brand/independent context, audience, platform and objective; discover distinctive angles aligned to what they want to be known for; generate a useful carousel and complementary caption, plus an optional matching talking-head script and presentation guidance; understand the reasoning and evidence; edit, regenerate, approve, save, duplicate and reopen content; and do so without accessing another user's data.

Provider usage is recorded, malformed outputs and provider errors are handled, all required automated tests pass, manual quality scenarios are reviewed, and the repository documentation contains exact validation evidence.


## 15. Owner-approved Content Studio expansion — provider selectors, human voice and carousel visuals

This addendum extends Phase 3; it does not replace the existing content workflow.

### 15.1 Gemini/OpenAI provider selection

The user's requested "AI switch" means choosing the AI provider, not enabling or disabling AI. The product must support **Gemini** and **OpenAI**.

- Provide an account-level default provider preference.
- Provide an optional provider override for each AI-assisted operation: idea discovery, carousel copy, caption, hashtags, talking-head script, AI-assisted editing and carousel visuals.
- Every AI action must show its effective provider and model. An operation without an override inherits the account default.
- On the initial Create Content screen, place the provider selector in a dedicated, prominent panel immediately below the page hero—not buried among secondary brief fields. On saved-draft screens, visibly label the provider selector beside each implemented AI regeneration action.
- The server validates provider choices against administrator-enabled providers and available credentials. A disabled or unconfigured provider must produce a clear error; it must never silently switch to another provider.
- Text and image generation are separate modalities. Each must use a provider implementation that supports the requested output.
- Persist the effective provider/model on generation jobs and resulting content/usage metadata so later preference changes do not rewrite historical attribution.
- API keys remain in server-side environment/configuration and are never exposed in templates or client-side JavaScript.
- The existing site-level `AIProviderSettings` remains the administrator's provider-availability control. Per-user preferences determine the user's default and operation overrides within that allowed set.

### 15.2 Human-angle caption and hashtag contract

Caption generation should sound like a thoughtful person speaking to a real audience, not a generic marketing template. Prompt inputs should include:
- a concrete audience tension, everyday situation or recognizable friction;
- a clear point of view and why the author cares;
- a specific example or practical implication when supplied by the user or supported by evidence;
- natural rhythm, varied sentence length and plain language;
- a useful takeaway and a proportionate CTA;
- no invented first-person experience, personal anecdotes, client outcomes or statistics.

The caption must complement the carousel rather than repeat slide copy. Users can edit it manually and regenerate it independently using the selected effective provider.

Hashtags are structured data, grouped by niche/topic, audience/community, industry, brand and platform/context. Every suggestion records its provenance. Use explicit provenance values such as `ai_suggested`, `research_supported` and `platform_validated`. Existing ResearchFinding context can support topical relevance, but it is not evidence of hashtag volume, reach or popularity. Do not display popularity scores or claim a hashtag is trending unless a real platform/analytics source is integrated and the metric, source and observation date are retained.

### 15.3 Carousel visual engine

Carousel artwork is a separate asynchronous provider operation, not a side effect of text generation. The visual job should:
1. use the approved slide message and visual direction;
2. apply one shared art-direction profile across the carousel (palette, visual style, lighting, composition, aspect ratio and brand identity where available);
3. generate one visual asset per selected slide;
4. persist job state and per-slide asset metadata;
5. support retry and individual-slide regeneration without changing slide copy or unrelated assets;
6. display previews and allow the user to replace or remove an image;
7. export the completed slides as image files and a downloadable bundle when export is implemented.

Do not ask an image model to typeset exact slide copy. Render heading/body text deterministically as a separate compositing step (HTML/CSS renderer or Pillow) so spelling, line breaks, brand fonts and contrast remain reliable. The generated visual should be the background/illustration/photo layer, not the authoritative text layer.

Use the existing Huey queue for visual generation. Store image bytes through a verified storage backend. Current settings use local `MEDIA_ROOT`; Cloudinary configuration and storage are commented out, so production-ready remote persistence must be explicitly configured and tested rather than assumed. Record provider/model, prompt version, output dimensions, asset status and safe error state. Do not store base64 image payloads in JSON fields.

### 15.4 Provider and cost safeguards

Image generation is a separately billable provider operation. Require an explicit user action to generate visuals, show the number of slides and expected generation scope before enqueueing, prevent accidental duplicate submissions, and record usage/cost metadata when reliable pricing data is available. Do not invent a cost estimate. Permit text-only carousel creation without generating any images.

Use current provider API documentation and supported model IDs at implementation time. The existing text provider classes are not image-generation implementations and must not be treated as such.

### 15.5 Implementation order and acceptance

1. Add per-user provider defaults and operation override storage with server-side resolution and validation.
2. Add account AI settings UI and expose the effective provider beside each AI action.
3. Persist provider/model selection on content-generation jobs, drafts and usage events; pass the selected provider through initial generation and each regeneration endpoint.
4. Improve caption prompt/validation and add structured hashtag suggestions with honest provenance.
5. Add the image provider abstraction, asset persistence, queued jobs, retry/error handling and per-slide regeneration.
6. Add visual previews, per-slide controls and deterministic text overlay/export.
7. Add regression tests for preference inheritance, override precedence, disabled/unconfigured providers, no cross-provider fallback, ownership, usage attribution, asset persistence, partial regeneration and no data loss.
8. Complete local storage and production storage configuration tests, full Django suite, CI, and desktop/mobile browser acceptance.

Do not describe provider selection or image generation as complete until the UI, actual provider calls, persisted attribution and real browser workflow are verified.


## 16. Brand-aware research selection, guided brief inputs and approval snapshots

- Research evidence shown in the content brief must be relevant to the selected brand. With no brand selected, completed findings are organized by the brand attached to their Research Session; independent findings are grouped separately.
- The server-side ResearchFinding queryset must enforce the same selected-brand constraint as the UI. Client-side filtering is a usability enhancement, never an authorization or integrity boundary.
- The content brief should use structured options for common preferences (including tone), while retaining custom values for distinctive audiences, voices and positioning.
- Provider configuration and AI actions must remain readable in light and dark themes through Workbeam design tokens rather than hard-coded light-only colors.
- Approved content is a preserved snapshot. Building around a different angle from an approved record creates a new draft with copied research-source links; it must not overwrite the approved package or status.
- Manual edits, section regeneration, full-package regeneration and angle rebuilding on approved records create a separate editable draft with copied research-source associations. The approved source remains immutable.


## 17. Visual Content Studio interaction

- The brief experience should use interactive choice cards/chips for common structured preferences rather than exposing every selection as a plain dropdown. Server-side Django fields remain authoritative for validation and persistence; the visual controls are progressive enhancement.
- A generated carousel should be reviewed as a slide-by-slide workspace: a prominent slide card, previous/next navigation, selectable slide thumbnails, progress/count, and a detail panel for the selected slide's visual direction.
- The first iteration is a deterministic text-based visual preview. It does not generate images, export final social graphics or claim platform-specific rendering fidelity.
- Acceptance includes responsive layout, keyboard access, light/dark theme support, reduced-motion support, no-JavaScript fallback and tests for the rendered controls.


- The create workspace includes a live summary of the brief that updates as the user changes topic, brand, evidence and creative preferences. Suggested choices remain open-ended: users may supply values beyond the preset list.

## 18. Simple-English and hook-first content quality

- All generated content should use simple, everyday English that a broad audience can understand on the first read. Prefer familiar words, short sentences and active voice. Explain necessary technical terms plainly and avoid jargon, academic/corporate language and filler.
- In carousel and combined formats, slide 1 is the hook. Its heading must exactly match the package hook. The hook should be specific, engaging and curiosity-building without unsupported claims, exaggerated promises or empty clickbait.
- Slide 1 body should deepen the hook; slide 2 should pay off its promise; each later slide should add a useful new step, example, proof point or action and contribute to a coherent story.
- Validation normalizes the first slide heading to the package hook so the hook cannot remain detached from the actual carousel opening. Prompt and normalization behavior require regression tests plus review of real provider outputs.


## Carousel visual generation and composition

The Content Engine includes a separate image-generation workflow using Gemini and OpenAI image adapters. Per-slide Huey jobs store provider/model snapshots, shared art direction, independent source artwork and final composed PNGs. Pillow composes the editable slide copy over each background at 1080 × 1350. Manual text edits recompose from the saved source image locally; visual-direction changes or AI carousel/angle rebuilds mark old assets stale and prevent export until regenerated. Users can regenerate individual slides, upload replacements, remove assets, preview the result and export available PNGs as a ZIP.

Media uses local filesystem storage in development. Cloudinary is enabled only when all required credentials are configured. Vercel image operations are blocked without durable storage. Provider-specific billing is not estimated without account-specific pricing information.

Acceptance still requires the newest CI run, local Windows tests, real Gemini/OpenAI image smoke tests, browser walkthroughs, and production Huey/Cloudinary verification.


## 19. Human-angle quality and AI-efficiency upgrade

### Editorial quality contract
- Start from a recognizable audience moment, not a broad topic or a forced emotional phrase.
- Identify a specific friction, decision, misconception, ambition, trade-off or unanswered question and build a defensible point of view around it.
- Pay off curiosity with useful explanation, a practical next step or a memorable insight.
- Use concrete details only when they come from the user's brief, Brand Brain or traceable research.
- Never fabricate first-person experience, customer stories, testimonials, quotes, outcomes, statistics or vulnerability. Invite the user to supply a real story or show a clearly marked placeholder when that would materially improve the content.
- Keep emotional language proportionate and respectful. Relatability should come from recognition and usefulness, not stereotypes, shame or manufactured drama.
- Read hooks and scripts aloud mentally: natural rhythm, varied sentence length, plain language, no stock AI transitions, fake urgency or empty engagement bait.
- Perform a silent editorial pass for audience recognition, angle specificity, progression, payoff, factual honesty and spoken naturalness. Do not expose an invented quality score.

### AI usage principles
- Keep text generation and image generation separate. Text-only creation must remain useful without generating images.
- Image generation requires an explicit user action and a clear slide count/provider/model scope. Editing slide text should recompose from the saved background locally and must not call the image provider.
- Avoid automatic regeneration, duplicate submissions and regeneration of unaffected slides. Preserve per-slide retry and stale-asset rules.
- Record actual provider usage wherever metadata exists. Calculate cost only when model-specific rates and usage fields are reliable; show “not available” rather than guessing.
- Keep reusable prompt instructions stable and measure cached-token telemetry where the provider supports it. Do not assume caching savings or transfer one provider's caching feature to another provider.
- Add quotas only with explicit, documented policy (period, included usage, enforcement, reset, admin override and user messaging). Never silently change provider/model or truncate user output to conceal cost.

### Evaluation
Evaluate real outputs across technical education, small-business marketing, product education, personal/project lessons and evidence-backed topical explainers. Score audience recognition, specificity, originality, clarity, emotional honesty, usefulness, narrative progression, voice naturalness and factual integrity. Compare multiple briefs and providers; do not infer quality from valid JSON or one attractive sample.

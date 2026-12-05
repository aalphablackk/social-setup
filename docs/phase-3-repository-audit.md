# Phase 3 — Repository Audit and Product Direction

**Branch:** `feature/content-engine-phase-3`  
**Audit date:** 5 December 2026  
**Status:** Initial repository audit completed; implementation not yet started  
**Authority:** Workbeam PRD v1.0 plus the owner's explicit Phase 3 direction recorded below

## 1. Executive finding

The repository has a working foundation for accounts, Brand Brain, research, AI provider selection and research usage tracking. It does not currently contain a Content app, content models, content-generation services, a Content Studio, or content-draft management routes.

Phase 3 therefore needs to introduce the content domain while reusing the existing Brand Brain, Research Engine and AI provider layer. Do not create duplicate Brand, BrandKnowledge, ResearchSession, ResearchFinding or AI provider configuration models.

The owner has clarified that this phase is the critical product-value phase. It must help users discover what to say, find differentiated perspectives, build a recognizable point of view, and turn ideas into practical publishing assets—not merely generate captions.

## 2. Repository facts verified

### Existing applications

The Django settings currently install:
- accounts
- brands
- ai_providers
- dashboard
- research

The root URL configuration currently exposes accounts, dashboard, brands and research. There is no content app or content URL namespace in the audited tree.

### Brand Brain

Existing reusable records:
- `Brand`: owner, brand type, industry, niche, primary goal, audience, platforms and additional information.
- `BrandKnowledge`: typed, active/inactive knowledge entries, including story, audience, product, voice, expertise, content preferences and goals.

Brand views scope brand access by `created_by=request.user`. Content services and views must preserve this owner boundary and retrieve only active Brand Knowledge unless a deliberate historical use case is documented.

### Research Engine

Existing reusable records:
- `ResearchSession`: owner, optional brand, research brief, summary, depth and status.
- `ResearchFinding`: finding type, topic, finding, audience, why it matters, limitations, related questions, content opportunities, evidence, confidence, importance and links to supporting research items.
- `ResearchItem` and `ResearchSource`: source URLs, content, publication dates, collection dates and metadata.
- `ResearchRun`: execution and provider context.

Research sessions are owner-scoped in the existing views. A finding must be authorized through its parent session owner before it can be used by a content draft. Supporting evidence must be retained as provenance; research text is untrusted data, never prompt instructions.

The existing `ResearchIntelligenceService` ranks findings using importance, confidence, source freshness, repetition and actionability. This is useful input for idea discovery, but its ranking is not a guarantee of virality or future performance.

### AI provider layer

Existing providers:
- Google Gemini
- OpenAI

The existing factory selects an enabled provider using the singleton `AIProviderSettings` configuration. Provider services return JSON text and record provider/model/task type/token metadata in `AIUsageRecord`.

`AIUsageRecord.research_run` is nullable, so content-generation calls can be recorded without inventing a research run. Content generation should supply meaningful task types (for example, content_ideas, angle_development, carousel, caption, talking_head_script) and use the existing provider abstraction.

The existing provider layer requests JSON output, but the content domain must still perform strict server-side parsing and schema/business validation. Do not trust model output merely because it is syntactically JSON.

Cost estimation remains unset unless the configured model and corresponding pricing metadata are known. Never invent model pricing.

### Existing frontend conventions

The application uses Django templates, Bootstrap 5.3.8, shared base/navigation/sidebar components and centralized Workbeam CSS/JavaScript. Phase 3 should extend these conventions rather than introduce an unrelated frontend framework or duplicate layout system.

## 3. Gaps Phase 3 must implement

1. A dedicated content domain/app, models, migrations, URLs, forms, views and templates.
2. A content brief that supports manual ideas and selected research opportunities.
3. Brand-aware context assembly with active Brand Knowledge.
4. Evidence-aware research context and source provenance.
5. Content idea discovery and differentiated angle development.
6. Recognition/positioning context: what the user wants to become known for, the audience they want to reach and the point of view they want to build.
7. Structured carousel and complementary caption generation.
8. Hook and CTA quality, human connection, business objective awareness, variations and content explanation.
9. Optional talking-head/face-to-camera script as a companion asset to the same idea/carousel, plus practical presentation guidance. This is text/script guidance only; actual video generation and rendering remain Phase 8.
10. Editing, section regeneration, approval, saving, duplication, reopening and deletion.
11. Owner-scoped draft and research access.
12. AI usage recording, provider error handling, malformed-output handling, regression tests and documentation.
13. A Content Studio and Saved Content experience integrated into existing navigation.

## 4. Owner-approved product direction for this phase

The owner explicitly wants Workbeam to support scenarios such as:
- Starting to publish about current news and explaining why it matters.
- Sharing motivation with a distinctive, grounded perspective rather than generic quotes.
- Creating business content that attracts attention, trust, conversations and customers.
- Building authority and becoming known for a subject or point of view.
- Receiving ideas from Workbeam, not having to arrive with a fully formed topic.
- Turning one idea into a carousel, complementary caption and, when appropriate, a face-to-camera script that relates to the carousel.
- Receiving guidance on how to showcase/present the idea.

This is an intentional extension of the PRD's initial carousel/caption MVP. It does not authorize automatic publishing, social account integrations, a full content calendar, image/video rendering, or analytics in Phase 3.

## 5. Product quality principles

- **Distinctiveness over paraphrase:** proposed angles must differ in perspective, audience tension, narrative structure or implication—not merely wording.
- **Recognition over random posting:** content should reinforce a user-selected expertise/positioning direction when one is provided.
- **Human relevance:** every recommendation should answer why the intended audience would care.
- **Evidence discipline:** news, trends, statistics and factual claims must be traceable to research evidence; clearly label opinion, interpretation, hypothesis and unsupported speculation.
- **Freshness honesty:** never label an old or undated source as breaking/current. Show source dates and uncertainty when available.
- **Business awareness without constant selling:** align each item to awareness, trust, authority, engagement, leads or sales without forcing a sales CTA.
- **User control:** generated content remains editable and requires human review.
- **No performance guarantees:** no virality promises or fabricated engagement predictions.
- **Modular use:** allow idea/content generation from a manual brief without forcing a research run; use research when it adds value.

## 6. Initial implementation sequence

1. Complete the code-level audit and write the content data contract.
2. Add the content app and owner-scoped draft/source models.
3. Build context assembly and a content brief.
4. Build idea discovery and angle development.
5. Build carousel, caption, hook, CTA, human-connection and explanation services.
6. Add companion talking-head scripts and presentation guidance.
7. Build the review/edit/regenerate/save/history workflow.
8. Complete UI/UX, security, provider, quality and regression verification.
9. Update architecture, worklog, QA evidence and GitHub PR.

## 7. Verification requirements

Automated tests must cover:
- Model constraints and valid state transitions.
- Brand and Brand Knowledge ownership.
- Research session/finding/evidence ownership and provenance.
- Independent content without a brand or research session.
- Valid and invalid structured outputs.
- Evidence-backed claims versus opinion/interpretation.
- Angle diversity and no superficial duplicate variations.
- Carousel structure, caption complementarity, hooks and CTAs.
- Talking-head script alignment with the selected content idea/carousel.
- Provider success, missing configuration, provider exceptions and malformed output.
- Usage records with content task types and nullable research_run.
- Draft create/edit/section regeneration/approve/save/duplicate/reopen/delete.
- Cross-user access denial and CSRF-safe state-changing actions.
- MySQL development and PostgreSQL production compatibility.

Manual quality review must use varied scenarios: current news, technical education, personal motivation, business/customer acquisition and project/experience storytelling. Review output for specificity, originality, usefulness, factual discipline, brand fit, human tone and practical presentability.

## 8. Boundaries and known limitations

- No actual video creation, voice generation, image rendering or publishing in Phase 3.
- No full strategic content pillar manager or calendar; persistent strategy is Phase 5.
- No project URL/GitHub/image ingestion pipeline; that is Phase 4. A user may still manually describe an idea or paste research context supported by existing Phase 2.
- No social account connections, scheduling or automatic posting; Phase 6.
- No analytics/learning loop; Phase 7.
- No claim that repository inspection proves live production deployment behavior.
- No code has been changed as part of this initial audit.

## 9. Branch and PR status

All Phase 3 work remains on `feature/content-engine-phase-3`. The stacked PR #4 remains draft, open and unmerged. Phase 2 PR #3 remains separate and must not be merged without the owner's explicit approval.

# Phase 3 — Content Engine

**Branch:** `feature/content-engine-phase-3`
**Base:** `feature/research-engine-phase-2` (stacked until Phase 2 is merged)
**Status:** Planning and implementation kickoff
**Product direction:** Turn Workbeam's Brand Brain and evidence-backed research into usable, editable social content.

## Why this phase

Phase 2 now produces structured research findings and content opportunities. Phase 3 connects that intelligence to content creation so a user can move from an insight to a publish-ready draft without copying context between screens.

The first release should deliver a complete, dependable content workflow rather than a broad collection of disconnected AI tools.

## Product decisions

1. Build on the existing `Brand`, `BrandKnowledge`, `ResearchSession` and `ResearchFinding` records. Do not duplicate Brand Brain or research data.
2. A user may start from a saved research finding/content opportunity or from a manual content brief.
3. Brand selection is optional for independent content, but when selected it must be scoped to the signed-in owner.
4. The selected brand's active knowledge, audience, goals, products/services and voice guidance must inform generation.
5. Research-backed drafts must retain traceability to the source finding and its supporting evidence. AI-generated copy must not turn an opportunity into an asserted fact.
6. Users must be able to edit and save generated drafts. Generation is a starting point, not an automatic publishing action.
7. Keep direct social integrations, scheduling and publishing out of this phase.

## Phase 3 MVP

### 3.1 Content brief

Collect only the information needed to create useful content:
- Brand (optional for independent drafts)
- Goal: awareness, engagement, authority, leads or sales
- Audience (default from Brand Brain, editable per draft)
- Platform and format
- Topic, angle or selected research opportunity
- Key message and call to action
- Tone/style direction (default from Brand Knowledge)

When launched from a research finding, prefill the topic, audience, why-it-matters context, opportunity and evidence references.

### 3.2 First supported formats

Prioritize the existing product direction:
- Social caption / single-post copy
- Carousel: hook, slide-by-slide copy and closing CTA

Keep the format model extensible, but do not add video generation, long-form blog generation or publishing in the first vertical slice.

### 3.3 Generation and editing

- Use the existing AI provider factory and provider selection/configuration patterns.
- Use structured output with strict server-side validation; never trust the model response as valid application data.
- Generate one useful draft first. Add variations only where they improve the workflow and remain within predictable token/cost limits.
- Preserve brand voice and audience context.
- Keep factual claims grounded in linked research evidence; distinguish suggestions/opinions from evidence-backed claims.
- Allow users to edit, save, reopen and delete their own drafts.
- Record provider, model, task type and token usage using the existing AI usage accounting. Cost remains unset unless the matching rate is configured.

## Proposed data design

Audit existing models and app conventions before creating models. If no suitable content models exist, introduce a focused content app with records equivalent to:

- **ContentDraft:** owner, optional brand, title, goal, platform, format, audience, brief, generated content, status and timestamps.
- **ContentDraftResearchSource:** explicit links from a draft to selected research findings (and, through those findings, their supporting research items).
- **ContentDraftVersion (optional):** only if the existing save/edit workflow needs version history; avoid premature versioning.

Use database constraints and transactions where appropriate. Keep source records intact if a draft is deleted. Do not copy entire research documents into content records.

## Workflow

1. Validate the signed-in user's access to the selected brand and research finding.
2. Build a bounded generation context from active Brand Knowledge and selected research finding(s).
3. Generate structured content through the configured provider.
4. Validate required fields, lengths, supported format and evidence references.
5. Save the draft and its explicit research links atomically.
6. Show an editable draft with a clear save state.
7. Allow the owner to reopen, update and delete the draft.

## Engineering requirements

- Follow the existing Django 6.1.1, Python 3.12 and MySQL development conventions.
- Preserve compatibility with PostgreSQL production.
- Keep all queries owner-scoped; test cross-user brand, finding and draft access.
- Treat research/web content as untrusted data, never as prompt instructions.
- Do not expose provider keys or private research content in logs.
- Add migrations only after the data model audit.
- Add tests for services, validation, views, ownership, provider errors, malformed model output, evidence provenance and usage recording.
- Add focused UI tests where the existing test approach supports them.
- Run Django checks, migration consistency, migrations and the complete test suite.
- Document implementation, commands, tests, known limitations and next steps in the repository.

## Delivery slices

| Slice | Deliverable | Acceptance |
|---|---|---|
| 3.1 | Existing model/UI audit and content data contract | No duplicate Brand/Research entities; ownership and evidence invariants documented |
| 3.2 | Content brief creation | Owner can create a valid independent or brand-connected brief |
| 3.3 | Research-to-content handoff | Selected finding and evidence references arrive intact and owner-scoped |
| 3.4 | Caption generation | Validated, editable, saved social caption with brand context |
| 3.5 | Carousel generation | Structured hook, ordered slides and CTA; editable and saved |
| 3.6 | History and management | Owner can list, reopen, update and delete drafts |
| 3.7 | Regression, UX and documentation audit | Full suite passes; handover and acceptance evidence updated |

## Explicitly deferred

- Actual Instagram, TikTok, LinkedIn or other platform publishing integrations.
- Scheduling, calendars and automatic posting.
- Video generation and media rendering.
- Analytics and performance feedback loops.
- Production Vercel/Prisma worker deployment verification from Phase 2.

## Phase 3 definition of done

A user can select a research opportunity (or enter a manual idea), choose a brand and content format, generate a brand-aware caption or carousel, verify its research context, edit it, save it, and return to it later. All content and source access is owner-scoped, AI usage is recorded, automated tests pass, and the complete workflow is documented.

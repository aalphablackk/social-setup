# Research Quality Review — Acceptance Template

Use this template to review real Workbeam research runs. Do not fill it with synthetic examples and do not infer quality from the number of findings.

## Run metadata

- Review date:
- Reviewer:
- Research session ID:
- Research run ID:
- Research title:
- Research brief:
- Connected brand (if any):
- Depth: Quick / Standard / Deep
- Provider and exact model:
- Run completion status:
- Number of queries planned:
- Number of Tavily requests attempted:
- Number of unique evidence items:
- Number of findings:

## Scoring guide

Score each dimension from 1 to 5:

| Score | Meaning |
|---:|---|
| 1 | Poor: materially misleading, unsupported or unusable |
| 2 | Weak: significant gaps or repeated issues |
| 3 | Mixed: useful, but important limitations remain |
| 4 | Strong: reliable for the stated research purpose with minor gaps |
| 5 | Excellent: clear, traceable, well-balanced and directly useful |

Do not average away a critical unsupported claim. A single fabricated or untraceable high-confidence finding is a review failure regardless of the overall score.

## Run-level assessment

| Dimension | Score (1–5) | Evidence and notes |
|---|---:|---|
| Relevance to the actual brief | | |
| Coverage of distinct research angles | | |
| Source quality and authority | | |
| Independence of supporting sources | | |
| Freshness and correct use of publication dates | | |
| Handling of conflicting evidence | | |
| Duplicate / near-duplicate control | | |
| Confidence calibration | | |
| Practical usefulness and actionability | | |
| Clear limitations and uncertainty | | |

## Finding-by-finding review

Create one row per sampled finding. Include the exact claim and source references so another reviewer can reproduce the check.

| Finding ID / topic | Claim supported by the sources? | Supporting source IDs / URLs | Publication dates | Independent domains | Contradictions or limitations | Confidence appropriate? | Decision |
|---|---|---|---|---:|---|---|---|
| | | | | | | | |

For every sampled finding, check:

- Does each cited evidence item actually support the claim?
- Are source URLs and publication dates traceable?
- Are multiple sources genuinely independent, rather than copies of the same report?
- Does the finding distinguish fact, inference and recommendation?
- Is the confidence level justified by the evidence?
- Are important counterexamples, disagreements or limitations acknowledged?
- Is the content opportunity a reasonable implication rather than an invented conclusion?

## Quick / Standard / Deep comparison

Use the same research brief and comparable settings for all three depths.

| Dimension | Quick | Standard | Deep |
|---|---|---|---|
| Useful findings | | | |
| Distinct research angles | | | |
| Evidence diversity | | | |
| Freshness | | | |
| Unsupported claims | | | |
| Duplicate findings | | | |
| Important gaps | | | |
| Reviewer assessment | | | |

More findings or more sources do not automatically mean better research. Deep mode should add meaningful coverage and evidence, not merely more output.

## Critical issues

Record any issue that should block acceptance:

- Unsupported or fabricated factual claim:
- Broken or irrelevant evidence link:
- Misrepresented publication date or freshness:
- High confidence with weak/single-source support:
- Contradictory evidence hidden or ignored:
- Duplicate findings presented as separate signals:
- Research brief or explicit date changed by the planner:
- Other:

## Review decision

- [ ] Pass — no critical issue; output is suitable for the intended research workflow.
- [ ] Conditional — useful, but specific fixes and another review are required.
- [ ] Fail — material reliability or evidence problems make the output unsuitable.

**Required fixes / follow-up tests:**

**Reviewer notes:**

**Reviewed run IDs:**

Do not mark Phase 2 research quality accepted until Quick, Standard and Deep have been reviewed with real outputs and the evidence has been recorded here.

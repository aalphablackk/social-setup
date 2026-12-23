# From a brand to downloadable carousel images

Use this walkthrough to check a complete Workbeam project with a test account. The automated test uses simulated service responses. The manual walkthrough contacts configured providers and may consume quota. Use fictional brand details during verification.

## Before you start

1. Follow the [development setup](../README.md) to install dependencies, configure a test database and apply migrations. Run `python manage.py run_local` for the web process and Huey worker together. For separate terminals, use `python manage.py runserver` and `python manage.py run_research_worker`. Both processes need the same settings and queue. The worker handles research, content and visuals.
2. Enable the intended providers in Django Admin. For the example below, configure `GROQ_API_KEY`, `GROQ_BASE_URL` and `GROQ_MODEL` for text, plus `GEMINI_API_KEY` and `GEMINI_IMAGE_MODEL` for images. Select models accessible to the test account. Provider keys belong in server settings only.
3. For research, configure the HTTPS Agent Reach worker with `AGENT_REACH_API_URL` and `AGENT_REACH_API_TOKEN`. Configure `TAVILY_API_KEY` for fallback. If only Tavily is configured, queries can use it directly after the primary collector is unavailable.
4. Use writable local media storage in development. Vercel requires durable media storage with `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY` and `CLOUDINARY_API_SECRET` on both web and worker. See [queue setup](../README.md) for PostgreSQL deployment.

## Walkthrough

| Step | Action | Check before continuing |
| --- | --- | --- |
| 1. Brand | Sign in, open `/brand/create/` and create **Handover Studio** as an agency in technology. Set its niche to **Project handovers**. | The brand detail page opens under the signed-in account. |
| 2. Brand Brain | Add the voice note “Use short sentences and practical examples.” | The note appears in the brand’s active knowledge. |
| 3. Research | Open `/research/create/`, choose **Research for a brand**, select Handover Studio and enter “Why do teams miss deadlines?” as the brief. Create the session, choose **Quick** and Groq on the detail page and select **Run Research**. | Wait for completion. Open a finding and check its source. Record the run ID. A link without usable text cannot support a finding. |
| 4. Content | Open `/content/create/`. Select the same brand and a completed finding. Use “Better project handovers” as the topic. Choose education, LinkedIn, **Carousel + caption** and Groq. Select **Discover angles & create**. | The queued status page opens. On success it redirects to a draft. Check the chosen angle, brand, research link, caption and ordered slides. Review factual claims against the source. |
| 5. Images | In the carousel section of the draft, choose Gemini and review the displayed model and cost note. Select only slides 1–3, choose an art direction and click **Generate selected visuals**. Once complete, choose **Open Visual Studio**. | The job should progress from queued to running to completed. Open each slide and check that the artwork suits the message, text is legible and no words are clipped. |
| 6. Export | Download one slide and then **Download all slides (.zip)**. | With only the first three slides generated, expect `slide-01.png`, `slide-02.png` and `slide-03.png`. Each should open at 1080 × 1350. The individual download should match its ZIP entry. |
| 7. Reopen | Reload the draft and reopen the files in a new signed-in session. For staging, repeat after a worker restart. | Existing images should still load without another provider call. Compare the job IDs and usage records before and after reopening. |

Research is optional for ordinary briefs. For a shorter run, omit step 3 and leave the finding blank. Current-news briefs flagged by the application require a completed finding with dated evidence from the past 30 days. A script-only draft has no carousel images.

## What happens on failure

| Symptom | Expected behaviour and next check |
| --- | --- |
| `content.W001` / Word export returns 503 | Activate the same virtual environment used for Workbeam and run `python -m pip install -r requirements.txt` from the repository root, then restart both processes. Existing content and PNG/ZIP export remain available. |
| No provider in a selector | Confirm the provider is enabled and the model, server credentials and endpoint are configured. Text and image selections are independent. |
| No research evidence | Check the collector and fallback settings. Empty or unusable Agent Reach results permit fallback. A missing Tavily key adds zero requests. A search that times out counts as an attempt. Completed queries are reused. |
| Groq rejects constrained JSON | Only `json_validate_failed` triggers one immediate retry without `response_format`. Model and messages stay unchanged. Invalid content still fails validation and must leave no draft. |
| Content or visuals remain queued | Check that the worker is running against the same database and queue. For PostgreSQL, run `python manage.py check_research_queue` with runtime settings. This checks queue permissions independently of worker consumption. |
| A temporary provider error occurs | The worker recognises HTTP 429 and 503 even inside a wrapped Requests exception. Jobs allow up to three attempts with 30 and 60 second delays. A normal 400 does not schedule a retry. |
| A slide fails | Check the job, model and storage settings. Retry only the affected slide. A failed regeneration can leave its previous valid image available. Stale or missing images are excluded from the ZIP. |

## Repeatable verification

Run from the repository root with an isolated test database and local media storage.

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test content.test_brand_to_images ai_providers.test_compatible research.test_agent_reach research.tests.WebResearchServiceTests research.tests.ResearchRetryReuseTests --verbosity 2
python manage.py test --verbosity 2
```

[The workflow test](../content/test_brand_to_images.py) submits the Django forms, executes transaction callbacks, verifies the enqueue calls and invokes Huey task bodies locally. It uses synthetic HTTP responses for the research collector and Groq, plus a simulated Gemini SDK response containing a real PNG. It exercises database writes, source links, usage attribution, duplicate delivery, Pillow composition, status polling and ZIP downloads. It also covers failed JSON validation, a terminal HTTP 400 and bounded retries after 429 and 503.

For a release check, record the tested commit, CI run, research run ID, content job ID, visual job ID, slide count and download results. Mark browser behaviour, live provider quality, worker delivery and durable storage separately. Never include credentials, raw prompts or customer data in the verification record.

## Verification record

On 20 December 2026, [GitHub Actions run 50556689190](https://github.com/aalphablackk/social-setup/actions/runs/50556689190) passed on [228b1c7](https://github.com/aalphablackk/social-setup/commit/228b1c7cbc0c27de84b5c1001c4cadfbbb59d5d3). Django checks and migrations passed, all 291 tests passed, and the PostgreSQL queue smoke test passed under the runtime role. The automated workflow opened three 1080 × 1350 PNGs and compared the ZIP entries with the individual downloads.

Live provider output, browser interactions, deployed worker delivery and Cloudinary persistence remain unverified. Use the walkthrough above to record those checks in the target environment.

## Editable document export

On the draft detail page select **Download Word document (.docx)**. It exports the saved hook, caption, CTA, carousel copy, script (if present), hashtags, presentation guidance and attached research evidence. Images remain in the PNG/ZIP downloads. No AI provider call is required. Verify Word opens the file and the text matches the saved draft; a different signed-in account must receive 404. The new integration test checks the brand, slide copy and research URL. Check the latest CI for the new result.

## Creator copy and image troubleshooting (23 December 2026)

- For TikTok/Instagram, generation now targets shorter natural copy, one recognizable situation, one concrete example and a satisfying payoff. Unsupported percentages, invented anecdotes and generic article-like language are explicitly discouraged. The model can still produce weak copy: review each draft and use the editor or regenerate after refining the brief. Existing stored drafts are not automatically rewritten.
- Visual prompts describe artwork only; Workbeam overlays the saved copy. Prompt excerpts are bounded to stay within Cloudflare's configured request limit.
- Each failed slide now shows a safe, actionable category: credentials/model access, quota/rate limit, provider outage, invalid image, layout or storage. Check the job and worker log for the underlying cause. Never paste credentials or raw request details into support messages.
- Explicit Pollinations jobs defer at the local cooldown without contacting the provider, preserve completed slides, and resume the next unfinished slide. With no progress, cooldown retries are bounded. Other providers retain existing retry/fallback rules. No paid fallback was added.
- Live provider and editorial quality acceptance still require the owner's configured environment. Test one image first, then a multi-slide job, and verify completed slides remain downloadable.

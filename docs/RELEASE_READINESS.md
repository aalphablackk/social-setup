# Workbeam release gates — 20 December 2026

Branch: fix/workbeam-brand-to-images, derived from integration/workbeam-full-workflow (PR #6). Do not merge or deploy until approved. Baseline fdc804bf passed run [50556958920](https://github.com/aalphablackk/social-setup/actions/runs/50556958920), 291 tests and PostgreSQL queue smoke. New commits require independent CI evidence.

| Stage | Evidence and outstanding acceptance |
| --- | --- |
| 1. Workflow | Existing mocked brand/research/content/image/ZIP test extended to read Word output and research URL. Owner, anonymous and wrong-method document tests added. Word contains editable copy, not embedded images. New CI pending at time of writing. |
| 2. Providers | Existing bounded Groq retry and Tavily accounting fixes retained. Exception traversal now handles implicit context and cycles; regression tests added. Live model availability and quotas unverified. |
| 3. UX | Source audit of template and JS: status polling stops on expired/denied/missing sessions; theme storage errors no longer disable other controls. Word download visible in draft actions. Rendered viewport and keyboard checks pending. |
| 4. Operations | Static audit of settings, queue, worker, Vercel config and storage. Downloads use private no-store. Production checklist below; no runtime credentials inspected. |
| 5. Live | Blocked: no authorized staging URL/account and provider budget confirmation. Never use production customer data or make chargeable requests without approval. |
| 6. Release | Draft PR against integration branch (not main); review dependency order. Do not merge or deploy. |

## Production gate
- DEBUG=False, strong SECRET_KEY, explicit ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS, secure cookies, HTTPS redirect with trusted proxy, run manage.py check --deploy and resolve warnings. Review HSTS rollout before enabling.
- PostgreSQL direct/admin migration connection; separate pooled runtime role with DML and sequence rights but no schema CREATE. Initialize queue, run check_research_queue, start worker with shared database and queue. Verify jobs advance, restart recovery, logs and no duplicate charges.
- Cloudinary credentials on web and worker, verify upload, open/download, delete and restart persistence. Existing MediaCloudinaryStorage may expose publicly accessible asset URLs; owner-scoped views alone do not establish private storage. Verify access with a logged-out browser; if public, migrate to private/authenticated delivery before accepting confidential brand material.
- Review external CDN integrity/CSP, dependency audit, backup and restore, secret redaction, retention, email and monitoring. Existing CI does not prove these.
- Confirm provider allowlists, exact model availability, quotas and paid fallback policy. Do not trigger live calls until authorized. Use fictional test data.

## Browser acceptance matrix (not yet executed)
At widths 360, 390, 768, 1024 and 1440 check registration/login, sidebar, dashboard, brand form/brain, research run and findings, content creation, polling, draft, visual studio and downloads. Check horizontal overflow, keyboard focus, contrast, touch controls, loading states, duplicate submission, back navigation, expired sessions and network reconnect. Test both themes. Record screenshots and tested commit. Source review is not a visual pass.

## Live test evidence
Record staging host, commit, anonymized test account, research/content/visual job IDs, provider names/model IDs and usage delta. Check all steps in BRAND_TO_IMAGES.md, plus Word document, logged-out denial and durable storage after restart. Record pass/fail and errors without secrets. Do not publish any generated content.

## Release decision
Require green CI for latest head, review of upstream PRs, successful staging checks, privacy/storage decision, user approval and rollback plan. Rollback is redeployment of last known-good revision with database compatibility assessed separately; do not run destructive migrations automatically.

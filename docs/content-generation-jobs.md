# Content generation background jobs

Content creation is submitted as a persisted `ContentGenerationJob`. The web request validates the form, stores only the normalized brief and selected database IDs, then enqueues the job after the transaction commits. The Huey worker reloads the brand and research finding with owner and active/completed-state checks before calling the existing `generate_content_package` service.

## Local worker

Run the Django web server and the Huey consumer in separate terminals, using the same virtual environment and environment variables:

```bash
python manage.py runserver
python -m huey.bin.huey_consumer research.queue.huey
```

The local queue is the SQLite file under `logs/research-queue.db`. Production uses the existing PostgreSQL-backed queue configured for Research. Deploy a long-running worker process alongside the web application; a serverless web request alone does not execute queued work.

## Lifecycle and safeguards

- Jobs move through queued, running, completed or failed states.
- The status page polls an owner-protected endpoint and redirects to the saved draft on completion.
- Job payloads contain brief fields and selected record IDs, not provider credentials or copied research text.
- The worker rechecks ownership and research completion before generation.
- Temporary provider/network failures are retried up to three attempts; terminal errors expose a safe message.
- A periodic recovery task re-enqueues stale jobs and marks exhausted jobs as failed.
- The status endpoint is private, uncached and returns no payload or internal exception details.

## Operational notes

The worker must run continuously for jobs to complete. If it is stopped, jobs remain persisted and the recovery task can re-enqueue stale jobs after its recovery threshold. Generation is not cancellable in this iteration. The status indicator reports real queue/job state, not a fabricated percentage or provider-level progress.

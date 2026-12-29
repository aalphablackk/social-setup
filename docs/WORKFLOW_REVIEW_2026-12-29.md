# Workbeam — integrated journey review (29 December 2026)

Review branch: `fix/workbeam-final-journey`, based on current
`staging/workbeam` at `cd3fcaa`. The previous PR #8 commit
`f98a6b7` was cherry-picked onto current staging; the only conflict
was the historical worklog, and both entries were preserved. This carries
the later Word dependency, editorial and carousel-recovery fixes forward.

## What changed

- The dashboard now shows six stages, including content, carousel visuals
  and export. The existing three-step progress indicator is deliberately
  **setup** progress, not a claim that the project is finished.
- Choose one of your active brands, or independent content. Research and
  content are scoped to that selection and their create links preselect
  only a brand belonging to the signed-in user.
- Research, Brand Brain and brand profile are optional for ordinary content;
  the existing requirement for evidence on current-news topics is unchanged.
- Resume the latest pending or failed generation request in the chosen
  workspace; opening the request is read-only and never triggers another
  provider call. Saved non-archived drafts are also available for review.
- The visual stage shows the number of current, non-stale saved image
  records, and the current job status. The visual studio and export
  endpoints still check real file availability. Script-only drafts skip
  images. An export link never marks a draft published.
- All prior status polling and partial/missing-file export improvements
  are included. No new paid provider, external connection or database
  migration is introduced.

## Test it locally

Use the **existing local checkout and your existing configured environment**
(no credentials in Git).

```cmd
git fetch origin
git switch --track origin/fix/workbeam-final-journey
.venv\Scripts\activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py run_local
```

If a local branch already exists, use `git switch fix/workbeam-final-journey`
then `git pull --ff-only`. If this is a fresh checkout, follow the
Windows database/environment setup in [README](../README.md).

Open `http://127.0.0.1:8000/`, sign in to a test account, and visit your
dashboard. Follow the complete [brand-to-images walkthrough](BRAND_TO_IMAGES.md)
with a fictional test brand. Specifically confirm:

1. The brand selector shows only your active brands plus independent content.
2. A brand's research creation and content creation screens are prefilled
   with the selected brand. You can still choose another owned brand.
3. Returning to the dashboard while generating opens the saved queued/running
   job. A failed job can be reviewed without silently restarting it.
4. After successful generation, content is marked "Draft saved"; the visual
   stage links to the same draft. It reports partial/stale visuals as incomplete.
5. After artwork generation, open the individual images and ZIP, then
   download the Word document. Existing files are not regenerated on refresh.
6. A script-only draft clearly says images are not needed. A newly selected
   brand cannot see another brand's draft or visual counts.
7. Repeat at 320, 390 and 1280 px, including reduced-motion, and confirm
   labels, buttons and content remain legible.

## Acceptance limits

Automated tests exercise Django request routes, provider/worker logic with mocked
service responses, saved drafts, dashboard continuation and artifacts; they do
not establish visual quality, external provider credentials, real provider
quotas, deployed worker delivery or durable Cloudinary storage/privacy. These
remain separate live acceptance gates. Do not merge or deploy this branch
until the owner has checked it and those release gates have been met.

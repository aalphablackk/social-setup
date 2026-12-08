# Research Detail Layout and Execution Investigation

## Scope
Address the broken desktop layout visible on the Research detail page and record the execution failure observed during the AjoCircle market research run.

## Findings
- The research detail header uses a desktop flex layout with the title/brief/depth section beside the provider and run controls.
- The run-controls column did not have a constrained width, while the heading column was allowed to shrink. This produced the extremely narrow title wrapping and overlapping appearance shown in the reported screenshot.
- The run error shown in the screenshot is a user-friendly generic temporary-service message. The run service already logs the underlying exception with a stack trace, and the task layer retries selected transient failures up to three attempts with a 30-second-per-attempt delay.
- The screenshot alone does not reveal the underlying provider/search exception. Provider connectivity status is not proof that a complete research run can succeed.

## Change
- Added a responsive grid for the desktop research header: flexible content column plus a bounded 280–360px action column.
- Explicitly constrained the heading, provider selector, form and error alert to their intended columns.
- Kept a single-column layout on mobile and allowed long research titles to wrap naturally.

## Verification
- Source-level inspection completed for the research detail template, research views, run service and background task.
- Automated tests and a browser visual check have not been run from this GitHub-only editing session.
- The next runtime verification should retry the existing AjoCircle research after checking the deployed worker logs for the underlying exception. Confirm both the provider selected and whether failure occurs during planning, web collection or analysis.

## Important limitation
This layout fix does not claim to resolve the research execution failure. That requires the actual exception from the deployed worker logs or a reproduced local run.

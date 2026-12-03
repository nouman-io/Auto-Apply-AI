# Resume or LinkedIn profile search

1. In Plugins, connect LinkedIn. Browser Sign-In needs a desktop on the machine running the backend; complete any verification there yourself.
2. For resume search, upload a resume in Profile.
3. In Opportunities, click Find Jobs and select My resume or My LinkedIn profile.
4. Search uses enabled connectors. Queries and match reasons use the selected candidate source. The uploaded resume and saved preferences remain intact.

LinkedIn profile mode reads the signed-in member's own headline and available About, Experience, Education, Skills and Projects sections once per search. It uses deterministic extraction and fast rule-based discovery matching. AI provider configuration remains available for other features such as cover-letter generation. The extraction currently recognizes English section headings. Missing or expired sessions require reconnection; unsupported profile layouts fail clearly. A valid session is required for LinkedIn job searches; errors do not silently switch to guest results.

New sessions are saved under `CONNECTOR_SESSION_DIR` (default `.private/connector-sessions`, relative to the backend process directory), outside public uploads. Reconnect older accounts to replace legacy upload-directory sessions. LinkedIn connection no longer saves the password. Existing historical credentials/session files are not automatically migrated or deleted.

`POST /api/v1/search/trigger` now requires `{"search_basis":"resume"}` or `{"search_basis":"linkedin"}`; optional query and country overrides remain supported. Missing/invalid choice returns 422, missing resume 400, missing/expired LinkedIn session 409, and unreadable profile 422/502. Matching reasons record which source was used. Live LinkedIn selectors and account access still require a manual authenticated check; fixture tests do not establish live compatibility.

## Connection completion and long searches

The UI uses `POST /api/v1/users/connectors/linkedin/start` and `POST /api/v1/search/start`. Both return HTTP 202 with an operation ID immediately. `GET /api/v1/tasks/{id}` reports running, completed (with result), or failed (with an actionable error). Repeated starts while the same operation is running reuse its ID. This avoids holding one HTTP request open through browser verification or job discovery. The older synchronous routes remain available for compatibility.

Interactive LinkedIn sign-in waits up to three minutes for authentication. After the connection is committed, the sign-in browser returns to the configured `FRONTEND_BASE_URL` at `/plugins?linkedin_connected=true`; the original Plugins tab also refreshes when polling completes. The temporary sign-in browser closes when its page closes or after five minutes.

These operation records are bounded, process-local development state. Server restarts lose pending status, so refresh Plugins/jobs before retrying after a restart. They do not provide a durable multi-worker queue. No application submission occurs during job search.

## Application forms and live activity

Search and single-job apply show animated activity with elapsed time and actual backend stages. Reduced-motion preferences disable the animation. Single-job apply uses `POST /api/v1/auto-apply/apply-one/start` and the existing owner-scoped task status endpoint.

LinkedIn applications open the Easy Apply dialog before filling known candidate fields and a resume, then handle Next and Review steps. Unknown required answers, security checks, and employer-site applications offer manual continuation. A Submit click alone never establishes success: an explicit confirmation is required. An unconfirmed submission is marked `Submission unknown`; check the portal before retrying. `Needs review` records do not consume daily quota or mark a job applied. Unknown submissions remain counted and blocked from automatic retries.


## Combined matching

The third source choice, **Both · Resume + LinkedIn**, requires an uploaded resume and a connected LinkedIn session. It merges skills, experience, education and projects into a temporary candidate snapshot, removes exact duplicates (case-insensitive for skill strings), and includes career focus from both sources. It never overwrites either source or the saved preferences. API requests use `search_basis: "both"`. This setting guides discovery and matching; applications still attach the uploaded resume. The activity indicator uses the existing AutoApply logo.

## Focused discovery and search controls

- Select at least one country in the search composer. Saved profile countries prefill the composer; changes there apply to that search. Empty or unsupported selections return an actionable error and never default to the US. Jobs need country evidence in the listing location; a query country alone is not evidence.
- The shortlist contains at most 20 owner-matched jobs with an estimated fit of at least 30%. It excludes known closed/expired jobs, known posting dates older than seven days, and reported applicant counts of 100 or more. Source checks older than six hours and legacy records without a check timestamp are hidden until rediscovered. A new successful search replaces the prior shortlist for its searched countries.
- Unknown posting dates and applicant counts are explicitly labelled. These values are never invented; the filters cannot establish freshness or low competition when the provider does not report them. Counts such as “first 25 applicants” are not treated as exact counts. Live provider metadata and layouts still require account-specific verification.
- Discovery uses one focused query per country (two in Both mode), up to two simultaneous searches, six candidates per source call, a 20-second source deadline, and a 40-second discovery budget. Browser cleanup can add a little time; profile extraction precedes this budget. Partial source checks are identified. Matching evaluates current candidates only, with no per-job LLM calls.
- Search starts close the composer and open an inline conversation with request context, real stages, elapsed time, source checks, errors/partial results, and a Stop control. `POST /api/v1/tasks/{id}/cancel` cancels an owner’s discovery task and its child source tasks. Apply operations cannot be cancelled through this route.
- The fixed-query background scheduler is disabled by default. Set `SEARCH_SCHEDULER_ENABLED=true` only when scheduled searches are intended; it reads each user's saved countries and resume focus.

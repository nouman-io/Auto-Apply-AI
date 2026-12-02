# Resume or LinkedIn profile search

1. In Plugins, connect LinkedIn. Browser Sign-In needs a desktop on the machine running the backend; complete any verification there yourself.
2. For resume search, upload a resume in Profile.
3. In Opportunities, click Find Jobs and select My resume or My LinkedIn profile.
4. Search uses enabled connectors. Queries and match reasons use the selected candidate source. The uploaded resume and saved preferences remain intact.

LinkedIn profile mode reads the signed-in member's own headline and available About, Experience, Education, Skills and Projects sections once per search. It uses deterministic extraction; optional configured AI matching still applies. The extraction currently recognizes English section headings. Missing or expired sessions require reconnection; unsupported profile layouts fail clearly. A valid session is required for LinkedIn job searches; errors do not silently switch to guest results.

New sessions are saved under `CONNECTOR_SESSION_DIR` (default `.private/connector-sessions`, relative to the backend process directory), outside public uploads. Reconnect older accounts to replace legacy upload-directory sessions. LinkedIn connection no longer saves the password. Existing historical credentials/session files are not automatically migrated or deleted.

`POST /api/v1/search/trigger` now requires `{"search_basis":"resume"}` or `{"search_basis":"linkedin"}`; optional query and country overrides remain supported. Missing/invalid choice returns 422, missing resume 400, missing/expired LinkedIn session 409, and unreadable profile 422/502. Matching reasons record which source was used. Live LinkedIn selectors and account access still require a manual authenticated check; fixture tests do not establish live compatibility.

Run backend checks in an isolated directory to avoid touching local application data:

```bash
REPO_PATH="$PWD"
SEARCH_TEST_DIR=$(mktemp -d)
cd "$SEARCH_TEST_DIR"
PYTHONPATH="$REPO_PATH/backend" DATABASE_URL=sqlite:// SECRET_KEY=testing-secret-key-at-least-32-characters "$REPO_PATH/backend/.venv/bin/python" -m unittest discover -s "$REPO_PATH/backend/tests" -v
```

For browser fixture checks, start the frontend on `127.0.0.1:3000`, then run `backend/.venv/bin/python backend/tests/browser_search_basis.py` from the repo root. All API responses in that browser test are mocked; no LinkedIn login or outbound submissions occur.

## Connection completion and long searches

The UI uses `POST /api/v1/users/connectors/linkedin/start` and `POST /api/v1/search/start`. Both return HTTP 202 with an operation ID immediately. `GET /api/v1/tasks/{id}` reports running, completed (with result), or failed (with an actionable error). Repeated starts while the same operation is running reuse its ID. This avoids holding one HTTP request open through browser verification or job discovery. The older synchronous routes remain available for compatibility.

Interactive LinkedIn sign-in waits up to three minutes for authentication. After the connection is committed, the sign-in browser returns to the configured `FRONTEND_BASE_URL` at `/plugins?linkedin_connected=true`; the original Plugins tab also refreshes when polling completes. The temporary sign-in browser closes when its page closes or after five minutes.

These operation records are bounded, process-local development state. Server restarts lose pending status, so refresh Plugins/jobs before retrying after a restart. They do not provide a durable multi-worker queue. No application submission occurs during job search.

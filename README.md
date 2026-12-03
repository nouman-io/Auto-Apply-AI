<p align="center">
  <img src="docs/assets/readme-banner.svg" alt="Auto-Apply AI — Your next chapter starts here. Discover, match, prepare and track." width="100%" />
</p>

<p align="center">
  <strong>Discover your fit. Prepare with confidence. Track what matters.</strong><br />
  An intelligent career workspace for relevant opportunities and thoughtful applications.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Next.js-16-111827?style=flat-square&amp;logo=nextdotjs&amp;logoColor=white" alt="Next.js 16" />
  <img src="https://img.shields.io/badge/FastAPI-Python-009688?style=flat-square&amp;logo=fastapi&amp;logoColor=white" alt="FastAPI backend" />
  <img src="https://img.shields.io/badge/PostgreSQL-Target_database-4169E1?style=flat-square&amp;logo=postgresql&amp;logoColor=white" alt="PostgreSQL target database" />
  <img src="https://img.shields.io/badge/Redis-Planned_queue-DC382D?style=flat-square&amp;logo=redis&amp;logoColor=white" alt="Redis planned queue" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-A78BFA?style=flat-square" alt="MIT license" /></a>
</p>

<p align="center">
  <a href="#1-product-direction"><strong>Vision</strong></a> &nbsp;·&nbsp;
  <a href="#4-target-architecture"><strong>Architecture</strong></a> &nbsp;·&nbsp;
  <a href="#12-delivery-roadmap-and-release-gates"><strong>Roadmap</strong></a> &nbsp;·&nbsp;
  <a href="#13-development-and-verification"><strong>Quick start</strong></a> &nbsp;·&nbsp;
  <a href="CONTRIBUTING.md"><strong>Contribute</strong></a>
</p>

---

| 🔎 Discover | 🧠 Match | ✍️ Prepare | 📬 Apply & track |
| :--- | :--- | :--- | :--- |
| Opportunities from supported sources | Explainable fit and eligibility | Resume-grounded application drafts | Supported submission channels and clear history |

> **🚧 Building in the open** — This repository contains an early implementation and a proposed system blueprint. Capabilities below include planned work; see [current evidence and gaps](#2-current-repository-evidence-and-gaps) for implementation status. Blueprint updated **November 30, 2026**.

<details>
<summary><strong>Our product ambition</strong></summary>

Build a trusted career platform where success means more relevant interviews per candidate. Becoming a large business is an ambition, not a promised outcome. The target architecture is a proposal; module boundaries and milestone criteria remain a draft for review before implementation.

</details>

---

## 1. Product direction

Start with individual software and technology job seekers, including remote candidates and candidates who need visa sponsorship. Expand to other roles only after matching and application reliability are measured for the initial audience.

The core promise is: **find suitable opportunities, explain the match, prepare an accurate application, and show what actually happened.**

| Stage | Candidate experience | Definition of success |
|---|---|---|
| Onboard | Create an account, upload a resume, confirm extracted facts | Candidate controls an accurate profile |
| Set preferences | Choose roles, countries, work mode, salary, sponsorship and exclusions | Required constraints are explicit |
| Discover | Receive fresh opportunities from supported sources | Source, freshness and availability are visible |
| Understand | Inspect evidence for fit and any unknown requirements | A score comes with understandable reasons |
| Prepare | Review recipient, resume, answers and cover letter | Every factual claim is traceable to approved profile data |
| Apply | Submit manually, with assistance, or under approved automation rules | External submission is verified or marked uncertain |
| Track | See submission evidence, follow-ups and interview outcomes | History reflects evidence, not optimistic status labels |

### Scope and boundaries

- First release: accounts, profile/resume, supported job discovery, matching, application review, verified submission, history and notifications.
- Later: consent-based reply tracking, interview preparation, billing, referral growth and career-coach workspaces.
- Exclude from the first release: native mobile apps, recruiter marketplace, autonomous interviewing, broad support for every job portal and custom model training.
- Never invent qualifications, employers, compensation, work authorization or recruiting email addresses. Never bypass CAPTCHA or submit when required answers are unknown.
- A discovered email address is an unverified contact until provenance and recipient suitability checks pass.

## 2. Current repository: evidence and gaps

The initial audit used an isolated temporary database and did not send real emails or applications. Direct backend function checks establish local behavior, not full browser-to-provider reliability.

| Capability | Current evidence | Work required |
|---|---|---|
| Backend health | HTTP health endpoint returned 200 | Add dependency readiness checks |
| Profile/settings | Local read and profile save worked | Authentication, validation and user isolation |
| Resume extraction | TXT upload extracted sample skills | PDF/DOCX fixtures, scanned-file handling and extraction validation |
| ATS feedback | Rule-based score and recheck worked | Explain that scores are estimates; measure feedback quality |
| Search | Four provider implementations exist | Live connector checks, freshness, eligibility and failure visibility |
| Matching | Rules and optional LLM integration exist | Enforce hard constraints and evaluate ranking quality |
| Gmail | OAuth and SMTP send paths exist | Secure connection validation and sandbox delivery tests |
| Browser apply | Generic Playwright field filling exists | Supported adapters and actual submission verification |
| History/notifications | Models and API paths exist | End-to-end application outcome verification |
| Frontend | TypeScript check passed | Lint reported 13 errors and 2 warnings during audit |
| Production build | Attempted | Blocked by Google Fonts network fetch in audit environment |
| Automated tests | Local regression checks were run; test files removed at maintainer request | Establish a maintained test suite before production launch |

**Public deployment blockers:** authentication currently resolves a default workspace user; the authentication router is not mounted; uploaded files are public; integration secrets are stored as plain strings; browser apply marks success after clicking submit; daily quota and duplicate checks are not concurrency-safe. Batch application currently ranks all available jobs without enforcing a minimum match threshold.

The scheduler is now disabled by default; when enabled, it searches saved user countries and resume preferences. Focused discovery uses bounded source checks, metadata filters and a shortlist of up to 20 jobs. Batch execution uses process-local threads and dictionaries. These behaviors must be replaced before a dependable multi-user launch.

## 3. Capability map and ownership

Module identifiers below remain stable as implementation progresses. Dependencies describe domain direction; runtime orchestration and event delivery do not grant modules permission to write each other's tables.

| Module ID | Owns | Depends on |
|---|---|---|
| `identity` | Accounts, sessions, authorization, account lifecycle | — |
| `profile` | Candidate facts, documents, preferences, consent | identity |
| `integrations` | Provider credentials, scopes, connection health | identity |
| `job-catalog` | Source adapters, normalized jobs, freshness, deduplication | integrations |
| `matching` | Eligibility, ranking, reasons and evaluation versions | profile, job-catalog |
| `application-prep` | Resume selection, drafts, screening answers, review | profile, matching |
| `submission` | Approval checks, quotas, attempts, evidence and outcomes | application-prep, integrations |
| `notifications` | User alerts and notification preferences | identity; consumes submission events |
| `outcomes` | Replies, interviews, offers and attribution | submission |
| `billing` | Plans, usage entitlements and payment events | identity |

Build order: identity → profile/integrations → job-catalog → matching → application-prep → submission → notifications/outcomes → billing. Durable tasks, audit records and monitoring support every module. Paid entitlements become submission policy inputs only when billing ships.

## 4. Target architecture

Begin with a **modular monolith**: one FastAPI application with explicit module boundaries, plus independently deployed workers. Keep the existing Next.js frontend. This allows transactions across the critical application workflow without the operational cost of many services.

```mermaid
flowchart TB
    U[Candidate] --> W[Next.js web application]
    W --> G[HTTPS gateway / same-origin API]
    G --> A[FastAPI modular application]
    A --> P[(PostgreSQL: authoritative state)]
    A --> O[Private object storage]
    A --> K[Credential encryption / key service]
    P --> D[Transactional outbox dispatcher]
    D --> Q[Redis-backed task queue]
    Q --> S[Search and matching workers]
    Q --> E[Email submission workers]
    Q --> B[Isolated browser workers]
    S --> J[Approved job sources]
    E --> M[Gmail / supported email provider]
    B --> T[Supported employer application forms]
    S --> P
    E --> P
    B --> P
    B --> O
    A --> N[Notification delivery]
```

### Deployment responsibilities

| Component | Responsibility | Scaling boundary |
|---|---|---|
| Web | Onboarding, opportunity review, application progress and history | Stateless replicas |
| API | Auth, validation, policy, orchestration and reads | Stateless replicas |
| PostgreSQL | Durable jobs, approvals, attempts, quotas, audit and outbox | Index/query tuning before sharding |
| Task queue | Work delivery, delayed retries and worker routing | Separate queues for search, AI, email and browser work |
| Scheduler | Enqueue due per-user searches and follow-ups | Single elected scheduler or database leases |
| Browser workers | One isolated context per attempt; bounded execution | Small pool with explicit concurrency and memory limits |
| Private storage | Resume versions and submission evidence | Signed access after ownership checks |
| Observability | Metrics, traces, redacted logs and operational alerts | Shared telemetry with retention controls |

Proposed additions are a Redis-backed worker framework, Alembic migrations, private object storage and managed encryption keys. Select exact libraries and pin compatible versions in each module implementation; these services are not working simply because they appear in this design.

## 5. End-to-end workflows

### Profile and resume

1. Authenticate and upload a bounded, type-validated file into private quarantine storage.
2. Scan/validate content, extract text, then parse structured facts in a background task.
3. Record document hash, parser version, warnings and field-level provenance.
4. Let the candidate correct and approve facts. Unreadable files remain `needs_review` rather than producing an apparently valid profile.
5. Create immutable profile and resume versions. Existing applications retain the exact versions they used.

### Discovery and matching

1. Schedule searches from approved target roles, skills and location preferences.
2. Call enabled adapters with per-source limits, deadlines and circuit breakers.
3. Normalize source IDs, canonical URLs, company, description, location restrictions, salary currency/period and sponsorship evidence.
4. Deduplicate by source ID/canonical URL, with conservative cross-source grouping. Keep original source records and provenance.
5. Track `first_seen_at`, `last_seen_at`, `last_checked_at` and `expires_at`. Revalidate immediately before submission.
6. Evaluate hard eligibility separately from soft relevance. Required criteria use `eligible`, `ineligible` or `unknown`; unknown does not count as satisfied.
7. Rank eligible jobs using skills, relevant experience, projects and role fit. Show reasons and source evidence. Version the score and profile inputs.
8. Block batch automation for low-score, stale, excluded or eligibility-unknown opportunities. Manual review can resolve unknowns with candidate input.

Country labels alone do not establish remote-work eligibility. Salary comparisons require normalized currency and pay period; unknown salary stays unknown. Connector errors must be visible instead of appearing as an empty successful search.

### Preparation and approval

- Create a draft with chosen resume, cover letter, screening answers, recipient or target URL and eligibility warnings.
- Ground generated text in approved facts. Treat job descriptions as untrusted input; they cannot instruct the model to access secrets or submit applications.
- Approval binds to the job, destination, document version, answers, draft hash and policy version. Changing any material input invalidates approval.
- Default to per-application approval. Optional batch approval specifies filters, exclusions, maximum count, expiry and allowed submission channels.
- User pause revokes queued authorization. Workers check authorization again immediately before an external side effect.

### Submission state machine

```mermaid
stateDiagram-v2
    [*] --> discovered
    discovered --> ineligible
    discovered --> needs_review
    discovered --> ready_for_review
    needs_review --> ready_for_review
    ready_for_review --> approved
    approved --> queued
    queued --> submitting
    queued --> cancelled
    submitting --> submitted_verified
    submitting --> submission_unknown
    submitting --> action_required
    submitting --> failed_retryable
    submitting --> failed_final
    failed_retryable --> queued
    action_required --> ready_for_review
    submission_unknown --> submitted_verified: reconciliation finds evidence
    submission_unknown --> ready_for_review: confirmed no submission
```

`submitted_verified` means evidence supports external acceptance, not that a recruiter read the application or offered an interview. Each retry creates a new immutable attempt under the same application intent.

### Email submission

- Prefer Gmail OAuth with minimal required scopes, random expiring state bound to the initiating session, encrypted refresh tokens and revocation support.
- Validate recipient provenance, show the recipient to the candidate and enforce sender/provider limits.
- Store provider message ID and acceptance evidence. Distinguish `provider_accepted`, `bounced` and candidate-reported reply outcomes.
- A timeout after a send may have succeeded: record `submission_unknown`, reconcile using available provider evidence, and do not automatically resend.
- SMTP may be a compatibility path; never label it connected solely because credentials were saved. Lack of a provider message ID limits reconciliation.

### Browser submission

- Launch support one provider adapter at a time, beginning with a controlled simple ATS form and then a tested Greenhouse adapter.
- Fill required fields and verify attachments. Handle adapter-specific fields explicitly rather than guessing screening answers.
- Capture sanitized evidence before and after submit. Verify a provider confirmation, reference ID or allowlisted success response; a click or screenshot alone is insufficient.
- Stop at login, CAPTCHA, unsupported fields or unexpected navigation and offer manual handoff.
- Restrict destinations to approved HTTPS hosts; validate redirects and resolved IP addresses to block private-network access. Isolate browser execution from database credentials and internal services.

## 6. Consistency, duplicate prevention and quotas

PostgreSQL is the source of truth. Queue delivery is at least once; external effects cannot be promised exactly once.

1. Create one application intent per `(user_id, canonical_job_id, application_cycle)` using a database uniqueness constraint. Reapplication requires an explicit new cycle.
2. In one transaction, validate approval, lock the user's daily quota row, reserve capacity and write the intent plus outbox event.
3. Enforce `reserved + consumed <= effective_limit`. Start with the existing product ceiling of 15 daily applications; changing the ceiling requires an explicit product policy update.
4. Dispatch from the committed outbox. Workers claim a durable attempt using a lease and fencing token; duplicate delivery must not create another external send.
5. Before sending, recheck cancellation, lease ownership, approval, destination, freshness and connector health.
6. Verified submission consumes the reservation. Definitive failure/cancellation releases it. Ambiguous submission holds it for reconciliation.
7. Workers do not retry ambiguous external sends blindly. A crashed worker after dispatch becomes uncertain until reconciled.
8. Store the candidate's IANA timezone and quota-window boundaries. Apply timezone changes on the next window to prevent quota resets through settings changes.

Restart recovery reads durable attempts and reservations. Redis loss must not erase approvals, application history or quota accounting. Quota, billing credits and provider throttles are separate controls.

## 7. Data model

| Entity | Important fields / constraints |
|---|---|
| User / Session | user ID, verified email, session expiry/revocation; unique normalized email |
| CandidateProfileVersion | owner, approved facts, provenance, version |
| ResumeDocument | owner, private object key, content hash, extraction state, retention deadline |
| SearchPreferenceVersion | owner, hard constraints, soft preferences, exclusions |
| IntegrationConnection | owner, provider, encrypted credential reference, scopes, health, expiry |
| SearchRun / SourceResult | owner, query inputs, source status, counts, timestamps, errors |
| Job / JobSourceRecord | canonical identity, original source identity, normalized fields and freshness |
| JobMatch | owner, job, profile/preference/model versions, eligibility, score, reasons |
| ApplicationDraft / Approval | owner, job, content hash, document versions, authorization scope and expiry |
| ApplicationIntent | owner, job, application cycle, state; unique intent key |
| SubmissionAttempt | intent, channel, lease, attempt number, provider IDs, error class |
| SubmissionEvidence | attempt, evidence type, private object reference, verification outcome |
| DailyQuota / Reservation | owner, time window, reserved/consumed counters, intent association |
| OutboxEvent / AuditEvent | immutable event ID, subject, safe payload, actor, delivery state |
| Notification / Outcome | owner, event association, read state, candidate-confirmed interview/offer |
| Subscription / UsageLedger | later: owner, entitlement, immutable usage/payment event IDs |

Every private entity carries ownership. API authorization and worker access both enforce it; queue payloads are not proof of authorization. Use foreign keys, explicit uniqueness constraints and migrations. Keep searchable application fields relational; reserve JSON for bounded provider-specific metadata.

## 8. API and worker contracts

The following routes are **proposed**, not a list of existing endpoints. Keep `/api/v1`; migrate existing clients with explicit compatibility handling.

| Contract | Expected behavior |
|---|---|
| `POST /auth/register`, `/auth/login`; `POST /auth/logout` | Establish/revoke authenticated sessions |
| `POST /resumes` | Accept upload; return 202 with extraction task ID |
| `GET /tasks/{id}` | Authorized durable task state |
| `PUT /profile`, `/preferences` | Validate and version approved candidate inputs |
| `POST /integrations/{provider}/connect` | Initiate secure provider connection |
| `POST /search-runs` | Return 202 with search run ID; expose per-source failures |
| `GET /jobs?cursor=...` | Database-backed cursor pagination and eligibility filters |
| `GET /jobs/{id}/match` | Reasons, constraints, uncertainty and scoring version |
| `POST /application-drafts` | Prepare preview; no external submission |
| `POST /applications` | Require valid approval and idempotency key; return intent ID |
| `POST /application-batches` | Validate scoped authorization; create bounded intents |
| `POST /application-batches/{id}/cancel` | Stop undispatched work; disclose in-flight attempts |
| `GET /applications/{id}` | Verified/uncertain state, evidence and next action |
| `GET /notifications`, `/outcomes` | Owner-scoped history |
| `DELETE /account` | Revoke access and initiate documented deletion workflow |

Use typed request/response models and a stable error shape: `code`, `message`, `retryable`, `request_id`, plus safe field errors. An idempotency key is scoped to user and operation; reuse with different input returns a conflict. Long-running work returns 202. Polling is sufficient initially; add server-sent events when useful.

Queue envelopes contain `event_id`, `task_type`, `schema_version`, `subject_id`, `attempt` and `trace_id`. Persist payload hashes and deduplication records; never put credentials, full resumes or authorization grants into queue messages. Retries use bounded exponential backoff with jitter for proven safe operations; exhausted tasks enter a reviewable dead-letter workflow.

## 9. Security, privacy and user control

- Replace default-user resolution with authenticated, expiring, revocable sessions; prefer secure HttpOnly cookies and same-origin routing, with CSRF protection for mutations.
- Verify email, rate-limit login/reset flows and enforce account ownership on every private resource. Restrict administrative access and audit support actions.
- Remove stored job-board passwords where session/OAuth alternatives exist. Encrypt provider tokens with managed keys; redact secrets and resume contents from logs.
- Store resumes, screenshots and browser session files privately. Issue short-lived signed URLs after authorization; sanitize screenshots and minimize retention.
- Validate file signatures, expanded archive size, extracted text limits and parser timeouts. Unsupported legacy DOC/scanned documents must show an actionable error or explicit OCR flow.
- Validate outbound URLs, redirects and DNS/IP destinations for search, file retrieval, custom AI endpoints and browser workers.
- Keep untrusted job text separate from system instructions. Validate model output against schemas; AI never receives integration secrets.
- Disconnect revokes provider access where supported and clears stored credentials. Account deletion cancels queued work, removes active documents/credentials and follows a published backup-retention schedule.
- Publish retention, consent and external-provider data-sharing behavior before public launch. Additional reply-reading scopes require separate informed opt-in.

## 10. Reliability, AI quality and economics

### Proposed launch targets

These are acceptance targets to measure, not achieved service guarantees.

| Measure | Initial target |
|---|---|
| Core API availability | 99.5% monthly, excluding separately reported provider availability |
| Cached/list API latency | p95 below 500 ms at the documented launch load |
| Critical workflow integrity | Zero known cross-user access or duplicate-send bugs |
| Outcome honesty | Every successful status has explicit acceptance evidence |
| Queue recovery | Restart tests preserve intents and quota reservations |
| Disaster recovery | Proposed RPO ≤ 1 hour, RTO ≤ 4 hours; validate by restore drill |

Define the launch load profile in the milestone test plan, including active users, catalog size and simultaneous browser workers. Track queue age, provider failure rates, stale jobs, token expiry, uncertain submissions, duplicate blocks and reconciliation time. Alerts go to operators; user-visible failures include a next action.

Start with PostgreSQL indexes and SQL pagination; cache only derived reads. Scale workers by queue age and measured CPU/memory cost. Consider a separate search index or service only after measured requirements justify it.

### AI evaluation and cost controls

- Build a consented/redacted evaluation set covering resume formats, target roles, location/visa constraints and adversarial job text.
- Measure extraction accuracy, hard-constraint violations, ranking relevance, unsupported claims and candidate edits before enabling automation.
- Keep deterministic policy checks outside the LLM. Display unknowns and allow corrections.
- Version prompts, model configuration and parsers. Cache by document/job/profile hash; avoid regenerating unchanged drafts.
- Record tokens, provider cost, browser minutes and cost per verified application. Enforce user and system budgets before dispatch.
- Model/provider failures fall back to clearly labeled limited functionality, never fabricated successful analysis.

## 11. Commercial strategy and growth

The first wedge is a trustworthy application workflow for a narrow candidate audience. Expand after candidates repeatedly reach relevant interviews and remain engaged.

| Stage | Product / revenue hypothesis | Validation |
|---|---|---|
| Free | Profile, limited discovery, match explanations and manual tracking | Onboarding activation and repeated useful searches |
| Pro | Approved automation, richer tailoring and workflow history | Willingness to pay and cost per active subscriber |
| Career workspace | Coaching collaboration and outcome analytics | Repeated demand and permission design |

Prices, credits and payment provider are undecided. Do not sell unlimited browser automation before unit economics are measured. Billing must support idempotent webhooks, entitlement checks, refunds and usage reconciliation before paid launch.

Primary metric: **candidate-confirmed relevant interviews per active job seeker**. Supporting metrics: activation, time to first qualified opportunity, verified submission rate by adapter, interview conversion, week-four retention, uncertain submissions, complaints and gross margin. Report cohort and attribution limits; application volume alone is not success.

Potential advantages to validate: high-quality normalized opportunity data, explainable eligibility, reliable adapter execution and consented outcome feedback. Candidate documents must never be resold or used for unrelated training without explicit consent.

## 12. Delivery roadmap and release gates

Each milestone ships a usable vertical slice. Module-level specifications and small implementation tasks follow review of this blueprint. Future milestone checkboxes remain open until evidence is recorded.

| Milestone | Deliverable | Exit criteria |
|---|---|---|
| M0 — Safe foundation | Real authentication, private files, encrypted credentials, migrations, baseline CI | Anonymous/cross-user access denied; secret redaction verified; migration/restore exercised; lint/type/build checks pass |
| M1 — Accurate candidate profile | Versioned resume extraction, corrections and preferences | PDF/DOCX/TXT fixtures pass; invalid files fail clearly; candidate-approved facts persist |
| M2 — Useful discovery | Greenhouse first, then supported Google discovery; freshness and matching | Per-source errors visible; deduplication tested; required constraints/unknowns block automation |
| M3 — Reviewed email workflow | Draft review, OAuth, durable queue, quotas and evidence | Sandbox send accepted with evidence; repeated requests produce one intent; timeout remains uncertain |
| M4 — Verified browser workflow | One adapter at a time, manual handoff and reconciliation | Controlled success/failure fixtures pass; click without confirmation never reports success |
| M5 — Private beta | History, notifications, cancellation, outcomes and operations | Complete user journey passes; backup restore and worker crash drills pass; no unresolved critical findings |
| M6 — Paid launch | Billing, usage budgets, support and rollout controls | Entitlements/webhooks reconciled; unit costs measured; limited rollout meets stated reliability targets |
| M7 — Expansion | More sources/adapters, coaching and interview tools | Additions justified by cohort outcomes and supported by their own acceptance tests |

### First implementation backlog

- [ ] M0.1: Replace default workspace authentication and mount the account routes. Verify anonymous denial and two-user isolation.
- [ ] M0.2: Replace public document serving with authorized access. Verify owner access, non-owner denial and expired links.
- [ ] M0.3: Introduce encrypted integration credentials and connection validation. Verify disconnect and log redaction.
- [ ] M0.4: Add Alembic baseline and explicit production database failure behavior. Verify migration on a copied database; remove silent production SQLite fallback.
- [ ] M0.5: Add meaningful backend tests and fix frontend lint/build portability. Establish passing CI before further automation.
- [ ] M1.1: Implement versioned extraction and review using representative resume fixtures.
- [ ] M2.1: Establish one tested source adapter and deterministic eligibility before expanding connector coverage.
- [ ] M3.1: Add durable intents/outbox and atomic quota reservations before allowing queued external submissions.

## 13. Development and verification

### Existing source layout

```text
frontend/src/app/                 Next.js routes and shared UI
frontend/src/app/lib/api.ts       Current frontend API helper
backend/src/app/api/              Current HTTP routes
backend/src/app/core/             Configuration and current security layer
backend/src/app/db/               SQLAlchemy models and database setup
backend/src/app/services/         Search, parsing, matching and apply services
deploy/                          Existing nginx and systemd configuration
start.py                        Local development launcher
```

Proposed additions: `backend/tests/`, `frontend/e2e/`, `backend/alembic/`, durable worker entry points and module-owned policy code. Reorganize existing modules incrementally; avoid a full rewrite. Maintain explicit input/output schemas and readable functions that separate policy decisions from external side effects.

### Local development: current application

Use Python 3.12 and a Node version compatible with the pinned frontend dependencies. From the repository root:

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
npm --prefix frontend ci
backend/.venv/bin/python -m playwright install chromium
backend/.venv/bin/python start.py
```

Configure `backend/.env` before use: choose a strong secret, set the intended database credentials and configure only integrations you will use. The checked-in database URL example needs real matching credentials. Local fallback SQLite currently exists; it is not the production design. Chromium may also require host system libraries.

- Frontend: http://localhost:3000
- API: http://localhost:8000
- API documentation: http://localhost:8000/docs

Optional frontend configuration in `frontend/.env.local`:

```dotenv
NEXT_PUBLIC_API_BASE=http://localhost:8000
```

Environment file handling and Docker variable forwarding need reconciliation during M0. The current backend image does not install Playwright Chromium or its system dependencies. The Compose stack is a development scaffold and must not be treated as a production-ready deployment.

### Checks that exist today

```bash
npm --prefix frontend run lint
(cd frontend && npx tsc --noEmit --incremental false)
npm --prefix frontend run build
```

The audit found lint failures and a build blocked by external font fetching. These must be resolved and rerun. Resume/LinkedIn search behavior and limitations are documented in [the search guide](docs/linkedin-search.md). Test files are not currently included; maintained workflow coverage remains planned.

### Testing strategy to implement

| Level | Coverage |
|---|---|
| Unit | Eligibility, quota windows, approval invalidation, email selection and state transitions |
| PostgreSQL integration | Two-user isolation, concurrent reservations, unique intents, outbox/lease recovery and migrations |
| Provider contract | Normalization, expired tokens, source outages and schema changes using sanitized fixtures |
| Browser fixtures | Required fields, hidden uploads, redirects, validation failures, confirmation and CAPTCHA handoff |
| End-to-end | Account → resume review → discovery → approval → sandbox submission → verified history |
| Operational | Queue redelivery, worker crash before/after send, reconciliation, backup restore and deletion |

Tests must prove behavior, including failures. Never test with real candidate submissions or outbound email by default. Integration sandboxes and controlled fixture forms are mandatory for routine verification.

### Release policy

Always validate ownership and untrusted input, preserve factual provenance, run relevant checks and update documentation when behavior changes. Do not commit secrets, weaken checks to obtain a passing result, or claim successful submission without evidence.

Production releases require passing CI, migration compatibility, deployment health checks, rollback instructions, worker-image browser validation and reviewed adapter evidence. Roll out by feature flags and limited cohorts; pause an adapter when its evidence verification regresses. Record architecture changes with context, decision, alternatives and consequences when implementation establishes a new long-lived boundary.

## 14. Decisions still to validate

- Confirm the initial audience, launch countries and priority job roles with candidate interviews.
- Confirm per-application versus optional scoped batch approval defaults with beta users.
- Choose hosting, worker framework, storage, encryption and monitoring providers within a documented budget.
- Choose initial email/ATS integrations after provider access and end-to-end sandbox validation.
- Set retention periods, support expectations, pricing and payment provider before public/paid launch.

**Resume/LinkedIn search:** Find Jobs now asks which candidate source to use. See [usage, tests and live-validation limits](docs/linkedin-search.md).

**Next execution milestone: M0 — Safe foundation.** This README defines the proposed direction; milestone implementation requires its own reviewed module specification and measurable completion evidence.

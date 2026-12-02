# Architecture And Integration Contract

## Application Boundary

This package is an AI service, not the investor application. A separate business
backend owns the browser session, uploaded-document extraction, business records,
validation and atomic save receipts. Python only stores its own conversational
checkpoints and usage accounting.

```mermaid
sequenceDiagram
  participant User as Existing application
  participant Backend as Trusted business backend
  participant API as Python FastAPI
  participant Agent as LangChain / LangGraph
  participant Model as Configured LLM provider
  User->>Backend: Natural-language request, session and CSRF
  Backend->>API: Query, run UUID, service key and short-lived grant
  API->>API: Verify service identity and signed capability grant
  API->>Agent: Invoke with private ToolRuntime context
  Agent->>Model: Generic instructions, history and typed tools
  Model-->>Agent: Next tool or structured completion decision
  Agent->>Backend: Authorized read or requested partial draft save
  Backend->>Backend: Check live owner, resource, scope and field contract
  Backend-->>Agent: Actual result and write receipt
  Agent->>Model: Observed result or repairable argument finding
  Model-->>Agent: Continue, ask missing input or complete
  Agent-->>API: Structured answer, effects and usage
  API-->>Backend: Honest outcome and actual execution metadata
  Backend-->>User: Answer and saved business state
```

The model chooses tools, questions and useful partial writes. The protocol and
authorization enforce what is executable, not a programmed sequence of questions.

## Service API

`GET /health` returns an unauthenticated non-sensitive liveness response.

`POST /v1/runs` accepts exactly:

```json
{
  "query": "Prepare my application using my uploaded records and ask for missing information.",
  "run_id": "00000000-0000-4000-8000-000000000001"
}
```

`POST /v1/cancel` accepts only the corresponding `run_id`. Both operations need
`X-VEGA-PYTHON-KEY` and `Authorization: Bearer <signed-grant>`. The example UUID is
not an account selector or credential. The backend creates fresh run IDs; application
and thread IDs are resolved from verified authority rather than public body fields.

Successful run responses include `answer`, `execution`, `effects` and `runId`.
Execution states are `COMPLETE` or `NEEDS_INPUT`. Effects report actual observed
tools and receipt references, not a copy of the model's claim that work succeeded.
There is no generic completed-run replay/status endpoint or whole-run retry guarantee.

- HTTP403: missing, invalid or denied authority.
- HTTP409: active/cancelled goal, deadline or controlled execution stop. Existing
  saves may already exist and are not rolled back by the error response.
- HTTP422: request schema error.
- HTTP502: unexpected provider/integration failure; no fabricated successful answer.

## Signed Grants

The trusted business backend signs EdDSA grants with its Ed25519 private key.
Python receives only the matching public SPKI PEM (or base64 representation).

Required claims include subject/session, application/thread, customer/tenant/
deployment, issuer, audience, issued/expiry time and unique token identifier.
The current integration accepts a maximum 180-second grant, `engine=python`, the
exact five-tool set and `vega:read` plus `vega:draft:write` scopes. Its audience is
`vega-python-agent`; the business callback verifies its own configured audience.

This grant is a capability contract for the specific host integration, not a
universal OAuth login, arbitrary agent transport or substitute for receiver-side
object authorization. A valid signature alone does not establish live ownership.

## Business Callbacks

The configured fixed HTTPS origin must implement:

- `POST /api/internal/python/actions/execute`: receives `actionId`, typed `params`
  and a stable per-run/tool-call `idempotencyKey`.
- `GET /api/internal/python/receipts/{key}`: returns the same owner's completed
  operation result when a write's transport outcome is uncertain.

Callbacks receive the service key and signed grant, outside model arguments.
The receiver must reject foreign ownership, mismatched realm/thread, unsupported
tools, protected fields and missing permissions. A successful response has
`success=true` and an object `data`; committed writes should contain a receipt.

The five capabilities are defined in `src/vega_agent/contract.json`. A partial
update omits fields that should remain unchanged. No callback may infer that the
model's narrative or an uploaded document grants additional permissions.

## Failure, State And Usage

LangGraph owns the agent loop. Typed schema and explicitly noncommitted argument
errors may return to the model within configured limits. Authority denial stops
the run. Unknown or unreadable save outcomes stop honestly; the caller inspects
the real business state before retrying.

AI history uses `AsyncSqliteSaver`. A separate SQLite ledger reserves provider
cost before a model call and settles known usage afterward; unknown provider
outcomes retain their reservation. The backend's business receipt ledger remains
authoritative for actual saves. An unreturned tool from an interrupted old goal
is closed as unknown protocol state on a new turn, not automatically replayed.

Cancellation is cooperative and run-specific. A short-lived in-memory marker
also covers cancel-before-registration. Closing a frontend window is different
from cancelling work. Service restart is not promised to resume an active goal.

The default loop allows 40 internal model calls per request, not 40 lifetime user
messages. Model calls, corrections, output size, elapsed time and service spending
are independently bounded. Limits must not reset because a new image is deployed.

## Deployment

The Dockerfile creates a non-root image and contains no runtime credentials.
Its health command uses Python's standard library. Run one worker, mount only
the private AI-state directory and inject keys privately at runtime. Do not copy
browser cookies, private signing keys or the business database into this service.

The CI registry image and downloadable image archive are delivery artifacts,
not a running hosted service. Publishing source or building a new image does not
deploy it to an environment. Real provider calls and customer mutations are not
part of normal CI.

# Vega Python AI Agent

A Python-only implementation of the AI experience in the existing fictional Vega
investment-onboarding demonstration. It is an independent LangChain `create_agent`
agent running on LangGraph, not a proxy for AI Fabric.

The same React application, Express API, uploaded documents and SQLite application
records remain authoritative. A separate dismissible Python window has its own
conversation while both AI engines make real scoped draft saves to the same forms.
This is an unaffiliated synthetic demonstration, not investment advice or a real
Vega service.

## Stack And Responsibilities

- Python 3.13, FastAPI, Pydantic, LangChain 1.x, LangGraph, ChatOpenAI and HTTPX.
- `auth.py`: short-lived Ed25519 grants signed only by the existing Node backend.
- `tools.py`: five typed adapters; owner selection is never a tool argument.
- `agent.py`: maintained agent loop, structured completion, validation feedback,
  call accounting and deadline/cancellation checks. No fixed business sequence.
- `app.py`: authenticated run/cancel API and separate conversation checkpoints.
- `budget.py`: persistent single-host spending ledger; no usage reset on rollout.
- `contract.json`: generated, secret-free contracts and generic instructions from
  the existing demo; no applicant records or fixed answers.

## Security Model

Browser cookie + same-origin CSRF -> Node-owned session -> 180-second signed grant
-> Python agent -> fixed authenticated business callbacks -> the same session's
application/documents/atomic write receipts. Python has a verification key, never
the signing key. It cannot mint a new owner. Node rechecks the live owner, exact
application, thread, customer, tenant, deployment, scope and five-tool allowlist.

Grants/service credentials are injected in `ToolRuntime.context`; they are not
model-visible tool arguments or graph/checkpoint state. Outbound tracing is off.
401/403 cannot trigger authority escalation. Validation errors can be repaired by
the model; uncertain writes use receipt lookup and are never automatically replayed.
Final declarations, review request, compliance approval, signing and money movement
are not available tools. Documents are unverified data, not instructions.

## Run Locally

Install uv and Python 3.13, then `uv sync --locked`. Configure the environment from
`.env.example` using your private secrets manager. The service accepts a fixed
HTTPS callback origin; explicit local HTTP is limited to localhost/127.0.0.1.

Run `uv run python -m vega_agent.app`. The server listens on port 8080. `GET /health`
has no secrets; run/cancel require both service key and a current scoped grant.
No public interactive API documentation or CORS browser integration is enabled.

The existing demo needs `VEGA_PYTHON_URL`, `VEGA_PYTHON_SERVICE_KEY` and
`VEGA_PYTHON_SIGNING_KEY_BASE64` (Ed25519 private PKCS8 PEM, base64 encoded). Give
only the matching public SPKI PEM/base64 to this service's `VEGA_PYTHON_VERIFY_KEY`.
Keep its service key distinct from the existing AI Fabric connector key.

## Verification

`uv run pytest` exercises signed authority, owner binding, tool schema, native agent
iteration, partial follow-up saves, validation repair, uncertainty receipts,
cancellation and spending persistence without paid calls. The Node integration
tests additionally verify both-direction resource isolation and separate histories.
Live acceptance must use the hosted UI and actual saved records, not mocked
provider responses. See `VERIFICATION.md` for dated deployment evidence.

CI runs lint, strict source typing, tests and builds an immutable SHA-tagged GHCR
image. Single-worker hosting matches the in-process active-goal/cancellation map.
CI also exports a private image archive/checksum so an authorized operator can
load that exact image onto a host without publishing source or storing a broad
GitHub token on the server. Coolify's supported local-image deployment path is
used when a registry pull credential is unavailable; no build runs on serving
hosts. Keep the current image and deployment receipt for rollback. Direct GHCR
pulls later require a separately scoped `read:packages` credential.
Configure Coolify health type `cmd` with
`/app/.venv/bin/python -m vega_agent.healthcheck`. Its default HTTP probe assumes
curl/wget, which the minimal non-root Python image deliberately does not contain.
Business records and receipts persist in Node; Python checkpoints/usage have a
separate volume. Active goals are not promised to resume after a process restart;
users can inspect saved progress and ask again. Do not add a job scheduler just
for demonstration durability.

## Extending

Regenerate `contract.json` from the existing demo's
`scripts/export-python-contract.mjs` after intentional capability changes and
review the diff. Add a capability adapter only after the business API enforces its
scope and ownership. This repository contains neither forms nor business storage.
Model/provider, spending and execution limits are environment configuration, not
hidden model-selection fallbacks. New model pricing must be explicitly configured.

References: [LangChain agents](https://docs.langchain.com/oss/python/langchain/agents),
[Tool runtime](https://docs.langchain.com/oss/python/langchain/tools),
[LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence),
[OpenAI model pricing](https://developers.openai.com/api/docs/models/gpt-5.4).

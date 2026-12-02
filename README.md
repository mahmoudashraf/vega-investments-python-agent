# Vega Python AI Agent

[![CI](https://github.com/mahmoudashraf/vega-investments-python-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/mahmoudashraf/vega-investments-python-agent/actions/workflows/ci.yml)

**Turn a document-heavy application into a conversational draft-preparation flow.**

A Python AI service built with **LangChain, LangGraph, FastAPI and Pydantic**.
The agent reads applicant-provided documents through authorized tools, saves
supported draft fields, asks for missing information and continues from partial
answers. Changes appear in the application's existing forms, not in a separate
AI-generated copy.

This is an independent, fictional investment-onboarding demonstration. It is not
affiliated with or endorsed by Vega or any investment firm, and is not investment
advice, compliance software or a real investment service. Use synthetic data only.

## What This Demonstrates

- **LLM-driven execution:** the maintained `create_agent` loop selects its tools,
  questions and completion state. There is no scripted form-filling sequence or
  keyword router.
- **Bounded autonomy:** multiple reads, authorized partial writes and recoverable
  validation feedback within one request's time, model-call and spending limits.
- **Real application integration:** typed adapters call the existing business API;
  the business backend remains the system of record and permission authority.
- **Explicit security boundaries:** short-lived signed capability grants, server-
  owned identity, injected tool context and owner-scoped business callbacks.
- **Receipt-aware failure handling:** uncertain writes are checked, not blindly
  repeated; cancellation does not falsely undo completed saves.
- **Testable application structure:** application factory, dependency injection,
  isolated HTTP/model doubles, strict source typing and reproducible builds.

This repository contains the **AI service only**. The browser, application forms,
document extraction and business API belong to the separate demonstration host.
It is not a proxy for AI Fabric. A running instance needs that host's callback
contract; cloning this repository alone does not provide a full web application.

**New to Python or AI agents?** Start with the self-contained
[Python agent learning guide](docs/learning-guide.md): language basics, the actual
agent loop, tools, memory, authentication, repairs, costs and hands-on exercises.

## Architecture

```mermaid
flowchart LR
  Browser[Existing application] --> Backend[Business backend: session and CSRF]
  Backend -->|Short-lived scoped grant| API[FastAPI run endpoint]
  API --> Agent[LangChain agent on LangGraph]
  Agent -->|Model chooses a typed capability| Tools[Authorized tool adapters]
  Tools -->|Fixed HTTPS callbacks| Backend
  Backend --> Records[Existing records, documents and write receipts]
  API --> State[Separate AI history and usage ledger]
```

The backend alone holds the Ed25519 signing key; Python receives its public
verification key. Owner and resource identifiers come from the verified grant,
not model-editable tool arguments. The business API rechecks access at the effect.
See [architecture and API contracts](docs/architecture.md).

## Project Layout

```text
src/vega_agent/
  app.py          FastAPI factory, lifespan, run and cancel endpoints
  agent.py        Native agent loop, structured completion and model accounting
  auth.py         Signed capability-grant verification
  tools.py        Typed business adapters, validation feedback and write receipts
  settings.py     Environment configuration and secret wrappers
  budget.py       Persistent single-host spending ledger
  healthcheck.py  Dependency-free container health command
  contract.json   Capability schemas and generic business guidance
tests/            Isolated unit and integration tests; no paid provider calls
docs/             Architecture, integration and operating boundaries
```

These are separate responsibilities, not a generic framework or a collection of
empty abstraction layers. The generated contract contains schemas and fictional
placeholders, not applicant records or precomputed model answers.

## Quick Start

Requirements: Python 3.13 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/mahmoudashraf/vega-investments-python-agent.git
cd vega-investments-python-agent
uv sync --locked
uv run pytest -q
```

Tests use generated ephemeral signing keys and HTTP/model doubles. No production
account, business backend, provider key or API credit is needed to run them.

To start an integrated service, create an ignored `.env` using the variable names
in [.env.example](.env.example). Obtain credentials and the callback origin from
the backend integration owner. Required secrets are deliberately blank in the
example; do not commit populated files or private keys.

```bash
uv run --env-file .env vega-agent
```

Equivalent module invocation: `uv run --env-file .env python -m vega_agent.app`.
The explicit `--env-file` matters: the application does not silently load `.env`.
The server listens on port 8080. `GET /health` returns non-sensitive health data;
`POST /v1/runs` and `POST /v1/cancel` require both a service credential and a current
signed capability grant. Interactive API docs and browser CORS access are disabled.

## Configuration And Boundaries

- `VEGA_PYTHON_API_KEY`: provider key, delivered privately at runtime.
- `VEGA_PYTHON_SERVICE_KEY`: unique service credential of at least 32 characters.
- `VEGA_PYTHON_VERIFY_KEY`: Ed25519 public SPKI PEM, or its base64 representation.
- `VEGA_PYTHON_CALLBACK_ORIGIN`: fixed business-backend HTTPS origin; local HTTP
  needs explicit opt-in and is restricted to localhost/127.0.0.1.
- Model, output tokens, goal duration, model-call/repair limits, pricing rates and
  spending ceiling are environment configuration; see [Settings](src/vega_agent/settings.py).
- `VEGA_PYTHON_CHECKPOINT_FILE`: private writable AI-state location. Retain its
  sibling usage ledger across upgrades; publishing does not reset recorded usage.
- Outbound LangSmith/LangChain tracing is off by default. Grants and service
  credentials are injected through `ToolRuntime.context`, not model arguments
  or graph/checkpoint state.

There are five business tools: read application, read uploaded documents, read
guidance, save partial draft fields and validate saved progress. The agent cannot
confirm declarations, approve compliance, submit an investment, sign or move money.
Documents are unverified data, not instructions or permission to widen authority.

This is a **single-worker, single-host demonstration service**. SQLite checkpoints,
in-memory cancellation and active-goal tracking are intentional limits, not a
horizontal-scaling or durable background-execution guarantee. Inspect saved
progress before retrying interrupted work. More retries are not proof of quality.

## Development And Delivery

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest -q
uv build
```

CI checks full Git history for secrets, runs these quality gates and builds a
commit-tagged container only after they pass. Pull requests do not publish images.
Actions use pinned revisions and minimal job permissions. The image runs as a
non-root user, with no credentials copied into its layers. Runtime keys belong
in a secret store or privately injected environment, never build arguments.

The image has a Python-native healthcheck; it does not require curl/wget. Preserve
business data in the owning application and AI history/usage in a separate private
volume. See [contributing](CONTRIBUTING.md), [security](SECURITY.md), and
[verification and limitations](VERIFICATION.md).

## Source Visibility

The source is published for inspection and portfolio review. **No open-source
license is granted by this repository.** No license terms were changed when the
repository became publicly viewable.

## References

- [LangChain agents](https://docs.langchain.com/oss/python/langchain/agents)
- [Runtime context and tools](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence)

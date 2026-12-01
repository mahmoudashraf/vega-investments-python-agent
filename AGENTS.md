# Vega Python AI Agent

This repository owns AI orchestration only. The existing Vega React/Node/SQLite
demo owns forms, documents, business data, identity, validation and write receipts.
Do not copy that business backend here or call AI Fabric as a hidden fallback.

Use LangChain's supported agent loop on LangGraph. The LLM chooses tools,
questions, partial saves and completion from generic instructions and contracts.
No keyword-based intent routing, scripted question order or seeded form filling.

Trust boundaries: verify Ed25519 grants, exact tool/scope/owner bindings and fixed
HTTPS callback origin. Never let model arguments select an owner, URL or token.
Never expose grants or keys to the model, graph state, logs or repository.
Authorization failure stops execution. Recoverable argument errors return to the
model within configured call/deadline/repair/spending limits. Never blindly retry
an uncertain write; inspect its owner-scoped idempotency receipt.

Run `uv run ruff check .`, `uv run mypy src`, `uv run pytest` and a wheel/container
build before release. Keep synthetic local tests distinct from paid live evidence.
Real customer financial information must not be used for this demonstration.

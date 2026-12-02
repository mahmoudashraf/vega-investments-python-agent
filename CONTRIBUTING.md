# Contributing

This source is publicly viewable for review; no open-source license is provided.
Discuss proposed contributions with the maintainer before submitting substantial
changes. Never include real applicant information, credentials or live grants.

## Local Checks

Use Python 3.13 and the committed uv lockfile:

```bash
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest -q
uv build
```

The test suite is isolated: it generates temporary Ed25519 keys, uses fake
transport/model responses and does not need a provider key. Do not run paid or
live mutation tests without explicit authorization and a finite test allowance.

## Change Boundaries

- Keep AI orchestration here and business ownership/records in the application.
- Use LangChain/LangGraph's agent loop, not a second handwritten planner.
- Let the model choose actions and questions; do not add keyword-based routing,
  scripted question sequences or generated answers presented as observations.
- Schema/argument errors may return to the model within the current limits.
  Authorization failure is not a repair opportunity.
- Preserve requested partial saves, real receipts, cancellation and usage
  accounting. Never repeat an uncertain write solely to get a nicer answer.
- Keep tool credentials in injected runtime context, outside model arguments,
  checkpoints, exception messages and logs.
- Add focused regressions for affected boundaries. Use synthetic test data only.

`contract.json` is generated from the host application's approved capability
definitions. Review intentional changes alongside the actual business API and
regenerate the contract using the host's export tool; do not add hidden sample
facts or expand permission by editing a tool description.

## Secret Scanning

CI runs Gitleaks over full Git history. A single exact historical example
placeholder is documented in `.gitleaks.toml`; real keys and entire test folders
are not excluded. Run a current local Gitleaks version with redacted output:

```bash
gitleaks git . --log-opts=--all --redact=100 --config=.gitleaks.toml
```

If a real credential is committed, stop publishing, report it privately and
arrange owner-approved rotation. Removing the current line is not a substitute
for addressing Git history and downstream exposure.

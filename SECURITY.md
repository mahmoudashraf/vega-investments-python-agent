# Security

## Reporting

Use this repository's **Security -> Report a vulnerability** private reporting
flow. Do not post secrets, signed grants, private documents or live personal data
in public issues. This is a demonstration project, not a financial or compliance
service; no security certification or response-time SLA is claimed.

## Trust Model

- The caller supplies a separate service credential and a short-lived Ed25519
  grant. Python has the public verification key, not the private signing key.
- The signed grant identifies the subject, session, application, Python thread,
  customer, tenant, deployment and exact tools/scopes. The business receiver
  rechecks those bindings against current records before reading or writing.
- The model cannot select an owner, URL, credential or new capability through
  tool arguments. Tool inputs reject fields outside their declared schema.
- Authorization denial stops execution. Argument validation may be repaired by
  the model; neither more retries nor wider prompts grant new authority.
- Side effects use the same business API and receipt ledger as the existing
  application. An uncertain save is reconciled, not blindly replayed.

## Credentials And Data

Keep provider/service keys in a private secret store or injected environment.
Do not store them in build arguments, image layers, public documentation, source
or CI logs. `.env.example` deliberately has no usable credentials. Private key,
database and local data paths are ignored by Git and excluded from the image's
source-copy steps.

Grants and service credentials live in injected runtime context, not model tool
arguments or graph state. Outbound tracing is disabled by the supplied hosting
configuration. Keep AI-state files and provider account access private; their
protection/retention is the deployment owner's responsibility.

## Limits And Non-Goals

Only the five declared business capabilities are available. There is no investment
submission, signature, declaration-confirmation, compliance-approval, arbitrary
code execution or unrestricted network tool. Documents are unverified data, not
instructions or permission.

The service is single-worker/single-host. SQLite checkpoints and in-memory
cancellation are not a multi-node queue or durable background-goal guarantee.
Per-request limits and the persistent spending ledger bound work but do not make
model reasoning deterministic. Do not expose the service without its backend's
exact signed-grant and business-authorization integration.

The publication review covered source, reachable history, additional local Git
objects and available CI logs. Scanner results reduce risk, not prove the absence
of all secrets or vulnerabilities. See `VERIFICATION.md` for scope and limits.

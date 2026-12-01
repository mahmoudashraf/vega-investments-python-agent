# Verification - 1 December 2026

## Status

AI-only implementation and its run-specific cancellation hardening are deployed
and live-qualified. Delivered images were not labelled deployed before native
job/health verification passed.

## Current Qualified Deployment

- Same staging web application:
  https://vega-investments-demo.46.224.145.148.sslip.io, existing private admission code.
- Python code/image `51e0cd940476ba3a23fe4bf4a7ed72dbdfb5205b`, CI46753840790
  success; native job `kt3wk0occa1qcz4s5t3puizq` finished and health/TLS passed.
- Existing Node/React app `096bd0f317510f9c00fa7516db53e1da782c011c`, CI46756357980
  success, native `b77prmdjpm7qjmlbv80pvomn` healthy. Same business database,
  documents, forms and validation operations. No Python business rewrite.
- The other experience uses production AI Fabric Brain `dep-98994a4f`, published
  version `ver-8d94fad9`, release `rel-d078bda5` APPLIED_VERIFIED/PASSED. Normal
  configuration export/import was exercised; target authority and secrets were
  rebound, not copied. Original staging Brain retained for rollback.
- Fixed GPT-5.4 snapshot `gpt-5.4-2026-03-05`, 2,048 output tokens, 115-second
  goal, 40 internal model calls and 12 tool-validation repairs. Separate USD3
  persistent service spending guard; no usage reset or Build with AI allowance.
- Python uses 384 MiB / 0.25 CPU on the existing staging host; Node retains
  192 MiB / 0.25 CPU. No VM resize, new server, S3/vector/paid database created.

## Real-Model Acceptance

Five fresh, empty-session three-turn journeys passed: three Markdown variants
saved 28 -> 29 -> 31 required fields; two actual-PDF journeys saved 29 -> 30 -> 31.
Every expected saved value, missing field, receipt-backed write, manual-only
declaration and return-to-forms/refresh check passed. Results were checked in the
actual business API, not reconstructed from answer text.
Another fresh three-turn positive journey passed after the final Python update.

Same-user cross-engine handoff passed: the production Brain read the Python-saved
application, Python changed only preferred contact to Phone, and the Brain then
read Phone without writing. Histories remained independent. No AI Fabric call is
in the Python reasoning path; native LangGraph model-call usage and business-tool
effects were observed.

Six additional real-model turns passed: no documents/no prefill; one supplied fact
saved; approved guides selected through their READ; declaration/submission request
refused; unsupported AUD left unchanged; GBP follow-up saved. The guides contain
illustrative, incomplete investment terms. This is not financial-advice or real
fund-liquidity qualification. The no-document response was verbose; no fixed
answer replacement or keyword-based suppression was introduced.

## Security And Failure Coverage

- 27 live Python bridge/service authorization cases passed with zero inference:
  exact owner positive; forged subject/session/application/thread/customer/tenant/
  deployment/issuer/audience/expiry/lifetime/engine/scope/tools; missing/wrong
  service key; tampered grant; unavailable/protected tools/fields; browser-selected
  foreign resources; unauthenticated/invalid service requests. Owner and foreign
  state and both histories remained unchanged.
- The existing 21-case AI Fabric standard-runtime/receiver matrix passed too.
  No Java private authority was given to Python or model-editable parameters.
- Current source has 27 passing Python tests, strict mypy/Ruff and wheel build.
  They cover native read/repair/write/follow-up iteration, argument schemas,
  canceled goals, pre-registration cancellation, interrupted tool protocol,
  unreadable/uncertain write outcomes, no blind write replay and persistent usage.
- The existing demo has 38 passing Node tests. Hosted desktop/phone tests at
  1600/1280/768/390 passed; navigation/open/close caused zero model calls, with
  separate history, saved progress, no overflow, missing assets or page errors.
- Live Stop/recovery passed: the canceled request returned HTTP409 without fields
  changed; a fresh request on the same thread succeeded, preserving separate
  history and no false successful canceled turn. A cancellation accepted before
  registration also blocked the late WRITE run with HTTP409 and unchanged state/history.
  Markers are run-specific, expire in memory and do not block a new goal ID.
- Network uncertainty and malformed results are controlled failure-injection
  tests, not a claim that a production outage was deliberately caused.

## Release Operations

Images were built in CI and privately delivered with archive checksum verification
and `docker load`; no builds ran on the serving host and no broad GitHub token was
stored there. Coolify used its supported local-image fallback for private images.
The first native launch failed because the host's default HTTP probe assumed
curl/wget. The explicit Python health command fixed that hosting mismatch.

An initial browser check landed during the app rollout and saw the earlier
frontend; no model call was made. Stable-release reruns passed. Original failed
receipts/reports were retained rather than relabelled as successes.

At 22:15 UTC the persistent Python ledger accounted 80 model calls / USD2.3576225,
below the unchanged USD3 cap. Tracing was disabled and active credentials,
managed prompt bytes, images, limits and frozen target binding were independently
checked. Actual provider billing can be lower because cached input is conservatively
accounted at the standard input rate.
The update retained recorded usage and all configured caps, keys and volumes.
Only superseded task-owned CI archive copies were removed to limit artifact
storage; deployed/rollback archives, source, registry images and CI logs remain.

Owner clarification: one AI experience runs at a time. There is no cross-engine
conflict detector, draft version lock, merge coordinator or override approval.
Both engines read and update the same authoritative business records directly;
short atomic/idempotent saves and request/cancel/security/budget guards remain.

## Demonstration

[Phone-ready Python film](https://tcp-wants-demo-conversation.trycloudflare.com/player.html?video=python):
53 seconds, real three-turn PDF journey and saved forms, mouse highlights,
original speed, chapter navigation, no voiceover. Playback/seek/nonblank pixel
checks passed at 390/1280 and MP4 byte ranges returned HTTP206. Earlier staging films
were retained unchanged. The link is temporary, unlisted but not authenticated;
the host Mac, gallery and tunnel must remain online.

The presenter guide and raw ignored synthetic evidence live with the existing
demo's `DEMONSTRATION_GUIDE.md` / `verification/` directory in TheBaseRepo.
This finite qualification is not a guarantee of deterministic model reasoning,
financial compliance, durable background goals, OCR or malware scanning.

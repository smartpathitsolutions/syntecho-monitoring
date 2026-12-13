# M1 — Amended Offline Evidence and Validation Viewer Specification

**Decision:** Design amendments resolved. Proceed with authorized local implementation only after recording role availability and timebox agreement. No production changes, onboarding, active production tests or cutover.

## 1. Observed facts

These are supplied observations, not inspections performed for this response.

- E01: Task `86e3jr87v` is in backlog without subtasks; no verified estate inventory or operational results. Observation time unknown.
- E02: No connected Datadog tool, CLI on PATH or Datadog-specific environment-variable names were found. Observation time unknown; this does not prove missing instrumentation.
- E03: On **2026-11-11**, the supplied US5 URL redirected to login. Exact time unknown.
- E04: At **2026-11-11 16:56 UTC**, the authenticated UI showed:
  - **21 monitors:** 15 OK, 2 Alert, 4 No Data, 0 Warn.
  - **12 muted, 9 unmuted;** all without defined priority.
  - **10 log, 6 metric, 4 integration, 1 forecast.**
  - Host disk usage: Alert, unmuted. Production voicemail path: Alert, indefinitely muted.
  - No Data: fleet log budget guidance, Redis memory, production Lambda errors and staging Lambda errors.
  - Host monitor-pack tag: **7**; Twilio dialer service tag: **12**.
  - **11 hosts in a 15-minute window**, not verified fleet coverage.

E03 and E04 remain separate observations. Neither invalidates the other.

## 2. Gaps and proof limits

The live-data gate remains **unmet**. Organization identity, accountable owner, expected inventory, workload boundaries, reporting sources, tag policy, collection settings, ingestion overlap, usage/pricing/retention, routing/recovery semantics and cutover definition remain unverified.

E04’s observer, collection method and access sequence relative to E03 are **`unknown`**. Its UI description does not establish the collection method or supply a raw export.

Present repository state and sensitive-evidence access controls are unverified.

**Proof limits:**

- SHA-256 establishes integrity relative to intake bytes, not authenticity or fidelity to the original Datadog source.
- Monitor states do not prove notification delivery.
- “$50” in a name establishes neither spend nor enforcement.
- Offline simulations do not establish production coverage, costs, recovery, restoration or readiness.
- Scanning and a failed connection probe provide bounded assurance, not proof against arbitrary secrets or every possible network path.

## 3. Proposed implementation and custody

Use a standard-library local application, supplied text and synthetic fixtures only.

Deliver:

- `evidence/`: supplied text preserved byte-for-byte with a SHA-256 manifest. E01–E04 are references into preserved text, not rewritten or reconstructed artifacts.
- `register.json`: artifact IDs, source, scope, observation and collection times, timestamp precision, sanitization, limitations, supported claims and provenance fields.
- `claims.json`: evidence-linked observations, interpretations and proposals kept distinct.
- Synthetic inventory, tags, logs, costs and monitor fixtures.
- Machine-readable findings, inventory differences, gaps and T0–T8 results.
- Self-contained `report/index.html`, without external assets or network requests.
- Inert rollout/rollback draft and actual local tabletop record.

Missing timestamps remain `unknown`; E03 retains its known date without an invented time. Actual recorded intake times must not be replaced by injected report time.

**Labels:** supplied observations use `supplied-observation`, subtype `supplied-observation-summary`, with “not a raw export” prominent. Fixtures and hypothetical outputs use `synthetic`. No M1 output may carry an `export-backed` or `live-verified` evidence label. Reserve those labels for later qualifying evidence.

Initialize version control during setup if absent. Coordinator approves sanitization before evidence enters version control. Exclude credentials, raw customer events, message bodies, customer identifiers and unauthorized personal data. Do not silently redact preserved evidence: reject inadmissible intake.

Sensitive material is unnecessary for M1. Do not accept it into the proposed sibling `monitoring-sensitive-evidence/` until separate access controls are verified.

No credentials, deployment hooks, remote assets, SDK calls or Datadog write paths.

## 4. Roles and acceptance authority

| Responsibility | Assigned role |
|---|---|
| Sole author of implementation, fixtures, viewer and automated suite | Fable technical lead |
| Schemas, boundaries, gate criteria; independent QA execution and viewer review | Astra |
| Review of Astra’s schemas and gate criteria | Local coordinator |
| Custody, sanitization approval, tabletop record, final acceptance and gap-register sign-off | Local coordinator |

Astra runs QA from a **clean checkout of a pinned commit** and commits nothing to code, fixtures or tests. Defects return to Fable; fixes require a newly pinned QA run. If Astra contributes implementation, independent QA requires a fourth person; acceptance waits until that reviewer is assigned.

Record actual participant names in approval and QA records.

## 5. Exact offline acceptance

Proposed interface:

```text
python3 -m monitoring_local verify --offline --as-of 2026-11-11T17:00:00Z
```

Injected `as_of` governs deterministic evaluation, never evidence timestamps. Expected negative cases are successful tests only when the required rejection occurs; the overall suite exits zero only if all cases pass.

| Test | Required result |
|---|---|
| **T0 — isolation** | Run under an externally enforced deny-all network boundary covering the process and descendants, including DNS and loopback. Record the actual OS mechanism, configuration and active-state evidence; inability to enforce it blocks acceptance. Within that boundary, attempt a fixed, numeric, non-loopback TCP connection with a bounded timeout and no application payload; pass only on failure, recording destination and error/timeout. The failed probe alone is insufficient evidence of blocking. Datadog environment-variable names are absent; record names only, never values. Scan reports zero prohibited secrets, deployment hooks and write-capable API calls. A temporary generated fake-token fixture causes a non-zero scan exit. |
| **T1 — evidence** | Schema and reference validation pass. Every observational claim has a resolving artifact reference or explicitly unsupported `unknown` status; dangling references are rejected. Unknown timestamps display as such. QA independently recomputes hashes; evidence tampering fails. Zero `export-backed` and `live-verified` labels. Seeded raw-event/customer fields are rejected. E04 provenance fields remain `unknown`. |
| **T2 — inventory** | Fixture comparison yields exactly **2 additions, 1 removal, 1 change**. Identical or reordered snapshots yield zero differences. Malformed input fails. Missing expected inventory yields coverage `unknown`. |
| **T3 — tags** | Synthetic policy requires `env ∈ {production, staging}`. Compliant fixture: zero findings. Missing and invalid `env`: exactly one finding each, naming resource and key, with non-zero validator exit. |
| **T4 — logs** | First-match rules drop IDs 1–2 under rule one and only ID 3 under rule two, although rule two matches 2–3: **7 kept, 3 dropped**, rule drops **2 and 1**. Unmatched events remain kept. Sampling uses **keep if value < rate**, with values in `[0,1)` and rate in `[0,1]`. Stream `[0.1,0.7,0.4,0.9]` keeps exactly 2 at 50%, zero at 0%, all four at 100%. Value `0.5` at rate `0.5` is dropped. |
| **T5 — cost** | Parse decimal operands **from strings**, multiply without binary floating-point conversion, then round half-up to cents. Results: `100 × 0.10 = 10.00`; `25 × 0.20 = 5.00`; `3 × 0.335 = 1.01`. Zero volume with known price gives `0.00`; missing price or volume gives `unknown`. Identify synthetic units and assumptions. |
| **T6 — monitors** | Initial state is **OK**. Above: alert `>80`, recover `<70`; `60,85,75,65 → OK,Alert,Alert,OK`. Below: alert `<20`, recover `>30`; `40,15,25,35` yields the same. Threshold equality retains the last non-null state. Require recovery threshold below alert threshold for above monitors, and above it for below monitors; reject equal or inverted thresholds. Null displays `No Data` while retaining the last non-null state internally, initially OK. On the next numeric input, evaluate from that retained state: above `85,null,75,65 → Alert,No Data,Alert,OK`; below `15,null,25,35` yields the same. Initial null followed by deadband input returns OK. Routes are placeholders; output states **“No notification delivered.”** |
| **T7 — plans** | Every phase has entry, exit and approver fields. Every rollback step has a dependency and verification status. No restoration is verified without evidence; non-restorable effects are listed. Tabletop records actual attendees and time. No rollout executes. |
| **T8 — reproduction/viewer** | From a clean checkout, one command exits zero and produces HTML and JSON. Two runs with identical inputs, seeds and injected time produce byte-identical HTML and every JSON output. Exclude execution wall-clock times and durations from generated reports; retain fixed evidence timestamps. Store actual QA/review timing separately. Local viewer displays all E04 counts, observation time, 11 hosts/15-minute window, coverage `unknown`, unmet gate, evidence excerpts/links/hashes, limitations, unknowns and test results. |

Record negative-case expected rejection, observed exit code and diagnostic in machine-readable results.

## 6. Required acceptance proof package

Astra supplies:

1. Pinned commit hash and clean-tree evidence.
2. Independent manifest recomputation results.
3. Exact command, exit code, complete output, Python version and OS.
4. SHA-256 comparisons for HTML and **every JSON output** from both runs.
5. T0–T8 results, including all negative cases.
6. T0 boundary configuration/status, failed-probe output, scan results and environment-name check.
7. Viewer review with actual reviewer and time, confirming every T8 display requirement and prohibited-label absence.
8. QA record containing actual name, commit, time and discrepancies.

Coordinator supplies the schema/gate review, actual tabletop record, signed gap register and final acceptance decision. Human timestamps belong in separate review records; they are not invented or regenerated for reproducibility.

## 7. Later live-data gate and completion

Retain the proposed thresholds:

- Inventory, monitor state/routing, collection and retention: observed within the **24 hours preceding `as_of`**.
- Usage/cost: **seven complete UTC days**, ending no more than **48 hours** before `as_of`, with pricing effective for that period.
- Expected inventory: independently verified within **24 hours** of observed inventory.

Required categories remain organization/owner, approved read-only route/period, expected inventory and ownership, observed workload inventory, sources/integrations/ingestion timestamps, monitors/mutes/routes, collection/filter/index/retention, and usage/pricing. Each needs scope, timestamps and completeness/pagination evidence or owner-confirmed non-applicability. Missing categories block related conclusions; historical evidence remains historical.

The **three-working-day local timebox is a proposal**, not an estimate or commitment. Record agreement without waiting for estate discovery; defer production staffing, budget and timeline.

**Accept M1 only when T0–T8 pass, independent QA and viewer review are recorded, evidence is intact, and the coordinator signs the gap register and final acceptance.** Estate unknowns may remain explicitly unknown.

No implementation, inspection or tests were performed for this response.
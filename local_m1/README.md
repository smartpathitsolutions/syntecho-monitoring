````markdown
# Monitoring System — M1 offline evidence and validation viewer

Local, offline, standard-library tooling for the M1 specification.
**No production changes, onboarding, active production tests or cutover.**
No credentials, SDK calls, remote assets, deployment hooks or Datadog write paths.

Status: **not accepted.** Nothing in this repository was executed, inspected or tested when this README was written. Every sign-off in section 8 is unrecorded.

This file sits in the scanned tree (T0). Do not add credentials, API hostnames or HTTP-client examples to it.

## 1. One command

Run from the directory holding the modules and the snapshot:

```text
python3 verify.py --offline --as-of 2026-11-11T17:00:00Z
```

Inside a macOS deny-network sandbox it runs twice: T0 probes and scan, the `test_m1` suites (T1–T8), evidence hash recomputation, and the HTML/JSON build. It then compares both runs by SHA-256.

| Exit | Meaning |
|---|---|
| 0 | Both runs passed and outputs are byte-identical |
| 1 | A check failed or outputs differ |
| 2 | Blocked: boundary not enforceable or input unusable. Blocks acceptance. |

Output goes to `--output` (default `SNAPSHOT/verify-out`), which must be absent or empty:

```text
run-1/, run-2/        staged evidence copy, results.json, report/index.html, report/report.json
run-1.log, run-2.log  sandboxed command, exit code, complete output, Python version, OS
verification.json     boundary configuration, run exit codes, per-file hash comparisons
```

`--as-of` is an injected evaluation time and never an evidence timestamp. It is not read from the clock.

Partial commands, which are not acceptance runs:

```text
python3 -m unittest test_m1                                   # T1–T8 suites, no boundary
python3 viewer.py --snapshot . --as-of 2026-11-11T17:00:00Z   # report only, to ./report
```

## 2. Requirements

- macOS with an executable `/usr/bin/sandbox-exec`. On any other platform the command exits 2.
- `python3`, standard library only. The minimum version is not verified.
- No environment-variable names starting with `DD_` or `DATADOG`. Names are recorded, never values.
- A snapshot directory (`--snapshot`, default `.`) containing:
  - `evidence/manifest.json`: file name → lowercase SHA-256 hex, covering every file in `evidence/`.
  - `evidence/<name>`: supplied text preserved byte-for-byte.
  - `register.json`: a list of artifacts with `id`, positive integer `version`, `sha256` matching a manifest digest, and `label` of `supplied-observation` or `synthetic`. It must include `E04`, with `provenance.observer`, `collection_method` and `access_sequence` all `unknown`.
  - `claims.json`: a list of claims with `id`, `kind` (`observation`, `interpretation` or `proposal`) and versioned `references` (`E04@1`). An observation without references needs `status: "unknown"`.
- The scanned tree must hold no deployment files (`Dockerfile`, `*.tf`, `.github/` and similar), no non-sample git hooks, and no secret or HTTP-write patterns.

The viewer fails closed and writes nothing on tampered or unlisted evidence, dangling references, the reserved labels `export-backed` and `live-verified`, raw-event, customer or credential field names, or E04 provenance other than `unknown`.

## 3. Files

| File | Role |
|---|---|
| `analysis.py` | Pure functions for T1–T6 |
| `viewer.py` | Snapshot validation, `index.html` and `report.json` |
| `test_m1.py` | `unittest` suites T1–T8 over in-file fixtures |
| `verify.py` | T0 boundary, probes, scan, suite launch, two-run comparison |

## 4. Observed facts

These are supplied observations, not inspections performed here. They are summaries, **not raw exports**.

- **E01** (time unknown): task `86e3jr87v` is in backlog without subtasks. It supplies no verified inventory or operational results.
- **E02** (time unknown): no connected Datadog tool, CLI on PATH or Datadog-specific environment-variable names were found. This does not prove missing instrumentation.
- **E03** (2026-11-11, time unknown): the supplied US5 URL redirected to login.
- **E04** (2026-11-11 16:56 UTC, authenticated UI):
  - 21 monitors: 15 OK, 2 Alert, 4 No Data, 0 Warn.
  - 12 muted, 9 unmuted; none with a defined priority.
  - Types: 10 log, 6 metric, 4 integration, 1 forecast.
  - Tags: host monitor-pack 7, Twilio dialer service 12.
  - Alert: host disk usage (unmuted) and production voicemail path (indefinitely muted).
  - No Data: fleet log budget guidance, Redis memory, production Lambda errors, staging Lambda errors.
  - 11 hosts in a 15-minute window, which is not verified fleet coverage.
- **Later supplied text** (inspection stated complete 2026-11-11 17:00 UTC; not part of E01–E04 and not registered):
  - It states an observer (delegated discovery analyst) and a method: read-only inspection of the signed-in owner's work Chrome profile, after the login redirect and the owner's sign-in.
  - Integrations: eight installed catalog entries. Five showed Installed (Amazon ECS on AWS Fargate, AWS Lambda, Container, Python, Webhooks). Three showed Missing Data (Nginx, Redis, TLS).
  - Metrics Overview: 12.5k total/standard and zero custom metrics for one month; 14 active agents and two cloud integrations. These use different entities and windows from the 11 hosts and must not be used to infer missing hosts.
  - APM home showed service-instrumentation onboarding.
  - Logs volume and retention could not be read.

E03 and E04 are separate observations; neither invalidates the other.

## 5. Gaps and actual limitations

**Estate**

- The live-data gate is **unmet**. Still unverified: organization identity, accountable owner, expected inventory, workload boundaries, reporting sources, tag policy, collection settings, ingestion overlap, usage/pricing/retention, routing/recovery semantics and cutover definition.
- Coverage is `unknown` because there is no independent denominator.
- Also unverified: log volume, per-index retention, charges, trace counts, instrumented-service coverage and alert delivery.

**Open conflict for the coordinator**

- T1 requires E04 provenance to stay `unknown`, and the code enforces it. The later supplied text states an observer, method and access sequence.
- This is not reconciled. If that text is preserved it is displayed verbatim while the E04 fields stay `unknown`.
- Any reconciliation must be a new artifact version, never an edit, and it needs a specification change.

**Not delivered**

- The real `evidence/`, `register.json`, `claims.json` and manifest do not exist yet. Until they are taken in, the single command exits 2.
- There is no intake or manifest-generation tool.
- The proposed `python3 -m monitoring_local verify` entry point does not exist; `verify.py` stands in for it.
- The report is written to `verify-out/run-N/report/`, not `report/index.html`.
- There are no standalone synthetic fixture files and no machine-readable inventory-difference or findings outputs. T2–T7 run on fixtures inside `test_m1.py`.
- There is no inert rollout/rollback draft and no tabletop record. T7 is a test-local structural check of a synthetic plan and cannot establish that attendees or times are actual.
- T1–T8 negative cases are recorded per suite (exit code, tests run), not per case with a diagnostic as the specification requires. Only the T0 fake-token case is recorded per case.

**Tooling**

- The boundary is `sandbox-exec -p "(version 1)(allow default)(deny network*)"`, applied by the launcher to its own child runs.
  - `sandbox-exec` is deprecated and `sandbox_check` is undocumented.
  - Whether this satisfies "externally enforced" is an unreviewed gate-criteria decision.
  - DNS denial is evidenced by payload-free connects (UDP port 53 and the resolver's Unix socket), not by a lookup.
- The scan is pattern-based. Scan and probes give bounded assurance, not proof against arbitrary secrets or every network path.
- The viewer displays the E04 counts only as carried in `claims.json` and the preserved text. The claim field names are a fixture assumption.
- The viewer shows recorded results only. The cross-run hash comparison lives in `verification.json`, not in the HTML.
- Known defect, returned to the author: `analysis.validate_register` accepts an artifact with no `id` (it formats as `None@1`).
- Repository state and sensitive-evidence access controls are unverified. Whether version control is initialized is also unverified.

**Proof limits**

- SHA-256 shows integrity relative to intake bytes, not authenticity or fidelity to the Datadog source.
- Monitor states and definitions do not prove notification delivery.
- "$50" in a monitor name establishes neither spend nor enforcement.
- Offline simulations establish no production coverage, cost, recovery, restoration or readiness.

## 6. Evidence custody

These steps come from the specification. None is recorded as performed.

1. Initialize version control if absent.
2. The coordinator approves sanitization **before** evidence enters version control.
3. Reject inadmissible intake: credentials, raw customer events, message bodies, customer identifiers, unauthorized personal data. Never silently redact.
4. Preserve the supplied text byte-for-byte in `evidence/` and record each file's SHA-256 in `manifest.json`.
5. Register E01–E04 as references into the preserved text, not as rewritten artifacts.
   - Label `supplied-observation`, subtype `supplied-observation-summary`.
   - Missing timestamps stay `unknown`. E03 keeps its date without an invented time.
   - Recorded intake times are never replaced by `--as-of`.
6. Never redefine a published `id@version`. New information enters as a new version.
7. Use no `export-backed` or `live-verified` labels in M1.
8. Accept no sensitive material. Do not use `monitoring-sensitive-evidence/` until separate access controls are verified.

## 7. Local acceptance steps

**QA (Astra; commits nothing to code, fixtures or tests)**

1. Make a clean checkout of a pinned commit. Record `git rev-parse HEAD` and an empty `git status --porcelain`.
2. Run the single command. Record the exact command, exit code, complete output, Python version and OS.
3. Recompute the manifest hashes independently and compare them with `results.json` → T1 `manifest_recomputation`.
4. Check that every row in `verification.json` → `comparisons` matches: HTML and every JSON output, both runs.
5. Review T0 in `run-N/results.json`: boundary command, `sandbox_check`, denied probes for the process and its descendant, the failed probe to `192.0.2.1:9`, the scan results, the environment-name check, and the fake-token rejection.
6. Review T1–T8 and all negative cases against the specification, given the per-suite limit in section 5.
7. Open `run-1/report/index.html` locally. Confirm:
   - all E04 counts and the observation time;
   - 11 hosts in a 15-minute window;
   - coverage `unknown` and the gate unmet;
   - evidence excerpts, links and hashes;
   - limitations, unknowns and test results;
   - no reserved labels.
8. File a QA record with actual name, commit, time and discrepancies. Human timestamps stay in review records, never in generated reports.

**Rollout and rollback (local only; proposals except where taken from the specification)**

- No rollout executes. The rollout/rollback draft is inert.
- Every phase needs entry, exit and approver. Every rollback step needs a dependency and a verification status.
- No restoration is verified without evidence. Non-restorable effects must be listed.
- The coordinator records the actual tabletop attendees and time.
- Defects return to Fable. Every fix needs a newly pinned commit and a full QA rerun.
- Proposed local rollback: return to the previous pinned commit and discard generated `verify-out/` and `report/`. `evidence/` is never edited. No production state exists to restore.

**Accept M1 only when** T0–T8 pass, independent QA and viewer review are recorded, evidence is intact, and the coordinator signs the gap register and final acceptance. Estate unknowns may remain explicitly unknown.

## 8. Unverified sign-offs

No receipts exist. Actual participant names are not recorded for any role.

| Item | Owner | Status |
|---|---|---|
| Role availability | Coordinator | not recorded |
| Timebox agreement (three working days is a proposal, not a commitment) | Coordinator | not recorded |
| Sanitization approval | Coordinator | not recorded |
| Schema and gate-criteria authorship | Astra | not recorded |
| Schema and gate-criteria review | Coordinator | not recorded |
| T0 boundary mechanism accepted | Astra / Coordinator | not recorded |
| E04 provenance conflict decision | Coordinator | not recorded |
| Pinned-commit QA run and proof package | Astra | not recorded |
| Viewer review | Astra | not recorded |
| Tabletop record | Coordinator | not recorded |
| Gap register signature | Coordinator | not recorded |
| Final acceptance | Coordinator | not recorded |
| Fourth reviewer (only if Astra contributes implementation) | unassigned | not recorded |

## 9. Proposals (later gate; nothing here is met or scheduled)

- Inventory, monitor state/routing, collection and retention observed within the 24 hours before `as_of`.
- Usage and cost over seven complete UTC days ending no more than 48 hours before `as_of`, with pricing effective for that period.
- Expected inventory independently verified within 24 hours of observed inventory.
- Each category needs scope, timestamps and completeness/pagination evidence, or owner-confirmed non-applicability. Missing categories block related conclusions.
- Tooling follow-ups:
  - a `monitoring_local` entry point;
  - an intake/manifest tool;
  - per-case negative results;
  - standalone fixtures;
  - the rollout/rollback draft with a T7 validator over the real record.
````

**CHANGES REQUIRED**

The discovery-first, local-only boundary is right and I approve it. The specification cannot yet serve as the baseline because its acceptance checks are not pass/fail testable and the approval sequence contradicts itself. The changes are small, and no production change is involved or proposed. I ran nothing and inspected no systems.

## Decisions

- **Approved:** local-first scope, an inert-configuration rule, the synthetic / export-backed / live-verified labels, the live-data gate at status "unmet", and no implementation staffing now.
- **Approved:** the six reconciled positions in section 2, including direction-aware recovery and treating a snapshot as a baseline rather than proof of restorability.
- **Not approved as written:** the section 3 acceptance checks, the gate wording in section 4, and step 1 of section 6.

## Observed facts

- My only evidence is the proposal text; I have not seen task 86e3jr87v, so its section 1 statements about the task are reported, not confirmed.
- No Datadog connector, CLI or credential is exposed to me in this session, which is consistent with the proposal.
- The session environment reports that the working directory is not a git repository.
- Two section 1 items are constraints, not observations: "changes are not authorized" and "scope agreement must precede assignment". They should be relabelled.

## Gaps

- **Sequencing contradiction:** step 1 of section 6 requires budget and timeline approval, but section 5 says these cannot be estimated until estate size is known, which needs the gate at step 3.
- **Unfalsifiable gate terms:** "sufficiently complete" and "sufficiently recent" in section 4 have no thresholds.
- **Untested boundary:** inertness, the absence of credentials and sanitization are asserted but have no test.
- **Vague checks:** "tests pass" and "counts match" have no expected values, tolerances or negative cases.
- **Undefined sanitization:** no rules or owner, and no named location for sensitive evidence.
- **Still open from the proposal:** organization owner and identity, expected estate, tag standard, pricing and usage, routing, and the meaning of "cutover".

## Required changes (proposals)

1. Limit step 1 to a timeboxed discovery budget, and defer the implementation budget and timeline to step 5.
2. Define gate thresholds: maximum artifact age for "current" claims and the required artifact list for "complete".
3. Replace the section 3 checks with the tests below.
4. Add sanitization rules and an owner for them.
5. Relabel the two constraints in section 1.

## Local acceptance tests (proposals)

All run offline on synthetic fixtures.

| ID | Area | Passes when |
|---|---|---|
| T0 | Isolation | The full suite passes with network access blocked and no Datadog environment variables set. A repository scan finds zero keys, tokens, deployment hooks or write-capable API calls. A seeded fake secret in a fixture makes the scan fail. |
| T1 | Evidence register | Every entry validates against the schema. Every current-state claim resolves to an artifact ID or is marked `unknown`. A seeded orphan claim fails the check. While the gate is unmet, no result is labelled `live-verified`. |
| T2 | Inventory diff | A fixture pair with known N additions, M removals and K changes reports exactly those. Identical and reordered snapshots give an empty diff. A malformed snapshot is rejected with an error. Without an expected inventory, coverage outputs `unknown`, not a percentage. |
| T3 | Tag linter | The compliant fixture gives zero findings. The missing-key and invalid-value fixtures each give exactly one finding naming the resource and key. Findings give a non-zero exit code. Output marks the standard as `proposed`. |
| T4 | Logs | Replaying a fixed event set gives exact keep/drop counts per rule. Sampling with a fixed seed gives an exact count, and 0% and 100% give none and all. Overlapping rules resolve in documented order. Unmatched events are kept. |
| T5 | Cost model | Three hand-computed cases match exactly at the stated rounding. Zero volume gives zero cost. A missing price or usage input gives `unknown`, never zero. Every output carries `synthetic` and its assumptions. |
| T6 | Monitors | Definitions pass the schema. An "above" monitor requires recovery below the alert threshold, a "below" monitor the reverse, and inverted configurations are rejected. Scripted series produce the expected OK→Alert→OK transitions for both directions. A value between the two thresholds holds the current state. No-data behaviour is explicit. Routing contains placeholders only, and output states that no notification was delivered. |
| T7 | Rollout and rollback | Every phase has entry criteria, exit criteria and an approver role. Every rollback step lists its restoration dependency and is marked `verified` or `unverified`. A list of non-restorable effects exists. The tabletop review is recorded with attendees and nothing is executed. |
| T8 | Reproducibility | One command from a clean checkout runs everything. Two runs produce byte-identical reports, using fixed seeds and injected timestamps. |

Passing T0–T8 proves artifact behaviour only. It does not prove Datadog coverage, spend or readiness.

## Remaining prerequisites

- **Before local work starts:**
  - sign-off on the boundary and the amended step 1;
  - a version-controlled workspace;
  - a separate access-controlled location for sensitive evidence;
  - sanitization rules.
- **Before the live-data gate:**
  - a named organization owner and confirmed organization identity;
  - an approved read-only evidence route and period;
  - the gate thresholds;
  - the expected host and service inventory.
- **Before any implementation authorization:**
  - a definition of "cutover";
  - a named approver and on-call representative;
  - implementation subtasks;
  - a rollback plan whose restoration steps have been reviewed.
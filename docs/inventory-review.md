**APPROVED**

The amended specification resolves all four recorded corrections, so local M1 implementation may start once role availability and timebox agreement are recorded, as the spec itself requires. This approves the design only, not M1 acceptance or any production step. I ran nothing and inspected nothing; the review rests only on the two texts supplied.

## Observed facts

| Recorded correction | Status in the revision |
|---|---|
| 1. Roles and named approvers | Met. Section 4 adopts the assignment, including the clean pinned-commit checkout, the fourth-person rule and actual names in records. |
| 2. Label | Met. `supplied-observation` replaces `export-backed`, and T1 asserts zero `export-backed` and `live-verified` labels. |
| 3. E04 provenance | Met. Observer, method and access sequence are `unknown` in Section 2, and T1 asserts the fields stay `unknown`. |
| 4. T0 | Met and strengthened. The probe passes only on failure, and an externally enforced network boundary is also required. |
| 4. T4 | Met. The rule is "keep if value < rate", and the equality case (0.5 at 0.5) is dropped. |
| 4. T5 | Met. Decimal operands are parsed from strings and rounded half-up. |
| 4. T6 | Met. Initial state is OK, and the transition out of `No Data` evaluates from the retained last non-null state. |
| 4. T8 | Met. Wall-clock times and durations are excluded from reports, and human timing is stored separately. |

- **Acceptance evidence:** Section 6 covers every item in my required list.
- **New T6 arithmetic:** the added sequences are correct. Above, `85,null,75,65` gives Alert, No Data, Alert, OK; below, `15,null,25,35` gives the same.
- **T4 sampling:** the stream `[0.1,0.7,0.4,0.9]` keeps 2 at 50%, 0 at 0% and 4 at 100% under the stated rule.
- **E04 counts:** they are unchanged and still sum to 21 by state, mute status and type.
- **Proof limits:** the hash limit, and the limits of the scan and probe, are now stated explicitly.
- **Isolation:** the revision contains no production change, credential use or Datadog write path.

## Gaps

- **Start conditions not yet met:** no role availability, actual participant names or timebox agreement are recorded.
- **T0 mechanism unidentified:** the OS mechanism for the deny-all boundary is not chosen. The spec says inability to enforce it blocks acceptance, so this is an open risk to M1.
- **E04 detail I cannot cross-check:** "all without defined priority" and the per-monitor mute details are not in my earlier review, and the original discovery text is not supplied here.
- **Repository and access controls:** both are unverified, as the spec states.
- **Estate gaps:** all stand, and the live-data gate remains unmet.
- **Production evidence:** none exists. Passing M1 will prove only local artifact behaviour.

## Proposals (non-blocking)

1. **T0 first:** identify and demonstrate the network-boundary mechanism on day one, since failure there blocks acceptance regardless of other work.
2. **T1 wording:** split the independent hash recomputation out of the automated test. The suite checks the manifest, and Astra's separate recomputation belongs in the Section 6 package.
3. **E04 check:** the coordinator confirms the E04 priority and mute details against the preserved evidence text at intake.
4. **Timebox and thresholds:** the three-day timebox and the Section 7 gate thresholds remain proposals, not commitments.
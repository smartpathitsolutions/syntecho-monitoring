# APPROVED: local design baseline only; no production action is approved

The amended ADR closes all seven blocking corrections from the prior review, and I found no statement in it that contradicts the supplied evidence. I checked it only against the two documents supplied here, not against the underlying Datadog discovery.

## Approval scope

| Item | Decision |
|---|---|
| ADR as the design baseline (foundation, isolation rules, gate structure) | **Approved** |
| Phase 0 as a plan of local, read-only work | **Approved as a plan**; starting it still needs the owner's read-only access grant and named participants, which the ADR does not assert |
| Trial architecture as final (collector, log backend, Grafana Alerting) | **Not approved**; stays conditional on the Phase 0 and Phase 1 gates |
| Provisioning, integration activation, telemetry routing, alert routing, cutover, decommission | **Not approved**; each needs separate authorization |
| Remediation or unmuting of any existing monitor | **Not approved** and outside this project |

## Observed facts

**Corrections closed in the text**

| # | Correction | Where it is closed |
|---|---|---|
| 1 | One evaluator, availability consequence, out-of-band heartbeat | §4: Grafana Alerting is the sole evaluator and paging-critical, a single VM is contra-indicated, and an external watchdog is added |
| 2 | Named Twilio track | §5: per-monitor classification of all 12, with an accountable role and a track exit |
| 3 | Signal-path table | §5: all six required columns are present, and the collector is not final until the table is completed |
| 4 | Testable isolation | §6: non-sharing list, shared-compute contra-indication and a Phase 1 acceptance check |
| 5 | Cost boundary | §8: baseline, numeric envelope, collector-enforced limits, costed overlap and stop rule, all before Phase 2 |
| 6 | Dispositions at Phase 0 exit | §9: every monitor gets a severity and one of four dispositions, which define "required alert" |
| 7 | Parity scope | §9: non-monitor assets are inventoried or explicitly excluded |

The non-blocking items are also in: entry and exit criteria per phase, the 0 Warn count, the Logs observation, and the conditions that flip managed-first.

**Consistency checks**

- **Totals:** states (15 + 2 + 4), mute status (12 + 9) and types (10 + 6 + 4 + 1) each sum to 21.
- **Integrations:** the eight listed entries match the count of eight, and none is Twilio.
- **No Data:** the four monitors are enumerated.
- **Tags:** 12 Twilio plus 7 host-pack leaves two monitors untagged or overlapping, which the cross-tabulation will resolve.

**Not verifiable from what I was given**

These ADR statements cite sources that were not supplied to me. They are internally consistent, but I accept them as reported rather than confirmed:

- the snapshot timestamps and the US5 site;
- the 15/2/4 state split and the names of individual monitors;
- the Fargate, Lambda and Container entries and the APM onboarding observation;
- the `$50` monitor name, the login redirect and the historical inventory request;
- the owner's separate-instance decision.

## Gaps

**Evidence gaps (correctly listed by the ADR, still open)**

- The monitor ledger and cross-tabulation, including the source signals of the 12 Twilio monitors.
- Current signal paths: every row of the table reads "Unknown".
- The infrastructure denominator.
- Log volume, retention, billing and active series.
- Notification delivery and the non-monitor assets.
- The existing Grafana collision statement.
- Named owners: every role is a role, not a person.
- The numeric envelope and the watchdog provider.

**Defects in the ADR text (new findings)**

1. **Phase 0 sequencing is circular.** Phase 0 must "complete" the Twilio track and the signal-path table. Both require a supported target path and target query design, which depend on the log backend and collector chosen in Phase 1.
2. **Phase 0 exit is looser than §5.** The exit allows signal paths with "uncertainties explicitly accepted", while §5 requires a verified current path for every required signal before collector approval.
3. **Heartbeat coverage is ambiguous.** A single heartbeat through the metrics path would not detect a dead log pipeline, and logs are the largest alert class.
4. **Watchdog is not a cutover precondition.** Phase 2 tests it, but Phase 4 entry does not require it to be live and owned.
5. **No log-content classification step.** Residency and tenancy are flip conditions for managed-first, but no phase classifies what the dialer and voicemail logs contain before a managed backend is tested with real queries. That this content is sensitive is a risk, not an observed fact.
6. **Gate approvers are unnamed.** "Owner-approved" exits do not say who signs each gate.
7. **Active-series measurement before Phase 2 may not be obtainable from Datadog.** The ADR does not say what happens if it is not.
8. **The operational referral is unactioned.** One Alert-state monitor is unmuted with unverified delivery, and one production monitor is indefinitely muted. The ADR states that no owner contact is evidenced.

## Proposals

These are conditions on the approval. Fold them into the revision at Phase 0 exit; no resubmission is needed before Phase 0 starts.

1. **Split the Twilio track and the path table.** Phase 0 delivers classification, current paths and dispositions. Phase 1 delivers target paths, queries and acceptance plans.
2. **Tighten the Phase 0 exit.** Accepted uncertainty may cover only signals whose monitors are dispositioned "retire". Every other signal needs a verified current path.
3. **Require one heartbeat per pipeline.** Metrics and logs each get one, passing through evaluation and delivery.
4. **Add the watchdog to Phase 4 entry.** It must be live, owned and tested before any paging route moves.
5. **Add log-content classification to Phase 0.** The security owner signs it off before any parity test uses real log data.
6. **Name a signer for each gate.** The Twilio track owner must be named before Phase 0 starts.
7. **Allow a fallback for active series.** If it cannot be measured read-only, a documented estimate plus a conservative collector limit is acceptable, to be confirmed by measurement in Phase 2.
8. **Update the status line.** Suggested wording: "Accepted as design baseline; trial architecture conditional on Phase 0/1 gates; no implementation authorized."
9. **Send the referral now.** A person should report the disk alert and the muted voicemail alert to the infrastructure and dialer owners today, as an operational matter outside this project.

I activated no external systems, contacted no owners and made no production changes in this review.

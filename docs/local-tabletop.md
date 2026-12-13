# Monitoring System local tabletop

## Local exercise scenario

The new separate Grafana environment is proposed. A shadow host disk rule fires but the equivalent Datadog alert does not; a Twilio voicemail monitor is muted. The available estate denominator, deployed ingestion path, notification delivery, costs and restoration are unknown. No operational change or notification is authorized.

| Phase | Entry | Exit | Approver |
| --- | --- | --- | --- |
| Evidence baseline | Authorized read-only scope | Timestamped source and unknowns captured | Local coordinator |
| Local reproduction | Approved local design and sanitized input | Isolated checks and independent viewer review pass | Architect |
| Shadow trial, proposed | Separate provisioning authority and owners | Per-rule parity and measured cost reviewed | Infrastructure owner |
| Paging migration, proposed | Separate per-route approval, on-call schedule and rollback drill | A single paging route for each approved group and verified recovery | On-call owner |
| Retirement, proposed | Accepted overlap with retained evidence and explicit retirement approval | Retention requirements and incident recovery recorded | Service owner |

| Rollback action | Dependency | Verification |
| --- | --- | --- |
| Do not promote shadow notifications | Confirm existing route remains authoritative | Production behavior unverified |
| Preserve existing Datadog monitors/pages | Read-only baseline and approved owner | Actual notification delivery unverified |
| Disable future shadow route if needed | Trial-specific rollback permission, configuration history | Unverified; no route provisioned |
| Revert future collector change | Versioned config, previous artifact and explicit permission | Unverified; no collector changed |

Missed notifications, elapsed incident time, discarded telemetry, and expired retention cannot be recovered solely from a configuration snapshot. Named humans, a production deployment and a recovery trial are required before operational acceptance.

## Recorded local exercise

Coordinator facilitated these asynchronous role responses. No paging or production action ran.

### Architect

gpt-6-astra · 2026-11-11T17:31:15.351583+00:00 · 61116a8b-c3b9-40d0-8810-c0953fc8aae6

**Observed facts:** This is a local tabletop, not production verification. Shadow disk alert fires; Datadog’s equivalent does not. Twilio voicemail monitoring is muted. No changes or notifications are authorized.

**Gaps:** Estate denominator, deployed ingestion, delivery, costs and restoration are unknown; parity and recovery remain unverified.

**Proposals:** Block promotion; preserve existing paging authority. Record timestamped sources, discrepancies, unknowns and configuration history. Reproduce with sanitized inputs and independent review. Require named owners, route approval and a recovery drill before migration. Future rollback needs permission and versioned artifacts; snapshots cannot recover missed notifications, elapsed incident time, discarded telemetry or expired retention.

### Lead

claude-fable-5-2 · 2026-11-11T17:31:10.913469+00:00 · d0059850-adfe-4aa8-9707-5794406bd7dd

**Tabletop exercise only: not production verification; nothing here was checked against live systems.**

**Observed (scenario):**
- Shadow disk rule fired; the Datadog equivalent did not.
- Twilio voicemail monitor is muted.
- No route provisioned, no collector changed.

**Gaps:**
- Estate denominator, ingestion path, notification delivery, costs and restoration are unknown.
- Which system is correct is undetermined.

**Proposals (no production changes):**
- Datadog stays authoritative; do not promote shadow notifications.
- Record the divergence with timestamps, sources and unknowns under read-only scope; the local coordinator approves.
- Reproduce locally with sanitized input.
- Recovery is unverified: it needs named owners and a recovery trial. Missed pages cannot be recovered from snapshots.

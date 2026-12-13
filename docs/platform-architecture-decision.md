# ADR: Monitoring System production-target architecture

**Status:** Approved as a local design baseline by the technical lead at 2026-11-11T17:25:28.813709+00:00; trial choices remain gated  
**Scope:** Production-target replacement architecture, separate from the offline viewer  
**Authority:** Design only. No provisioning, integration activation, production changes or Datadog cutover is authorized.

## 1. Proposed decision

Use the following foundation for an approved parallel trial:

| Layer | Proposed choice |
|---|---|
| Collection | One collector distribution fleet-wide: **OpenTelemetry Collector**, subject to completing and approving the signal-path table |
| Metrics | Managed Prometheus-compatible backend |
| Logs | Managed log backend selected through actual log-query parity tests |
| Grafana | New, separate **managed Grafana instance** |
| Alert evaluation | **Grafana Alerting**, as the sole target-system alert evaluator |
| Traces | None until a diagnostic or parity requirement is verified |

Exporters or managed integrations may supplement the collector only where a required monitor needs a signal the collector cannot supply. They must not introduce a second collector distribution or an unowned parallel ingestion path.

During shadow operation, Datadog remains authoritative for production paging; Grafana alerts go only to approved test destinations. At cutover, each alert group has exactly one authoritative production paging route.

These are proposed choices, not approved deployments. Collector selection is not final until current and target signal paths are verified.

### Decision rationale

The observed snapshot is limited: 11 hosts in a 15-minute window and 21 monitors. The full estate remains unknown. No self-hosted operational owner has been established in the supplied evidence, and no measured volume or cost supports Mimir, dedicated EC2 or self-hosted HA Grafana.

Logs are the largest monitor class—10 of 21—and their volume, retention and query requirements remain unverified. **Log-query parity therefore leads backend selection.**

Managed-first must be reconsidered if:

- Residency or tenancy requirements cannot be met.
- Required log queries or alert behavior fail parity testing.
- Measured costs exceed the approved numeric envelope.

These outcomes trigger redesign and renewed approval, not automatic self-hosting. Self-hosting remains viable only with demonstrated feasibility, named operating ownership, capacity, recovery design and approved economics.

## 2. Observed evidence

**Source:** Supplied read-only Datadog US5 UI discovery. Monitor/host snapshot: **2026-11-11 16:56 UTC**. Aggregate inspection completed: **17:00 UTC**.

| Area | Observed fact |
|---|---|
| Monitors | 21 published: 15 OK, 2 Alert, 4 No Data, **0 Warn** |
| Muting and priority | 12 muted, 9 unmuted; none had a defined priority |
| Types | 10 log, 6 metric, 4 integration, 1 forecast |
| Tags | 7 host monitor-pack; 12 Twilio dialer service |
| Alert state | Host disk usage unmuted; production voicemail path indefinitely muted |
| No Data | Fleet log budget guidance, Redis high memory, production/staging Lambda errors |
| Hosts | 11 in a 15-minute window |
| Metrics Overview | 12.5k total/standard available metric names and zero custom over one month; source card reported 14 active agents and 2 cloud integrations |
| Integrations | Eight catalog entries in the Installed section. Fargate, Lambda, Container, Python and Webhooks displayed Installed; Nginx, Redis and TLS displayed Missing Data |
| Twilio integration evidence | None of those eight entries was Twilio; this does not establish absence of other Twilio signal paths |
| APM | Instrumentation onboarding displayed; production trace coverage unverified |
| Logs | Configuration navigation was visible. Reliable volume and retention summaries could not be read before repeated navigation deadlines |

The earlier login redirect preceded the owner’s sign-in and does not contradict the authenticated observations. Missing discovery tools or credentials do not demonstrate missing instrumentation.

Host, agent and metric counts describe different entities and windows. **12.5k metric names is not active-series cardinality and cannot size or price the replacement.** The `$50` monitor name establishes neither spend nor a spending control.

The historical inventory request records requested coverage and acceptance criteria, not verified infrastructure, costs, retention or alert results.

## 3. Gaps and inferred risks

### Unverified information

- Independent infrastructure denominator, environments, workload boundaries and owners.
- Monitor type × tag × state × mute cross-tabulation.
- Exact queries, thresholds, grouping, windows, delays, missing-data behavior, suppression and recovery conditions.
- Source signals for each of the 12 Twilio-tagged monitors.
- Notification endpoints, actual delivery, escalation and recovery delivery.
- Dashboards, SLOs, synthetics and scheduled downtimes.
- Current log and metric paths by workload class, including application-code coupling to Datadog.
- Agent placement, integration scope, freshness and duplicate ingestion.
- Active series, sample rates, measured log volume, retention, charges and contractual obligations.
- Existing Grafana’s location and collision boundaries, to be obtained from an owner statement—not by inspecting it.
- Named operating owners and approved availability, ingestion-lag and recovery objectives.

### Risks, not established failures

Muted or No Data monitors may conceal problems or reflect intentional policy. Installed integrations do not establish fresh or complete coverage. Twilio-tagged monitors may use different source signals; they must not be assumed to be log-derived. Forecast behavior may require redesign. Parallel ingestion and alerting may increase costs or confuse responders.

### Immediate operational referral

The unmuted disk alert and indefinitely muted production voicemail alert should be reported promptly to their respective infrastructure and dialer/application owners, outside this migration project.

**No notification or owner acknowledgement is evidenced here.** This ADR neither claims to have contacted owners nor authorizes remediation or unmuting.

## 4. Proposed architecture and availability

```text
Approved workload signals
  ├─ EC2 / containers / Fargate / Lambda
  └─ Application and integration signals
                  |
       OTel Collector distribution
       approved adapters where necessary
       redaction, filtering, bounded queues,
       enforceable ingestion limits
                  |
       +----------+----------+
       |                     |
 Managed Prometheus-    Managed log backend
 compatible metrics    selected by query parity
       |                     |
       +----------+----------+
                  |
       NEW separate managed Grafana
       visualization + Grafana Alerting
                  |
       Approved notification destinations

Independent external watchdog
       ↑ expected end-to-end heartbeat
       └─ separate failure notification route
```

Grafana is not telemetry storage. Collection and storage must continue without a dashboard session.

### Alert evaluation decision

Grafana Alerting is the single target-system evaluator for migrated alerts. Backend alert rules must not duplicate its evaluations or notifications. Required log-backend compatibility and forecast behavior are approval gates; unsupported requirements require explicit redesign or a revised ADR, not an undocumented second evaluator.

**Availability consequence:** Grafana is paging-critical, not merely a dashboard. Its managed service must meet approved evaluation availability, recovery and notification requirements. A single self-hosted VM is contra-indicated for this design.

### Out-of-band failure detection

Propose an external watchdog outside the new Grafana and telemetry backend failure domains:

- An approved synthetic heartbeat traverses the required collection, storage, evaluation and delivery paths.
- The external watchdog detects missing or late heartbeats against approved deadlines.
- It reports through an independently configured notification route that does not depend on the monitored evaluator or pipeline.
- Tests must demonstrate detection of pipeline interruption, evaluator failure and delivery failure.

The watchdog provider, owner, deadlines and destination remain unselected. It monitors monitoring-system health; it is not a second evaluator for migrated service alerts.

## 5. Collection signal-path design

**All current paths below are unknown from the supplied evidence.** Proposed paths are conditional, not confirmed capabilities or deployment instructions.

Phase 0 must expand this table into workload/environment-specific records. Every required signal must have a verified current path, supported target path, owner, identity scheme and overlap control before collector approval.

| Workload class | Signal to resolve | Current Datadog path | Proposed target path | Proposed accountable role | Double-ingestion risk to resolve |
|---|---|---|---|---|---|
| EC2 | Host metrics; required application/system logs | Unknown; host and agent counts do not map placement | OTel Collector; approved exporter only for a verified required signal gap | Infrastructure/platform owner | Existing agents plus new collection; duplicate exporters or log readers |
| Fargate / containers | Required task/container metrics and logs | Unknown; catalog status does not establish routing | Supported OTel collection placement; managed integration only for a demonstrated required gap | AWS platform and workload owners | Task collection plus cloud integration or existing log forwarding |
| Lambda | Required function/error metrics and logs | Unknown; Lambda entry and No Data monitors do not establish path | Supported OTel path where feasible; narrowly scoped managed integration where required | AWS platform and function owners | Existing forwarding plus new subscription, extension or cloud integration |
| Twilio / dialer | Classify each tagged monitor’s actual signal | Unknown; tag is not a signal source | Selected separately for each required monitor in the Twilio design track | Dialer/application owner | Application events and provider-derived signals representing the same event |
| Redis / Nginx / TLS | Required metrics, logs or probes | Unknown; Missing Data requires investigation | Collector-supported path or narrowly scoped exporter/probe | Respective service/platform owner | Existing checks and replacement probes collecting equivalent signals |

Each completed record must also identify:

- Collection location, permissions and network boundaries.
- Any Datadog SDK, API, formatter, tag or application-code dependency.
- Freshness, delivery-delay and loss expectations.
- Stable workload identity and label policy.
- Which path is bounded by collector limits; any bypass requires equivalent enforceable source/backend controls.
- Approved rollback and removal boundaries.

No raw customer events or credentials belong in this table.

### Named design track: Twilio business-path monitoring

The dialer/application owner is accountable for this track; a named person must be assigned.

For **each of the 12 Twilio-tagged monitors**, Phase 0 must establish:

1. Monitor type, state, mute status, exact query and source signal.
2. Whether the source is an application event, metric, integration-derived signal or another verified path.
3. Business failure semantics, grouping, environment and identity.
4. Current ingestion path and any Datadog coupling.
5. Disposition, severity and target signal/query design.
6. Safe trigger, suppression, missing-data and recovery tests.

No Twilio provider integration is assumed. Python or Webhooks installation does not establish a Twilio path. The production voicemail monitor requires explicit owner review of both failure semantics and its indefinite mute.

Track exit requires a supported path and acceptance plan for every required Twilio alert, with no unresolved source-signal assumptions.

## 6. Testable Grafana isolation

The owner’s separate-instance decision is fixed. Existing Grafana must not be reused, inspected for this design, modified, reconfigured or migrated.

The new instance must have:

- No shared database, secrets or service accounts.
- No shared data sources, contact points or provisioning repository.
- No shared ingress and no changes to existing Grafana’s DNS.
- No shared Grafana org, stack or account.
- Separate administration, authentication configuration, alert configuration and deployment lifecycle.

An owner statement must identify existing Grafana’s location and relevant boundaries solely to avoid collisions. A separate provisioning repository is required; copying patterns must not create shared deployment authority.

### Topology disposition

| Topology | Disposition |
|---|---|
| New separate managed Grafana | Proposed trial choice, subject to isolation and availability approval |
| New service on shared compute | Not selected; **contra-indicated if that platform hosts existing Grafana** |
| Dedicated EC2 | Not selected; not required by instance isolation. A single VM is contra-indicated for the selected paging-critical evaluator |
| Self-hosted HA Grafana | Contingency requiring a revised operational, availability and cost decision |

### Phase 1 isolation acceptance

Before implementation authorization, review the owner statement against proposed account/org/stack, database, secret, service-account, data-source, contact-point, repository, ingress and DNS boundaries. Record evidence and an accountable sign-off for each non-sharing requirement.

Where runtime proof requires provisioning, Phase 1 must approve the verification procedure; Phase 2 must pass it before telemetry or test alerts are enabled. Any unresolved collision blocks progression.

## 7. Ownership and production controls

These are proposed roles, not assigned people.

| Scope | Accountable role |
|---|---|
| EC2 | Infrastructure/platform owner |
| Lambda and Fargate | AWS platform owner with workload owners |
| Twilio design track | Dialer/application owner |
| Redis, Nginx and TLS | Respective service/platform owners |
| Collectors, backends, Grafana and watchdog | Observability owner |
| IAM, SSO/RBAC, encryption, secrets, redaction, residency and auditability | Security/IAM owner |
| Backend-enforced tenancy | Security and observability owners |
| Cardinality and label budgets | Observability and service owners |
| Retention and deletion by signal/environment | Service/data owners and security |
| Cost envelope, overlap and stop rules | Engineering owner and finance |
| Severity, escalation, acknowledgement and recovery | Named service on-call owner |

Approval requires named owners, reviewed versioned configuration, operating runbooks and explicit availability, ingestion-lag and recovery objectives.

Monitor collection failures, dropped telemetry, queue pressure, backend ingestion, evaluation failures and notification failures. Dashboard folders alone are not tenancy enforcement.

## 8. Cost boundary

The following are mandatory **before Phase 2**:

1. Read-only Datadog usage and billing baseline, with observation periods and contractual constraints.
2. Measured log volume and verified retention; active-series and sample-rate measurements for metrics.
3. A numeric trial envelope approved by the budget owner, covering applicable backend, Grafana, collection, storage, egress and watchdog costs.
4. A costed overlap period with approved duration and attributable Datadog and replacement costs.
5. Enforceable collector ingestion limits: approved rate/volume controls, filtering and shedding behavior, plus bounded queues and resources. Queue limits alone are not a spend cap.
6. Equivalent enforceable limits for approved paths that bypass the collector; uncontrolled bypasses block the trial.
7. A numeric stop rule specifying thresholds, observation cadence, accountable operator and actions.

Limits must document the telemetry they can discard and how loss becomes visible. Budget notifications supplement, but do not replace, enforcement.

The stop rule must halt or restrict new trial ingestion and disable conflicting new routes while retaining Datadog authority. If safe enforcement cannot be demonstrated, the trial cannot start.

**No numeric envelope, prices or usage estimates are established by the supplied evidence. “Budget breach” is undefined until these approvals exist.**

## 9. Phased implementation gates

### Phase 0 — Read-only baseline and scope

**Entry:** Approved read-only access and named discovery participants; neither is asserted by this ADR.

**Work:**

- Reconcile independently verified infrastructure with Datadog; mark unevidenced workloads unknown.
- Build a 21-row monitor ledger and type × tag × state × mute cross-tabulation.
- Record exact query, signal path, grouping, threshold, evaluation window/delay, missing-data behavior, suppression, mute, repeat, escalation, trigger and recovery semantics.
- Record owner, destinations and delivery evidence or explicit evidence gaps.
- Assign **every monitor** a severity and one disposition: **migrate, redesign, retire or accept-as-changed**.
- Review disk, voicemail and the four No Data monitors explicitly.
- Complete the collection signal-path table and Twilio design track.
- Inventory dashboards, SLOs, synthetics, scheduled downtimes and notification endpoints, or obtain explicit owner-approved exclusions. Endpoint verification remains mandatory for every required alert.
- Capture usage, billing, log-volume and retention baselines.
- Obtain the existing Grafana owner’s collision-boundary statement.

**Exit:** Owner-approved scope and ledger covering all 21 monitors, complete cross-tabulation, severities and dispositions; infrastructure and signal paths reconciled or uncertainties explicitly accepted; non-monitor assets inventoried or explicitly excluded; cost baseline available.

**Required alert definition:** Every alert retained through migrate, redesign or accept-as-changed, evaluated against its approved target behavior. Retire requires explicit owner acceptance. Existing defects and indefinite mutes are not silently adopted as parity requirements.

The supplied aggregates cannot populate this ledger; individual definitions and approvals remain outstanding.

### Phase 1 — Design and approval

**Entry:** Phase 0 exit accepted.

**Work:**

- Select managed log backend through representative tests of actual required queries.
- Validate Grafana Alerting support for every required target behavior.
- Finalize the single collector distribution using the completed path table.
- Approve tenancy, security, retention, cardinality, availability and recovery design.
- Pass design-level isolation acceptance and approve runtime checks.
- Assign named owners and approve watchdog, parity, rollback and non-monitor acceptance plans.
- Approve all cost-boundary requirements.

**Exit:** Signed design, testable acceptance criteria and separate implementation authorization. Unsupported query semantics, unresolved isolation, missing limits or absent owners block approval.

### Phase 2 — Authorized limited shadow trial

**Entry:** Phase 1 approval, separate implementation authorization and all pre-trial cost requirements satisfied.

**Work:**

- Verify provisioned isolation before enabling telemetry or test alerts.
- Start with representative approved workloads and expand only within scope.
- Keep Datadog authoritative; use approved test notification destinations.
- Measure freshness, loss, resource overhead, query behavior, cardinality, overlap and actual costs.
- Test ingestion enforcement and the external watchdog.

**Exit:** Evidence demonstrates supported collection/query paths, accepted isolation, working limits and external failure detection, and operation within approved thresholds. Otherwise stop or redesign under the approved rule.

### Phase 3 — Behavioral and asset parity

**Entry:** Stable shadow trial meeting Phase 2 criteria.

For each required alert, verify:

1. Meaningful failure detection within the approved window.
2. Correct grouping and missing-data behavior.
3. Delivery to the intended test destination with actionable context.
4. Approved suppression, repeat and escalation behavior.
5. Recovery detection and delivery.
6. Detectability of pipeline, evaluator and notification failures.

Use approved synthetic signals, non-production faults or separately authorized controlled tests. Historical replay supplements—not replaces—live delivery and recovery checks.

Forecast behavior and budget-guidance semantics require explicit acceptance. In-scope dashboards, SLOs, synthetics and scheduled downtimes require their own agreed acceptance tests.

**Exit:** Recorded owner acceptance for every required alert and in-scope asset, with approved dispositions for intentional changes. No production impairment is authorized by this phase description.

### Phase 4 — Controlled cutover and rollback

**Entry:** Phase 3 acceptance, separate cutover authorization, approved rollback window and verified recoverable Datadog routing.

**Work:**

- Cut over by service or alert group.
- Establish exactly one authoritative production paging route per group.
- Retain Datadog collection and recoverable routing during the approved rollback window.
- Observe approved telemetry, detection, delivery, recovery, security, overhead and cost thresholds.

Rollback triggers must have approved thresholds; they include unacceptable loss or delay, failed delivery/recovery, isolation or security failures, excessive workload overhead, and the now-defined budget stop condition.

Rollback restores the previously approved Datadog notification authority, disables conflicting new routes and reverses only authorized collection changes.

**Exit:** Successful agreed observation period, or completed rollback with preserved diagnostic evidence.

### Phase 5 — Acceptance and decommission gate

**Entry:** Successful cutover and completion of agreed observation and rollback windows.

**Exit requires explicit owner approval of:**

- Reconciled workload coverage and formally accepted residual unknowns.
- All required alert and in-scope asset acceptance results.
- Fulfilment of the dispositions established at Phase 0.
- Retention, historical access, tenancy, recovery and operating ownership.
- Measured steady-state and overlap costs within approved limits.
- Contractual obligations and decommission plan.

Only separate decommission authorization may permit removal of Datadog agents, integrations, notification routes or credentials, or termination of service.

## 10. Decision outcome and outstanding work

This ADR proposes a managed-first trial with one OTel Collector distribution, managed metrics and logs, a new isolated managed Grafana instance, Grafana Alerting as the target evaluator, and independent heartbeat supervision. Traces remain excluded pending verified need.

Approval remains blocked on the monitor ledger, signal paths, independent infrastructure inventory, non-monitor scope, baseline measurements, isolation evidence, named owners and numeric cost controls.

**This revision uses supplied evidence only. No new measurements, access, owner notifications or tests are claimed. No external systems were activated and no production changes were made.**

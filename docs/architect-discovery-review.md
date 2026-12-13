# Monitoring System — Discovery Architecture

## 1. Observed facts

- Historic task **86e3jr87v** references an existing **Datadog US5 organization**.
- Its scope includes inventory, tag governance, log filtering, cost and retention review, monitor alerts and recovery, phased rollout, and rollback.
- It is a backlog reference with **no implementation subtasks**.
- Host onboarding and ingestion are **unverified**.
- The current office session exposes **no Datadog connector, CLI, or credential environment binding**.
- No production configuration changes or Datadog cutover are authorized.
- The existing organization must be preserved during investigation.
- The initial team comprises a **local coordinator, Astra architect, and Fable technical lead**. Scope must be agreed before assigning an implementation team.

## 2. Gaps and required evidence

| Area | Gap | Evidence required |
|---|---|---|
| Organization | Current organization identity, access, and configuration are not established by the supplied evidence | Authorized organization identification, access roles, and dated configuration inventory |
| Hosts and ingestion | Actual onboarding, coverage, and data flow are unknown | Expected host/source inventory compared with observed reporting sources, timestamps, and ingestion health |
| Tags | Existing conventions and compliance are unknown | Tag inventory, representative coverage samples, ownership mapping, and any existing standards |
| Logs | Collection, filtering, and exclusion behavior are unknown | Collection and pipeline configurations, filtering rules, representative sanitized samples, and volume breakdowns |
| Cost and retention | Spend, usage drivers, and retention settings are unknown | Dated billing/usage reports and configured retention by relevant data category |
| Alerts and recovery | Monitor coverage, routing, and recovery behavior are unknown | Monitor definitions, destinations, ownership, historical alert/recovery events, and relevant runbooks |
| Rollout and rollback | No executable implementation plan is evidenced | Current-state baseline, dependencies, proposed phases, acceptance criteria, and a reviewed rollback design |

**Evidence rule:** Treat unavailable evidence as unknown—not proof that a capability is absent or working. Record source, collection date, scope, and limitations for each artifact.

## 3. Proposed discovery architecture

This is an **investigation structure**, not an approved production design.

```text
Historic task + agreed discovery scope
                  ↓
Authorized read-only evidence collection
                  ↓
Isolated evidence register
                  ↓
Current-state model and coverage assessment
                  ↓
Gap/risk register and design options
                  ↓
Scope and authorization gate
                  ↓
Potential implementation planning—not execution
```

### Boundaries

- Keep the existing Datadog organization unchanged.
- Begin with supplied evidence and requests for authorized exports or read-only inspection; do not assume access is available.
- Keep evidence artifacts sanitized and access-controlled; do not request credentials in documents.
- Model expected versus observed sources, telemetry paths, tags, retention, costs, monitors, notification routing, and recovery behavior.
- Separate verified configuration, historical behavior, assumptions, and proposed future controls.
- Do not onboard hosts, alter ingestion, filters, retention, monitors, or routing, or perform cutover or production tests.

### Proposed initial responsibilities

- **Local coordinator:** obtain scope agreement, coordinate evidence requests, and record decisions and authorizations.
- **Astra architect:** define discovery boundaries, current-state architecture, risks, and design options.
- **Fable technical lead:** specify technical evidence needs and assess artifact completeness and feasibility.

These are proposed discovery responsibilities, not implementation-team assignments.

## 4. Risks and discovery controls

| Risk | Potential consequence | Proposed control |
|---|---|---|
| Mistaking the backlog task for implementation evidence | False confidence in monitoring coverage | Require direct evidence for every operational claim |
| Unverified onboarding or ingestion | Undetected coverage gaps | Reconcile expected sources against observed reporting |
| No exposed access mechanism | Blocked or incomplete assessment | Establish an authorized evidence-delivery route; mark unresolved items explicitly |
| Unknown tags, filtering, cost, and retention | Poor attribution, lost diagnostic data, or uncontrolled spend | Review configurations and usage evidence before recommending changes |
| Unverified alert and recovery behavior | Missed incidents, noise, or incorrect resolution signals | Inspect definitions and historical events; defer active testing pending authorization |
| Scope drift into production work | Unauthorized changes or organization disruption | Explicit discovery-only boundary and separate implementation approval |
| Incomplete rollout/rollback baseline | Unsafe future deployment planning | Require a documented baseline and reviewed phase/rollback criteria before implementation |

## 5. Decision gates and deliverables

1. **Scope gate:** agree systems, environments, evidence period, exclusions, owners, and discovery acceptance criteria before assigning an implementation team.
2. **Evidence gate:** confirm an authorized collection route and document unavailable evidence.
3. **Discovery review:** deliver the evidence register, current-state architecture, coverage matrix, risks, and prioritized options.
4. **Implementation gate:** require separate authorization, an agreed team, implementation subtasks, validation criteria, and rollout/rollback plans.

Discovery can finish with explicitly documented unknowns; it must not declare operational readiness without supporting evidence. **No production changes or cutover are included.**

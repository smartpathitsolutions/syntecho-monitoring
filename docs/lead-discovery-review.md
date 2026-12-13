# Monitoring System: technical feasibility review

**Verdict:** The work is feasible to plan and to prototype locally, but not to implement yet. Nothing about the existing Datadog US5 organization has been verified from this session, and no access path to it exists here.

## Observed facts

- Planning task 86e3jr87v references an existing Datadog US5 organization.
- The task calls for inventory, tag governance, log filtering, cost and retention review, monitor alerts and recovery, phased rollout and rollback.
- The task is a backlog reference with no implementation subtasks.
- Host onboarding and ingestion are unverified.
- The office session exposes no Datadog connector, CLI or credential environment binding.
- No production configuration change or Datadog cutover is authorized.
- The existing organization must be preserved during investigation.
- The initial team is a local coordinator, the Astra architect and the Fable technical lead.
- Scope must be agreed before an implementation team is assigned.

## Gaps

| # | Gap | Why it matters |
|---|-----|----------------|
| G1 | The current state of the US5 organization is unknown: hosts, agents, integrations, monitors, pipelines, indexes. | Inventory is the base for every other workstream. |
| G2 | It is unknown whether any hosts are onboarded or any data is being ingested. | This decides whether the project is greenfield onboarding or governance of a live estate. |
| G3 | There is no access path to the organization and no named owner or admin. | Discovery cannot start without a read-only route. |
| G4 | There is no tag standard and the tags currently in use are unknown. | Governance rules cannot be written or checked. |
| G5 | Log volumes, existing filters, retention settings and the billing or contract position are unknown. | The cost and retention review has no baseline. |
| G6 | Existing monitors, notification routing and recovery expectations are unknown. | Alert design has no reference point. |
| G7 | The target host and service population and environments are undefined. | Rollout phases cannot be sized. |
| G8 | There are no success criteria, budget or timeline in the task. | Scope cannot be signed off. |
| G9 | What "cutover" would mean is undefined: from what, to what. | Rollback cannot be designed. |

## Proposals

### 1. Scope to agree first
- **Phase 0, discovery (proposed for approval now):** a read-only inventory of the existing organization, closing G1 to G7. It writes nothing to Datadog.
- **Phase 1, local design and validation:** produce the artifacts below and test them offline.
- **Phase 2 onward, rollout:** out of scope until Phase 0 results are in and separate authorization is given.

### 2. Access for discovery
Request a read-only credential scoped to the US5 organization, issued by its owner. If the owner prefers not to grant access, a set of exports they produce themselves serves the same purpose. No write-capable key is needed in Phase 0.

### 3. Verifiable design
Each workstream produces a version-controlled artifact with a pass or fail check.

| Workstream | Artifact | Verification |
|---|---|---|
| Inventory | Snapshot of hosts, agents, integrations, monitors, pipelines, indexes | A second run shows no unexplained differences; the organization owner reviews it. |
| Tag governance | Tag schema with required keys and allowed values | A linter run against the snapshot yields a compliance report. |
| Log filtering | Exclusion and sampling rules as config files | Rules run against sample log fixtures match expected keep and drop counts. |
| Cost and retention | Volume model for each index and retention tier | The model is reconciled against observed usage from discovery. |
| Monitors and recovery | Monitor definitions as code, with alert and recovery thresholds and routing | Schema validation plus simulated series for trigger and recovery. |
| Rollout and rollback | Phased plan with entry and exit criteria and a rollback step for each phase | Table-top walkthrough; each rollback restores from the Phase 0 snapshot. |

### 4. Local tests
None of these need Datadog access or touch production.

- Tag linter unit tests using compliant and non-compliant fixtures.
- Log filter tests that replay synthetic or sanitized log samples through the rules and assert the outcome.
- Static validation of monitor definitions: required fields, thresholds, recovery lower than alert, a notification target present.
- Threshold simulation that feeds synthetic metric series and asserts alert and recovery transitions.
- Cost model tests with known inputs and expected outputs.
- A snapshot diff tool test confirming that drift between two inventory files is detected.

### 5. Staffing, contingent on discovery
- **Now:** the existing three roles are enough for Phase 0 and for scoping Phase 1. No implementation team is assigned.
- **If the estate is live with significant ingestion:** add one observability engineer for monitors and pipelines, and a part-time cost analyst.
- **If it is mostly greenfield:** add one platform engineer for agent onboarding automation; the cost work stays with the architect.
- **In either case, before rollout:** name an owner on the organization side as approver and an on-call representative to review alert routing.

### 6. Guardrails
- Phase 0 uses read-only access; keys are never stored in the repository.
- All proposed configuration stays in local files until a separately authorized rollout.
- The Phase 0 snapshot is the preservation baseline for the existing organization.

## Decisions needed from you
1. Do you approve Phase 0 as read-only discovery, with Phase 1 limited to local work?
2. Who owns the US5 organization and can issue read-only access or exports?
3. What are the target host population, budget and timeline (G7, G8)?

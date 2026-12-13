# Coordinator gap register

Reviewed November 11, 2026. The project coordinator accepts the following unknowns for the local evidence snapshot. Acceptance of these recorded limits does not establish production readiness.

| Gap | Evidence limit | Required next evidence |
| --- | --- | --- |
| Fleet coverage | 11 visible hosts in a 15-minute window and 14 active agents count different things | Independently scoped expected asset inventory |
| Faults and monitor delivery | Current UI statuses only; four No Data and twelve muted | Owner-approved signal parity and tested notification and recovery route |
| Cost and retention | No actual bill, traffic volume or retention schedule | Owner-approved aggregate usage, contract rates and retention settings |
| Application traces | APM onboarding state only | Verified use case and sampled traces |
| Migration and rollback | Local tabletop only; existing Datadog is authoritative | Named production owners, trial approval, parallel parity and rollback exercise |

Local coordinator decision: preserve these as unknown. Final local product acceptance requires the independent architect verdict. No production change is authorized.

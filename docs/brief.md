# Project brief

Discover the existing observability estate and Datadog usage, agree a monitoring system specification and deliver a local implementation. Production changes and Datadog cutover are outside scope.


# Owner decision: a dedicated, separate Grafana instance

Monitoring System must use a new, separate Grafana instance. Existing Grafana must not be reused, modified, reconfigured or migrated as part of this project. This decision supersedes the earlier request to evaluate reuse. Isolation is required at the Grafana instance level. The deployment topology, host and managed versus self-hosted choice remain open. A dedicated EC2 instance is not required by this decision.

This is a design requirement. Provisioning, production changes and Datadog cutover have no authorization.

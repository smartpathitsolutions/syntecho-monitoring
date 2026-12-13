# Monitoring System discovery inputs

The earlier [Datadog inventory request](https://app.clickup.com/t/86e3jr87v) identifies the [Datadog US5 monitor console](https://us5.datadoghq.com/monitors/manage?p=1). The historical task is in backlog with no subtasks. It records requested coverage and acceptance criteria. It supplies no verified host inventory, installed-agent list, retention settings, cost observations, alert results or ingestion timestamps.

The discovery session found no connected Datadog tool, Datadog CLI on PATH or Datadog-specific environment variable names. Browser authorization, account visibility and permission to list resources require separate read-only verification. Do not infer missing instrumentation from missing credentials in this process.

Collect an aggregate inventory of monitored infrastructure, environments, service owners, integrations, metrics, logs, monitors, coverage gaps, retention and current costs. Record source and observation time for each finding. Use counts, tags, timestamps and metadata; keep raw customer events and credentials out of discovery records. Check ingestion overlap and existing alert routes before proposing changes.

Compare Datadog coverage with the independently verified infrastructure inventory. Track workloads with no evidence as unknown until verified. Confirm host, container, managed workload and serverless boundaries. Identify safe ways to validate alert and recovery behavior in a subsequent approved rollout.

Chrome verification on November 11, 2026: opening the supplied US5 monitors URL in the work profile redirected to the Datadog login screen. The browser did not expose an authenticated monitor inventory. The login tab is available for the owner.
Authenticated Datadog US5 UI observations at 2026-11-11 16:56 UTC

The unfiltered monitor list showed 21 published monitors: 15 OK, 2 Alert, 4 No Data, 0 Warn. Twelve were muted and nine unmuted. All 21 had no defined priority. Types: ten log, six metric, four integration, one forecast. Seven have the host monitor-pack tag, twelve the Twilio dialer service tag. The two in Alert were host disk usage (unmuted) and production voicemail path (indefinitely muted). The four No Data monitors were fleet log budget guidance ($50 in the name), Redis high memory and production/staging Lambda errors. The budget name does not establish spend or enforce a limit. The infrastructure Hosts list showed 11 hosts in the 15-minute window. Full fleet coverage requires an independent denominator.
Aggregate inspection completed 2026-11-11 17:00 UTC.

Observer: delegated Monitoring System discovery analyst. Method: read-only inspection of the signed-in owner's Datadog US5 work Chrome profile, after the earlier login redirect and the owner's completed sign-in. Snapshot timestamp above applies to monitors/hosts; additional pages were inspected in the same session. All evidence is rendered UI metadata and counts. Raw event bodies, credentials, customer identifiers and exports are outside this artifact.

On [Integrations](https://us5.datadoghq.com/integrations), the Installed section showed eight catalog entries. Amazon ECS on AWS Fargate, AWS Lambda, Container, Python and Webhooks displayed Installed. Nginx, Redis and TLS displayed Missing Data. Monitor definitions prove configurations, not delivery to a recipient.

[Metrics Overview](https://us5.datadoghq.com/metric/overview) displayed 12.5k total/standard and zero custom available metrics for one month. The source card reported 14 active agents and two cloud integrations. These counts use different entities/windows from the 11 Hosts reported in 15 minutes and should not be used to infer missing hosts. [APM home](https://us5.datadoghq.com/apm/home) showed service instrumentation onboarding. A production trace count and instrumented-service coverage remain unverified.

[Logs](https://us5.datadoghq.com/logs) exposed the configuration navigation but a reliable stream volume or retention summary could not be read before repeated browser navigation deadlines. Current log volume, per-index retention, actual or projected charges, and end-to-end alert delivery remain unverified.

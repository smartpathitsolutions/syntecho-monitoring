**APPROVED** — for local implementation (M0–M1) only. AWS deployment (M2 onward) is not approved until the template changes below are made and the release gate is evidenced. I ran nothing and accessed nothing; this is a review of the supplied text only.

## Observed facts

- **Boundaries are clear:** the scope is a new named stack, with no existing hosts, Grafana, Datadog, alert routes or instrumentation touched, and no AWS access or credentials.
- **The template matches the owner's constraints on paper:**
  - Compute: t3.small, the AL2023 x86_64 SSM AMI parameter, an encrypted gp3 volume, and IMDSv2 required with hop limit 1.
  - Access: an explicitly empty ingress list, no keypair, no public IPv4, and a role with the SSM core policy only.
  - Grafana: a digest-pinned image run by systemd on `127.0.0.1:3000`, with no credential in parameters, outputs or user data.
- **Nothing is tested:** the document says all M1 tests are proposed and none has been run.
- **Roster is roles only:** no individuals are named, and there is no DevOps role.
- **Unverifiable references:** the ADR, the discovery snapshot (21 monitors, 11 hosts) and the "disk and voicemail findings" are cited but not supplied, so I cannot check them. None affects the pilot boundary.

## Gaps

The document's own deployment blockers stand: account, region, VPC and subnet, egress, named owners, digest, budget and data lifecycle. I add these:

1. **Digest updates silently do nothing.** User data runs only at first boot, so changing `GrafanaDigest` on a stack update restarts the instance but leaves the old image running.
2. **AMI drift can replace the instance.** The `latest` AMI parameter is re-resolved on stack updates, and a new AMI replaces the instance. The replacement gets an empty Grafana and a new password, and the old volume is orphaned.
3. **The retained volume is untagged.** After stack deletion it is chargeable, holds the secret, and cannot be traced to the pilot.
4. **`ApprovedEgressCidr` implies a restriction it cannot deliver.** Registry and CDN addresses are not stable, so the value will in practice be `0.0.0.0/0`. The real control is the subnet route and NAT.
5. **All Grafana logs are discarded.** The owner asked for no credential in logs, not for no logs; as written, a startup failure cannot be diagnosed.
6. **CPU credit mode is unset.** T3 defaults to unlimited, which is an unbounded cost line.
7. **"Separate persistent data" is read as separate from the container, not a separate volume.** The owner needs to accept that reading explicitly.

## Proposals

**Required template changes, all done locally in M1:**

| # | Change |
|---|---|
| 1 | Declare the stack rebuild-only: no in-place updates, and a digest or AMI change means an approved teardown and rebuild. Ship a stack policy file denying replace and delete on `PilotInstance`. |
| 2 | Add `PropagateTagsToVolumeOnCreation: true` and define stack-level tags for cost attribution. |
| 3 | Add `CreditSpecification: {"CPUCredits": "standard"}`. |
| 4 | Rename and describe the egress parameter honestly, and state that `0.0.0.0/0` on port 443 is the expected value. |
| 5 | Send container logs to journald with a size cap, and keep the M1 test that the secret never appears in them. |
| 6 | Record the owner's acceptance of root-volume persistence, or of a separate data volume if they reject it. |

**Role assignment.** I can assign functions only; the sponsor must supply names in M0.

| Role | Owns |
|---|---|
| Platform engineer, plus named backup | CloudFormation template, parameters, security group, IAM, stack policy, tags, deletion and cost documentation, M2 network verification record, teardown |
| DevOps engineer | User data, systemd unit, Docker and digest handling, secret bootstrap, local test harness, SSM health and port-forwarding runbook, M3 evidence |
| Security/IAM reviewer | Independent sign-off on IAM, egress, secret handling and operator access; must not be either implementer |
| Lead | Architecture exception, gate decisions, acceptance evidence |
| Sponsor | Budget figure, expiry, stop rule, deployment release |

The Observability engineer role folds into DevOps for this pilot, because there are no data sources or alerting to configure. Whoever wrote this candidate template cannot be its only reviewer.

**Local verification (M1, no AWS calls).** The document's M1 list is accepted, with these additions:

- Lint with offline tools only; `aws cloudformation validate-template` is an AWS call and is excluded.
- Run the systemd unit check and the bootstrap test in a disposable Linux container or VM, since the workstation is macOS.
- Assert the new properties from changes 1–5.
- Confirm against the pinned image that the admin login works with the file-based password, including its trailing newline.
- Confirm against the pinned image that the two alerting-disable settings do not stop startup.
- Record results as command, output and pass or fail per check.

**AWS verification (M2 and M3, only after written release).** The document's lists are accepted, with these additions:

- **M2, read-only:**
  - Confirm the resolved AMI's architecture and that its root device is `/dev/xvda`.
  - Confirm the subnet's default route goes to a NAT and that VPC DNS is enabled.
  - Check for any required permissions boundary or organisation policy on role creation.
  - Check whether account SSM session logging settings need permissions the role lacks.
  - Review the change set and confirm it contains only the new stack's resources.
- **M3, over SSM:**
  - Confirm the instance metadata service is unreachable from inside the container.
  - Confirm the volume carries the pilot tags and the credit mode is standard.
  - Confirm the image pull succeeded without hitting registry rate limits.
- **Teardown:** find the retained volume by tag and dispose of it only on explicit approval.

Next gate: M1 evidence and the six changes come back to me for review before anyone requests the M2 release.

# Standalone Monitoring System pilot

## 1. Observed facts and authority

- The owner authorizes a **new dedicated EC2 pilot and new separate Grafana instance**, but preparation remains **local IaC only until account, region and network are verified**.
- This is a **single-host, non-HA evaluation environment**, not a production paging replacement.
- Existing hosts, Grafana, Datadog, instrumentation and alert routes are outside the change boundary.
- The supplied ADR remains the production-target baseline: managed-first, with availability and parity gates. This EC2 pilot is a **bounded exception for evaluation**, not evidence that a single VM satisfies that architecture.
- Discovery established 21 monitors and 11 hosts in a limited snapshot. It did **not** establish fleet size, telemetry volume, costs, end-to-end delivery or pilot sizing requirements.

**No AWS access, credential requests, provisioning or tests are performed or claimed here.**

## 2. Gaps that block deployment

| Gap | Required resolution |
|---|---|
| Account, region, VPC and subnet | Owner-approved identifiers and verification record |
| Network access | Private subnet with functioning NAT and DNS, or documented approved egress covering every dependency |
| Existing Grafana boundaries | Owner statement only; do not inspect the existing instance |
| Operator and operating ownership | Named primary and backup |
| Grafana artifact | Operator-selected official upstream image and verified `sha256` digest |
| Cost authorization | Numeric envelope, pilot expiration, review cadence and stop rule |
| Data lifecycle | Approved retention and deletion treatment for pilot data and bootstrap secret |
| Local validation | Recorded template, policy and bootstrap test results |

SSM endpoints alone are insufficient: package installation and pulling the external OCI image require actual egress.

## 3. Proposed architecture

```text
Authorized operator
   │ AWS-authorized SSM session
   │ local port forwarding only
   ▼
New dedicated EC2 instance
   ├─ AL2023 x86_64; t3.small default
   ├─ SSM Agent; new role with SSM core policy only
   ├─ encrypted gp3 root volume
   ├─ Docker managed by systemd
   └─ Grafana container managed by a separate systemd unit
         ├─ official image pinned by sha256 digest
         ├─ 127.0.0.1:3000 → container 3000
         ├─ persistent data: /srv/monitoring-pilot/grafana
         └─ bootstrap secret: restricted local file
```

**Isolation and scope**

- New named stack, role, security group, EC2 instance and Grafana administration.
- No ingress rules, public IPv4, SSH keypair, load balancer, DNS change or shared provisioning repository.
- No data sources, integration credentials, collectors, notification destinations or telemetry ingestion.
- No production alert rules, paging route, watchdog integration or implicit continuation into the ADR’s shadow trial.
- Grafana data is separate from the container filesystem. In the minimal template below it resides on the root EBS volume, **not an independently recoverable data disk**.
- Host or volume loss can lose the pilot. This is explicitly not HA or a production recovery design.

### Proposed staffing

Roles may be combined, but security review should be independent of the implementer.

| Role | Ownership |
|---|---|
| Pilot sponsor / budget owner | Scope, expiration, numeric budget and deployment release |
| Platform engineer, plus named backup | IaC, network verification, SSM, patching, teardown |
| Observability engineer | Grafana configuration, image selection, health and persistence tests |
| Security/IAM reviewer | Isolation, IAM, egress, bootstrap secret and operator access |
| Technical lead | Architecture exception and acceptance evidence |

Application owners and production on-call teams need not participate in implementation because this pilot has no workload integration. The existing disk and voicemail findings remain referrals outside this project; no referral or acknowledgement is claimed.

## 4. Proposed CloudFormation JSON

This is a **reviewable local candidate**, not a validated deployment artifact. It deliberately requires an egress-review acknowledgement and operator-supplied digest. Those parameters record decisions; they do not verify network conditions.

The minimal design retains the root volume on termination to avoid implicit data destruction. Consequently, stack deletion leaves a chargeable volume containing pilot data and the bootstrap secret. Its subsequent disposal requires explicit approval.

```json
{
  "AWSTemplateFormatVersion": "2010-09-09",
  "Description": "Isolated Monitoring System pilot. No production integration.",
  "Parameters": {
    "VpcId": {
      "Type": "AWS::EC2::VPC::Id"
    },
    "SubnetId": {
      "Type": "AWS::EC2::Subnet::Id"
    },
    "InstanceType": {
      "Type": "String",
      "Default": "t3.small",
      "AllowedValues": ["t3.small"]
    },
    "AmiId": {
      "Type": "AWS::SSM::Parameter::Value<AWS::EC2::Image::Id>",
      "Default": "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
    },
    "GrafanaDigest": {
      "Type": "String",
      "AllowedPattern": "^sha256:[a-f0-9]{64}$",
      "Description": "Reviewed linux/amd64-compatible digest for docker.io/grafana/grafana"
    },
    "ApprovedEgressCidr": {
      "Type": "String",
      "Description": "Explicitly approved IPv4 egress range; no default",
      "AllowedPattern": "^([0-9]{1,3}\\.){3}[0-9]{1,3}/[0-9]{1,2}$"
    },
    "EgressReview": {
      "Type": "String",
      "AllowedValues": ["verified-private-subnet-dns-and-required-egress"],
      "Description": "Set only after documented network verification"
    }
  },
  "Resources": {
    "PilotSecurityGroup": {
      "Type": "AWS::EC2::SecurityGroup",
      "Properties": {
        "GroupDescription": "Monitoring pilot: zero inbound; approved HTTPS egress",
        "VpcId": { "Ref": "VpcId" },
        "SecurityGroupIngress": [],
        "SecurityGroupEgress": [
          {
            "IpProtocol": "tcp",
            "FromPort": 443,
            "ToPort": 443,
            "CidrIp": { "Ref": "ApprovedEgressCidr" },
            "Description": "Approved package, registry and SSM HTTPS egress"
          }
        ]
      }
    },
    "PilotRole": {
      "Type": "AWS::IAM::Role",
      "Properties": {
        "AssumeRolePolicyDocument": {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Effect": "Allow",
              "Principal": { "Service": ["ec2.amazonaws.com"] },
              "Action": ["sts:AssumeRole"]
            }
          ]
        },
        "ManagedPolicyArns": [
          {
            "Fn::Sub": "arn:${AWS::Partition}:iam::aws:policy/AmazonSSMManagedInstanceCore"
          }
        ]
      }
    },
    "PilotInstanceProfile": {
      "Type": "AWS::IAM::InstanceProfile",
      "Properties": {
        "Roles": [{ "Ref": "PilotRole" }]
      }
    },
    "PilotInstance": {
      "Type": "AWS::EC2::Instance",
      "Properties": {
        "ImageId": { "Ref": "AmiId" },
        "InstanceType": { "Ref": "InstanceType" },
        "IamInstanceProfile": { "Ref": "PilotInstanceProfile" },
        "MetadataOptions": {
          "HttpEndpoint": "enabled",
          "HttpTokens": "required",
          "HttpPutResponseHopLimit": 1
        },
        "NetworkInterfaces": [
          {
            "DeviceIndex": "0",
            "AssociatePublicIpAddress": false,
            "DeleteOnTermination": true,
            "SubnetId": { "Ref": "SubnetId" },
            "GroupSet": [{ "Ref": "PilotSecurityGroup" }]
          }
        ],
        "BlockDeviceMappings": [
          {
            "DeviceName": "/dev/xvda",
            "Ebs": {
              "VolumeType": "gp3",
              "VolumeSize": 20,
              "Encrypted": true,
              "DeleteOnTermination": false
            }
          }
        ],
        "Tags": [
          {
            "Key": "Name",
            "Value": { "Fn::Sub": "${AWS::StackName}-grafana" }
          },
          {
            "Key": "Purpose",
            "Value": "isolated-monitoring-pilot"
          }
        ],
        "UserData": {
          "Fn::Base64": {
            "Fn::Join": [
              "\n",
              [
                "#!/bin/bash",
                "set -euo pipefail",
                "umask 077",
                "dnf install -y docker openssl",
                "systemctl enable --now amazon-ssm-agent",
                "systemctl enable --now docker",
                "install -d -m 0750 -o 472 -g 472 /srv/monitoring-pilot/grafana",
                "install -d -m 0700 /etc/monitoring-pilot",
                "if [ ! -s /etc/monitoring-pilot/admin-password ]; then",
                "  openssl rand -hex 32 > /etc/monitoring-pilot/admin-password",
                "fi",
                "chown 472:472 /etc/monitoring-pilot/admin-password",
                "chmod 0400 /etc/monitoring-pilot/admin-password",
                {
                  "Fn::Sub": "IMAGE='docker.io/grafana/grafana@${GrafanaDigest}'"
                },
                "docker pull \"$IMAGE\"",
                "cat > /etc/systemd/system/monitoring-grafana.service <<EOF",
                "[Unit]",
                "Description=Isolated Monitoring System Grafana",
                "Requires=docker.service",
                "After=docker.service network-online.target",
                "Wants=network-online.target",
                "",
                "[Service]",
                "Restart=on-failure",
                "RestartSec=10",
                "TimeoutStopSec=45",
                "ExecStartPre=-/usr/bin/docker rm -f monitoring-grafana",
                "ExecStart=/usr/bin/docker run --name monitoring-grafana --pull=never --user 472:472 --cap-drop=ALL --security-opt=no-new-privileges --memory=1g --cpus=1.5 --pids-limit=256 --log-driver=none -p 127.0.0.1:3000:3000 -v /srv/monitoring-pilot/grafana:/var/lib/grafana -v /etc/monitoring-pilot/admin-password:/run/secrets/admin-password:ro -e GF_SECURITY_ADMIN_USER=pilot-admin -e GF_SECURITY_ADMIN_PASSWORD__FILE=/run/secrets/admin-password -e GF_USERS_ALLOW_SIGN_UP=false -e GF_AUTH_ANONYMOUS_ENABLED=false -e GF_ANALYTICS_REPORTING_ENABLED=false -e GF_ANALYTICS_CHECK_FOR_UPDATES=false -e GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES=false -e GF_ALERTING_ENABLED=false -e GF_UNIFIED_ALERTING_ENABLED=false $IMAGE",
                "ExecStop=/usr/bin/docker stop -t 30 monitoring-grafana",
                "StandardOutput=null",
                "StandardError=null",
                "",
                "[Install]",
                "WantedBy=multi-user.target",
                "EOF",
                "chmod 0644 /etc/systemd/system/monitoring-grafana.service",
                "systemctl daemon-reload",
                "systemctl enable --now monitoring-grafana.service"
              ]
            ]
          }
        }
      }
    }
  },
  "Outputs": {
    "InstanceId": {
      "Value": { "Ref": "PilotInstance" }
    }
  }
}
```

### Template review notes

- Requires **`CAPABILITY_IAM`** because it creates an IAM role and instance profile; no explicitly named IAM resources require `CAPABILITY_NAMED_IAM`.
- The deployment principal and human SSM operator permissions are separate prerequisites. The template does not grant or modify them.
- Explicit HTTPS egress prevents reliance on the security group’s default allow-all egress. It does not enforce domain allowlisting. Registry authentication, manifest and blob destinations must all be covered.
- This candidate assumes the approved VPC resolver. Custom DNS requiring additional rules needs a reviewed template revision.
- The AMI public parameter tracks newer releases. Record the resolved AMI at release; review AMI changes before later stack updates.
- Digest pinning ensures artifact identity, not safety. Verify provenance, architecture, compatibility and security acceptance separately.
- No credential appears in parameters, outputs, Docker arguments or environment values. Only the secret’s file path appears.
- Grafana output is suppressed deliberately. Health failures must be diagnosed without dumping secrets or enabling unrestricted debug logs.
- Bootstrap failure can still leave CloudFormation reporting resource creation success. **Stack completion is not pilot readiness.**
- Retaining the root volume prevents automatic destruction, but is not a backup or automated restore mechanism.

The initial password remains a restricted local file. Do not `cat` it through SSM or copy it into reports. Before interactive login is accepted, approve a non-logging operator bootstrap/rotation procedure; health verification does not require exposing it.

## 5. Milestones and concrete readiness checks

### M0 — Scope and ownership locked

**Deliverables:** pilot exception record, named owners, separate repository, collision-boundary statement, expiration and budget.

**Pass conditions**
- Written acknowledgement: no production paging, ingestion or existing-system changes.
- Every resource and operation maps to the new named stack.
- Numeric cost ceiling and a named stop operator exist.
- Retained-volume handling and credential handling are approved.

### M1 — Local IaC and bootstrap verification

No AWS calls are required or authorized for this milestone.

**Required local evidence**
1. Parse JSON successfully and run an available offline CloudFormation linter.
2. Automated assertions confirm:
   - No ingress rules, `KeyName`, public IPv4 or public endpoint.
   - Only the SSM core managed policy; no inline policies.
   - IMDSv2 required; encrypted gp3 storage.
   - AMI parameter is AL2023 x86_64.
   - Image reference ends in the required digest, not a floating tag.
   - Grafana binds only `127.0.0.1:3000`.
   - No secrets in outputs, template parameters or bootstrap text.
   - No data source, contact point, collector or production resource.
3. Extract rendered user data with a dummy digest; pass shell syntax and static analysis.
4. Validate the systemd unit locally.
5. Exercise bootstrap logic in a disposable local test environment:
   - First run creates a nonempty secret with required ownership/mode.
   - Repeated run does not regenerate it.
   - Failure to install packages or pull the image fails closed.
   - Secret values never reach captured stdout, stderr or logs.
6. If the approved image is locally available, test Grafana startup, health, restart persistence and the pinned version’s configuration compatibility.

**Current status:** all tests proposed; none evidenced as run.

### M2 — Deployment release gate

Performed only through a separately approved verification process.

**Pass conditions**
- Account and region match the sponsor’s written approval.
- Subnet belongs to the selected VPC and is private.
- DNS, routes, NAT or equivalent approved egress are documented.
- Actual reachability covers AL2023 repositories, registry dependencies and SSM.
- No public IPv4 assignment occurs.
- Reviewed change plan contains only new stack resources.
- Cost and deletion consequences are accepted.

**Stop here until the verification record and explicit execution release exist.**

### M3 — Post-deployment SSM acceptance

Minimum evidence, using SSM without reading the credential:

| Check | Pass condition |
|---|---|
| SSM | Instance is online; authorized operator can establish a session |
| Bootstrap | Cloud-init completes successfully |
| Services | Docker and `monitoring-grafana` are active |
| Image | Running container matches the approved digest |
| Listener | Host port 3000 binds only to `127.0.0.1`; no SSH listener |
| Health | Loopback `/api/health` returns HTTP 200 and database status `ok` |
| Port forwarding | Grafana health is reachable through `AWS-StartPortForwardingSession`, not through a public endpoint |
| Secret | Correct owner/mode; absent from outputs and captured logs |
| Persistence | A benign pilot-only artifact survives container recreation and host reboot |
| Isolation | No data sources, integration credentials, alert rules or contact points |
| Network and IAM | Zero SG ingress, no public IPv4, approved egress, SSM-core-only role |

A later authorized health command can use:

```sh
systemctl is-active docker monitoring-grafana
curl --fail --silent --show-error http://127.0.0.1:3000/api/health
```

These checks prove basic pilot operation—not telemetry completeness, alert parity, production availability or recovery capability.

### M4 — Close or request a new scope

- Record measured pilot resource use, costs, limitations and operational burden.
- At expiration, stop or delete only authorized pilot resources.
- Stack deletion removes the instance, SG and IAM resources; the retained root volume remains chargeable and contains sensitive bootstrap material.
- Explicitly approve subsequent volume deletion or controlled retention. Inventory any separately created snapshots as well.
- Any ingestion, test notification, backend integration or production migration requires a separate design and authorization gate.

## 6. Cost and acceptance boundary

No prices or usage estimates are established by the supplied evidence. Budget review must include EC2, EBS—including retained volumes—CPU credit charges where applicable, NAT/data processing, egress, endpoints if applicable, and any separately approved backups.

**Pilot acceptance means:** an isolated, digest-pinned Grafana instance is accessible only through authorized SSM forwarding, passes health and persistence checks, has named ownership, and stays within an approved numeric budget.

It does **not** mean the Monitoring System is production-ready or that Datadog can be replaced.

## Observed facts

- Template defines exactly four resources: `PilotSecurityGroup`, `PilotRole`, `PilotInstanceProfile`, `PilotInstance`. Existing VPC/subnet are inputs, not managed resources.
- Instance: `t3.small`, no public IPv4, IMDSv2 required, zero security-group ingress, HTTPS-only IPv4 egress.
- Grafana binds to instance loopback only. Its randomly generated password is stored in a restricted file, not template parameters or outputs.
- Root EBS: encrypted, 20 GiB gp3, `DeleteOnTermination=false`; it survives instance termination.
- Supplied image capture identifies Linux/amd64 manifest:
  ```
  sha256:1c88285f1dd391a62232c010e6c224846e6a73bdc583b3365be2eba614b7919e
  ```
  Version is unknown. Capture alone is not security approval.
- Supplied stack policy denies all updates to `PilotInstance`; it does **not** prevent stack deletion.

## Gaps / mandatory stop gates

Account, VPC, subnet, effective routes, NAT, DNS, NACLs, permissions, image approval and actual bootstrap success are unverified. The AMI SSM parameter is mutable. There is no CloudFormation resource signal: `CREATE_COMPLETE` does not prove Grafana is ready.

**No commands below have been executed. These are proposals for an approved isolated pilot only; no production changes.**

## Proposed CREATE runbook

### 1. Establish identity and local inputs

Use an already authenticated CloudShell or AWS CLI session—no access keys in commands. Run the commands from the directory containing the supplied `pilot.cfn.json` and `stack-policy.json`.

```bash
set -euo pipefail
export AWS_REGION=us-west-1 AWS_DEFAULT_REGION=us-west-1 AWS_PAGER=""

aws sts get-caller-identity
# STOP unless Account and Arn match the approved pilot operator/account.

export VPC_ID='<approved-vpc-id>'
export SUBNET_ID='<approved-private-subnet-id>'
export STACK='isolated-monitoring-pilot'
export CHANGE_SET='pilot-create-reviewed'
export DIGEST='sha256:1c88285f1dd391a62232c010e6c224846e6a73bdc583b3365be2eba614b7919e'

aws cloudformation describe-stacks --stack-name "$STACK"
```

Proceed only if the last command specifically reports that the stack does not exist; do not interpret authorization/network errors as absence. Because `set -e` exits on that expected error, resume subsequent sections in the authenticated shell after checking it.

### 2. Verify the subnet’s **effective** network path

```bash
aws ec2 describe-subnets --subnet-ids "$SUBNET_ID"
aws ec2 describe-vpcs --vpc-ids "$VPC_ID"
aws ec2 describe-vpc-attribute --vpc-id "$VPC_ID" \
  --attribute enableDnsSupport
aws ec2 describe-vpc-attribute --vpc-id "$VPC_ID" \
  --attribute enableDnsHostnames

RT_ID=$(aws ec2 describe-route-tables \
  --filters "Name=association.subnet-id,Values=$SUBNET_ID" \
  --query 'RouteTables[0].RouteTableId' --output text)

if [ "$RT_ID" = None ]; then
  RT_ID=$(aws ec2 describe-route-tables \
    --filters "Name=vpc-id,Values=$VPC_ID" \
              "Name=association.main,Values=true" \
    --query 'RouteTables[0].RouteTableId' --output text)
fi
test "$RT_ID" != None

aws ec2 describe-route-tables --route-table-ids "$RT_ID"
aws ec2 describe-network-acls \
  --filters "Name=association.subnet-id,Values=$SUBNET_ID"
aws ec2 describe-vpc-endpoints \
  --filters "Name=vpc-id,Values=$VPC_ID"
```

Document and approve:

- Subnet belongs to `$VPC_ID`, is available, and has capacity.
- Actual DNS resolution path works. Review DHCP/custom DNS if applicable; this SG does not explicitly allow custom DNS traffic.
- For each required destination, apply longest-prefix routing; no matching blackhole routes.
- Public package repositories, Docker registry/auth/CDNs and SSM have working HTTPS access. SSM endpoints alone do not provide public image/package downloads.
- NACLs permit outbound HTTPS and return ephemeral traffic; check custom DNS requirements.
- A direct internet-gateway route is **not sufficient** for this instance without a public IP.

For an approved public-NAT path:

```bash
export NAT_ID='<nat-id-from-effective-route>'
aws ec2 describe-nat-gateways --nat-gateway-ids "$NAT_ID"
```

Require NAT `available`, public connectivity and an associated public address. Take its subnet ID from that result and repeat the explicit-association/main-fallback route-table lookup for the **NAT subnet**. Require an active internet-gateway route and verify the gateway belongs to this VPC:

```bash
aws ec2 describe-internet-gateways \
  --filters "Name=attachment.vpc-id,Values=$VPC_ID"
```

Review the NAT subnet NACL too. Record evidence from an approved existing test facility where available; route inspection alone does not prove end-to-end downloads.

**Do not modify routes, NAT, DNS, NACLs, endpoints or existing security groups. Stop if inadequate.**

### 3. Verify AMI and image; approve egress

```bash
AMI_PARAM='/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64'
AMI_ID=$(aws ssm get-parameter --name "$AMI_PARAM" \
  --query 'Parameter.Value' --output text)
aws ec2 describe-images --image-ids "$AMI_ID"
```

Verify trusted Amazon ownership, available state, x86_64 and compatibility. Record the AMI ID; later compare against the change set’s resolved parameter.

On an approved Docker-capable review host—not assuming CloudShell has Docker:

```bash
IMAGE="docker.io/grafana/grafana@$DIGEST"
docker buildx imagetools inspect "$IMAGE"
docker pull --platform linux/amd64 "$IMAGE"
docker image inspect "$IMAGE" \
  --format '{{.Os}}/{{.Architecture}} {{.Id}} {{json .RepoDigests}}'
```

Require Linux/amd64 and config ID:

```
sha256:bc5ca66188ced0ed137172d30a53944c7f13e183c099cae842da777103feedaa
```

Record the image provenance and review published vulnerabilities under the project’s normal process. Digest integrity is not publisher-signature verification. Do not deploy `latest`.

Only after documented network approval:

```bash
export HTTPS_EGRESS_CIDR='<approved-valid-IPv4-CIDR>'
# Public registry/CDN access typically requires 0.0.0.0/0 via verified NAT.
```

### 4. Create—not execute—the CREATE change set

Initial creation requires `CAPABILITY_IAM`: the template creates an unnamed IAM role/profile. `CAPABILITY_NAMED_IAM` is unnecessary.

```bash
aws cloudformation validate-template --template-body file://pilot.cfn.json

aws cloudformation create-change-set \
  --stack-name "$STACK" \
  --change-set-name "$CHANGE_SET" \
  --change-set-type CREATE \
  --template-body file://pilot.cfn.json \
  --capabilities CAPABILITY_IAM \
  --parameters \
    ParameterKey=VpcId,ParameterValue="$VPC_ID" \
    ParameterKey=SubnetId,ParameterValue="$SUBNET_ID" \
    ParameterKey=InstanceType,ParameterValue=t3.small \
    ParameterKey=AmiId,ParameterValue="$AMI_PARAM" \
    ParameterKey=GrafanaDigest,ParameterValue="$DIGEST" \
    ParameterKey=EgressReview,ParameterValue=verified-private-subnet-dns-and-required-egress \
    ParameterKey=HttpsEgressCidr,ParameterValue="$HTTPS_EGRESS_CIDR"

aws cloudformation wait change-set-create-complete \
  --stack-name "$STACK" --change-set-name "$CHANGE_SET"

aws cloudformation describe-change-set \
  --stack-name "$STACK" --change-set-name "$CHANGE_SET"
```

**Change-set check.** Require exactly four `Add` changes matching the supplied logical IDs; no other resource changes. Verify all parameters, resolved AMI, security settings and template. Expected instance-owned ENI/EBS are additional service-created artifacts. Do not execute if the AMI changed without review.

### 5. Approved pilot execution and protection

The owner authorized a new isolated EC2 pilot. Execute the matching, verified CREATE change set under that authorization:

```bash
aws cloudformation execute-change-set \
  --stack-name "$STACK" --change-set-name "$CHANGE_SET"
aws cloudformation wait stack-create-complete --stack-name "$STACK"

aws cloudformation set-stack-policy \
  --stack-name "$STACK" \
  --stack-policy-body file://stack-policy.json
aws cloudformation get-stack-policy --stack-name "$STACK"
```

`create-change-set` has no stack-policy input. Apply and verify the supplied policy immediately after successful creation; allow no intervening updates. The policy protects future instance updates, not initial bootstrap or stack deletion.

On failure, inspect stack events and inventory retained volumes before cleanup. Do not repeatedly recreate blindly.

### 6. Verify secure bootstrap through SSM

```bash
INSTANCE_ID=$(aws cloudformation describe-stacks --stack-name "$STACK" \
  --query 'Stacks[0].Outputs[?OutputKey==`InstanceId`].OutputValue | [0]' \
  --output text)

aws ec2 describe-instances --instance-ids "$INSTANCE_ID"
aws ssm describe-instance-information \
  --filters "Key=InstanceIds,Values=$INSTANCE_ID"

aws ssm start-session --target "$INSTANCE_ID"
```

Require SSM `Online`, no public IP and expected subnet/security group. Use an authorized SSM operator; the instance role does not grant operator session permissions. CLI sessions need the Session Manager plugin.

Inside the SSM shell:

```bash
sudo cloud-init status --wait
sudo systemctl is-active amazon-ssm-agent docker monitoring-grafana
sudo stat -c '%a %u:%g %n' /etc/monitoring-pilot/admin-password
sudo docker inspect monitoring-grafana \
  --format '{{.Config.Image}} {{.Image}} {{json .HostConfig.PortBindings}}'
curl --fail --silent --show-error http://127.0.0.1:3000/api/health
```

Require password file mode `400`, owner `472:472`, expected image/config digest, loopback port binding and healthy database response. **Never print the password, enable shell tracing, or copy it into command history, logs or chat.** Use the designated private credential handoff for browser sign-in. Keep the value out of shell history, logs, screenshots and chat.

If SSM is offline, investigate existing network/bootstrap evidence; do not open SSH or public Grafana access.

### 7. Private port forwarding

From a trusted workstation with authenticated AWS CLI and Session Manager plugin:

```bash
aws ssm start-session --region us-west-1 \
  --target "$INSTANCE_ID" \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["3000"],"localPortNumber":["13000"]}'
```

Open `http://127.0.0.1:13000` on that same workstation. No ingress rule is needed. A CloudShell tunnel terminates in CloudShell, **not** on the workstation; do not expose it through a public proxy. Close the session when finished.

### 8. Cleanup—including retained EBS

Before approved stack deletion, record exact instance volume IDs:

```bash
aws ec2 describe-instances --instance-ids "$INSTANCE_ID" \
  --query 'Reservations[0].Instances[0].BlockDeviceMappings'

aws cloudformation delete-stack --stack-name "$STACK"
aws cloudformation wait stack-delete-complete --stack-name "$STACK"
```

For each recorded pilot volume, inspect first:

```bash
export VOLUME_ID='<recorded-pilot-volume-id>'
aws ec2 describe-volumes --volume-ids "$VOLUME_ID"
```

Require matching recorded identity/tags, no attachments and state `available`. The volume contains Grafana data and its password. Retain securely under the approved retention decision, or explicitly approve destruction:

```bash
aws ec2 delete-volume --volume-id "$VOLUME_ID"
```

Any approved snapshots require separate retention/deletion tracking. Also inventory retained EBS after failed creation or rollback. Never bulk-delete by loose tag matching, and never delete the shared VPC, subnet, routes, NAT, endpoints or unrelated resources.

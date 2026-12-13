# Standalone Monitoring System pilot validation

Region validated: us-west-1. This stack creates one separate Grafana pilot and its security group, IAM role, and instance profile. The IAM role carries AmazonSSMManagedInstanceCore only. It does not change existing hosts, Grafana, Datadog or alert routing.

The local check script parsed the template, verified the four resource types, private network interface, empty ingress, encrypted gp3 root, required IMDSv2 and SSM role, and ran bash syntax validation and regional cfn-lint. The machine result is runtime/discovery/ec2-pilot-validation.json. The authentic registry manifest and configuration were hashed and verified for linux/amd64; the digest is recorded in runtime/discovery/ec2-pilot-image.json.

The default Docker Desktop socket on this Mac was unavailable. Local checks establish template and bootstrap syntax; they do not establish container startup, SSM registration, authenticated Grafana access or AWS resource creation. Verify those on the dedicated pilot and record resource IDs and health before reporting it operational.

The encrypted 20 GiB root volume persists Grafana's data and credentials across container restarts and is retained on instance/stack removal. Track its ID for explicit disposal of pilot data and cost. Use the accompanying stack policy to prevent inadvertent instance update or replacement. A changed AMI or Grafana digest requires a deliberate rebuild. Apply the stack policy through CloudFormation as part of the controlled procedure; its presence in the repository does not apply it automatically.

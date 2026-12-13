"""Request project DevOps procedures for the locally linted standalone stack."""
from discovery import project,run,_codex
from pathlib import Path
out=project/'repository/infrastructure/ec2-pilot'
context=(out/'pilot.cfn.json').read_text()+'\n'+(project/'runtime/discovery/ec2-pilot-image.json').read_text()+'\n'+(out/'stack-policy.json').read_text()
r=run('devops','gpt-6-astra',_codex,'Produce concise exact CloudFormation CREATE change-set runbook for signed-in AWS CloudShell or AWS CLI in us-west-1. Include STS identity, subnet verification of effective route including VPC main fallback/NAT, secure SSM bootstrap and private port forwarding, image verification, no other resources touched, initial IAM role capability, stack policy and cleanup for retained EBS. Do not include raw keys or show the admin password. No external action.',context,'file-ec2-pilot-v1-runbook')
if r['status']!='returned':raise SystemExit(r.get('reason','failed'))
(out/'README.md').write_text(r['result']+'\n')

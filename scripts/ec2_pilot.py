"""Request roster agreement and locally validate the platform and DevOps pilot package."""
import concurrent.futures
import json
import hashlib
import re
import subprocess
import sys
from pathlib import Path
from discovery import project,run,_codex,_claude

repo=project/'repository'
phase='file-ec2-pilot-v1'
out=repo/'infrastructure/ec2-pilot'
out.mkdir(exist_ok=True,parents=True)
validation=project/'runtime/discovery/ec2-pilot-validation.json'
if validation.exists() and (out/'pilot.cfn.json').exists():
    saved=json.loads(validation.read_text())
    digest=hashlib.sha256((out/'pilot.cfn.json').read_bytes()).hexdigest()
    if saved.get('template_sha256')==digest and saved.get('cfn_lint_exit')==0:
        if not (out/'README.md').exists():subprocess.run([sys.executable,str(repo/'scripts/ec2_pilot_runbook.py')],check=True)
        print('Retained the already validated standalone pilot '+digest)
        raise SystemExit(0)
scope="""The owner authorizes a brand-new dedicated AWS EC2 pilot for the Monitoring System, with a new separate Grafana instance. We prepare local IaC only until account/network/region are verified. No existing hosts, existing Grafana, Datadog, alert routes or production instrumentation may be changed. This is a single-host, non-HA pilot, not approval to replace production paging. Design CloudFormation JSON deployable to a preverified VPC/subnet; default instance t3.small x86_64 AL2023 SSM public AMI parameter, encrypted gp3 volume, IMDSv2 mandatory. New SG with zero inbound (avoid default open ingress), new EC2 role for SSM core only, no SSH/keypair, no public IPv4 by default. Require private subnet with functioning NAT and DNS or fully documented approved egress (packages and external registry require actual egress). Only Grafana on loopback 3000 via SSM port forwarding; no integration credentials; separate persistent data and secure random admin bootstrap with restricted local storage; no generated credential output or logs. Materialize Grafana via systemd and official upstream Docker OCI image pinned by operator-supplied sha256 digest, no floating tag. Minimum health verification via SSM; no implicit production-page or live ingestion. No automatic modifications outside new named stack; clearly document any IAM capability, costs and deletion behavior. Specify architecture and staffing and local test verification. Do not access AWS or request credentials."""
evidence=(repo/'docs/platform-architecture-decision.md').read_text()+'\n'+(repo/'docs/discovery-inputs.md').read_text()
def result(role,model,fn,prompt,context,suffix):
    record=run(role,model,fn,prompt,context,phase+'-'+suffix)
    if record['status']!='returned':raise RuntimeError(role+' failed: '+record.get('reason','unknown'))
    return record['result']
def code(raw):
    m=re.fullmatch(r'```[^\n]*\n(.*)\n```',raw.strip(),re.S)
    return m[1] if m else raw.strip()
arch=result('architect','gpt-6-astra',_codex,'Propose role ownership, milestones, architecture and concrete readiness checks for this bounded standalone pilot.',scope+'\n'+evidence,'roster')
(out/'architecture.md').write_text(arch+'\n')
lead=result('lead','claude-fable-5-2',_claude,'Review roster and architecture, assign actual implementation roles platform and DevOps, specify local and AWS verification. Begin APPROVED or CHANGES REQUIRED without preliminary prose. Approve local implementation only if boundaries are clear.',scope+'\n'+arch,'roster')
(out/'roster-review.md').write_text(lead+'\n')
if 'APPROVED' not in lead[:42].upper():
    arch=result('architect','gpt-6-astra',_codex,'Resolve all lead comments, return complete revised bounded implementation plan and roster.',scope+'\n'+arch+'\n'+lead,'reconcile')
    (out/'architecture.md').write_text(arch+'\n')
    lead=result('lead','claude-fable-5-2',_claude,'Assess revised plan and roster. Begin APPROVED or CHANGES REQUIRED.',scope+'\n'+arch,'reconcile')
    (out/'roster-review.md').write_text(lead+'\n')
if 'APPROVED' not in lead[:42].upper():raise RuntimeError('Roster agreement outstanding')
template=result('platform','gpt-6.1-sol',_codex,'Write full AWS CloudFormation template in standard JSON, single JSON object only. Prefer Fn::Join for UserData; no invalid intrinsic keys or unresolved unbound variables in Fn::Sub. Respect all explicit scope requirements and avoid unrelated features. Use a secret-free digest-only parameter for the repository grafana/grafana; use a local bootstrapping password file mounted read-only with correct readability for grafana container user. Document outputs safely.',scope+'\n'+arch+'\n'+lead,'template')
template=json.loads(code(template))
(out/'pilot.cfn.json').write_text(json.dumps(template,indent=2)+'\n')
package=json.dumps(template)
ops=result('devops','gpt-6-astra',_codex,'Prepare an exact concise runnable deploy/check/cleanup runbook for this template. Include offline validation, AWS CLI identity/explicit region/VPC/subnet and NAT preflight, official Grafana digest/platform verification, change-set inspection then deliberate execution of only new resources, SSM Online and SSM tunnel, in-host health, controlled secure local admin initialization, private persistence and cost cleanup. Record which tests require AWS; do not report them as done.',scope+'\n'+package,'runbook')
(out/'README.md').write_text(ops+'\n')

"""Validate the standalone resource boundary and bootstrap offline."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

project=Path(__file__).resolve().parents[2]
folder=project/'repository/infrastructure/ec2-pilot'
template=folder/'pilot.cfn.json'
doc=json.loads(template.read_text())
cidr=doc['Parameters']['HttpsEgressCidr']['AllowedPattern']
assert re.fullmatch(cidr,'0.0.0.0/0') and re.fullmatch(cidr,'10.2.3.4/32') and not re.fullmatch(cidr,'invalid-subnet')
res=doc['Resources']
types=[r['Type'] for r in res.values()]
allowed={'AWS::EC2::Instance','AWS::EC2::SecurityGroup','AWS::EC2::SecurityGroupEgress','AWS::IAM::Role','AWS::IAM::InstanceProfile','AWS::EC2::Volume','AWS::EC2::VolumeAttachment','AWS::CloudFormation::WaitConditionHandle','AWS::CloudFormation::WaitCondition'}
assert set(types)<=allowed,types
def only(kind):
    hits=[(k,r['Properties']) for k,r in res.items() if r['Type']==kind]
    assert len(hits)==1,(kind,hits)
    return hits[0]
instance_id,instance=only('AWS::EC2::Instance')
sg_id,sg=only('AWS::EC2::SecurityGroup')
assert not sg.get('SecurityGroupIngress')
assert 'KeyName' not in instance
assert instance.get('MetadataOptions',{}).get('HttpTokens')=='required'
interfaces=instance.get('NetworkInterfaces',[])
assert len(interfaces)==1 and interfaces[0].get('AssociatePublicIpAddress') in (False,'false')
assert {'Ref':sg_id} in interfaces[0]['GroupSet']
assert all(d['Ebs']['Encrypted'] in (True,'true') and d['Ebs'].get('VolumeType')=='gp3' for d in instance['BlockDeviceMappings'])
role_name,role=only('AWS::IAM::Role')
assert not role.get('Policies')
assert 'AmazonSSMManagedInstanceCore' in json.dumps(role['ManagedPolicyArns'])
assert 'ec2.amazonaws.com' in json.dumps(role['AssumeRolePolicyDocument'])
def render(v):
    if isinstance(v,str):return v
    if isinstance(v,list):return ''.join(map(render,v))
    if 'Fn::Base64' in v:return render(v['Fn::Base64'])
    if 'Fn::Sub' in v:return render(v['Fn::Sub'][0] if isinstance(v['Fn::Sub'],list) else v['Fn::Sub'])
    if 'Fn::Join' in v:return v['Fn::Join'][0].join(map(render,v['Fn::Join'][1]))
    if 'Ref' in v:return '$'+'{'+v['Ref']+'}'
    raise ValueError(v)
script=render(instance['UserData'])
assert '127.0.0.1:3000' in script and 'grafana/grafana' in script and 'sha256' in (script+json.dumps(doc['Parameters']))
assert not re.search(r'set\s+-[^\n]*x',script)
syntax=subprocess.run(['bash','-n'],input=script,text=True,capture_output=True)
assert syntax.returncode==0,syntax.stderr
linter=project/'runtime/pilot-validation-env/bin/cfn-lint'
proc=subprocess.run([str(linter),'-r','us-west-1','-t',str(template)],text=True,capture_output=True)
report={'template_sha256':hashlib.sha256(template.read_bytes()).hexdigest(),'resource_types':types,'local_boundary_checks':'passed','bootstrap_bash_syntax':'passed','cfn_lint_exit':proc.returncode,'cfn_lint_findings':(proc.stdout+proc.stderr)[:6000],'aws_deployment':'not executed'}
(project/'runtime/discovery/ec2-pilot-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report));raise SystemExit(proc.returncode)

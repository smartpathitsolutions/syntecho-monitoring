"""Coordinate evidence-bound design, local delivery and QA without provider-side tools."""
import json
import re
from pathlib import Path
import sys

from discovery import project, run, _claude, _codex

docs = project/'repository/docs'
repo = project/'repository'
source = Path(sys.argv[1]).resolve()
evidence = source.read_text()
spec = (docs/'proposed-design.md').read_text()+'\nMandatory review corrections:\n'+(docs/'initial-review.md').read_text()
prompt = ('Owner authorizes immediate local implementation, not production or cutover. Using the verified inventory and preceding design, '
          'define the directly implementable local milestone you recommend, including an evidence-preserving, viewable output, '
          'explicit unknowns, evidence timestamps, an automated test. Specify staffing by role and precise acceptance. Distinguish proposed scope from verified observations.')
architect = run('architect','gpt-6-astra',_codex,prompt,spec+'\n'+evidence,'inventory-design')
if architect['status']!='returned':sys.exit(1)
(docs/'inventory-design.md').write_text(architect['result'])
lead = run('lead','claude-fable-5-2',_claude,'Review technical design for this authorized local milestone. Start with APPROVED or CHANGES REQUIRED. No external write actions. Confirm implementation and independent QA roles and exact local evidence requirements.',architect['result']+'\n'+evidence,'inventory-design')
if lead['status']!='returned':sys.exit(1)
(docs/'inventory-review.md').write_text(lead['result'])
for revision in range(2):
    if re.match(r'^\W*APPROVED\b',lead['result'],re.I):break
    phase='inventory-revision-'+str(revision+1)
    architect=run('architect','gpt-6-astra',_codex,'Resolve every lead change request; return a compact amended specification with exact offline acceptance and proof limits.',architect['result']+'\n'+lead['result']+'\n'+source.read_text(),phase)
    if architect['status']!='returned':sys.exit(1)
    (docs/'inventory-design.md').write_text(architect['result'])
    lead=run('lead','claude-fable-5-2',_claude,'Start with APPROVED or CHANGES REQUIRED. Review this revision against your recorded corrections. Local only; leave production evidence gaps explicit.',lead['result']+'\n'+architect['result'],phase)
    if lead['status']!='returned':sys.exit(1)
    (docs/'inventory-review.md').write_text(lead['result'])
if not re.match(r'^\W*APPROVED\b',lead['result'],re.I):sys.exit(2)

# Provider work stays inside this new project. Only an approved local milestone is routed.
import datetime
import shutil
import subprocess
import uuid
from discovery import save
codex=shutil.which('codex') or '/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex'
for role,model,description,sandbox in [
    ('implementation','claude-fable-5-2','Implement the agreed local milestone and run its acceptance suite. Keep existing scripts and evidence intact. Report commands, actual results and missing acceptance evidence.','workspace-write'),
    ('qa','gpt-6-astra','Independently inspect the local implementation, run its test suite and verify the viewable output. Report pass or fail with commands and gaps.','read-only')
]:
    previous=project/'runtime/discovery'/('local-'+role+'.json')
    if role=='implementation' and previous.exists():
        prior=json.loads(previous.read_text())
        logfile=project/'runtime/discovery'/('local-'+role+'.log')
        if prior.get('status')=='running' and logfile.is_file():
            try:
                payload=json.loads(logfile.read_text().splitlines()[-1])
                if not payload.get('is_error') and list(payload.get('modelUsage',{}))==[model]:
                    (project/'runtime/discovery'/('local-'+role+'-report.txt')).write_text(payload['result'])
                    prior.update(status='returned',observed_model=model,proof='modelUsage',completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
                    save('local-'+role+'.json',prior)
            except (ValueError, IndexError):
                pass
    if previous.is_file() and json.loads(previous.read_text()).get('status')=='returned':
        continue
    task=description+' Read docs/inventory-design.md, docs/inventory-review.md and '+str(source.relative_to(repo))+'. Work only in this project; all external systems, credentials, and production are outside scope. Synthetic observations must be labelled. No commits or deployment.'
    receipt=dict(id=str(uuid.uuid4()),project=project.name,role=role,phase='local-delivery',requested_model=model,status='running',started_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
    outfile=project/'runtime/discovery'/('local-'+role+'-report.txt')
    args=[codex,'exec','--ephemeral','--ignore-user-config','--disable','apps','--disable','hooks','-c','web_search="disabled"','-c','mcp_servers={}','-c','sandbox_workspace_write.network_access=false','-m',model,'--sandbox',sandbox,'--output-last-message',str(outfile),'-']
    if role=='implementation':
        args=[sys.executable,str(repo/'scripts/fable_local_files.py')]
    workdir=repo
    if role=='qa':
        review=project/'runtime/discovery/qa-source'
        if not review.exists():
            shutil.copytree(repo,review,ignore=shutil.ignore_patterns('.git','__pycache__','*.pyc'))
            subprocess.run(['git','init','-q'],cwd=review,check=True)
            subprocess.run(['git','add','.'],cwd=review,check=True)
            subprocess.run(['git','-c','user.name=Monitoring Local Coordinator','-c','user.email=local@localhost','commit','-qm','Pin local QA source'],cwd=review,check=True)
        receipt['revision']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=review,text=True).strip()
        workdir=review
    with (project/'runtime/discovery'/('local-'+role+'.log')).open('w') as log:
        proc=subprocess.Popen(args,cwd=workdir,stdin=subprocess.PIPE,stdout=log,stderr=log,text=True)
        receipt['pid']=proc.pid;save('local-'+role+'.json',receipt)
        try:
            proc.communicate(task,timeout=1500)
        except subprocess.TimeoutExpired:
            proc.terminate();proc.wait()
        if role=='implementation' and proc.returncode==0:
            files=sorted((project/'runtime/discovery').glob('file-*.json'))
            successful=[json.loads(f.read_text()) for f in files]
            if len(successful)==5 and all(f.get('observed_model')==model and f.get('status')=='returned' for f in successful):
                outfile.write_text('Five local artifacts returned by the exact Fable model. Independent QA pending.')
                receipt.update(observed_model=model, proof='Five exact-model usage receipts')
        receipt.update(status='returned' if proc.returncode==0 and outfile.is_file() else 'blocked',exit_code=proc.returncode,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
        save('local-'+role+'.json',receipt)
        if receipt['status']!='returned':sys.exit(3)

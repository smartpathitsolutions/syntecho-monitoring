"""Execute the independent architect's local acceptance plan against a pinned source."""
from pathlib import Path
from discovery import project, run, _codex, save
import json, hashlib, shutil, subprocess, tempfile, time
from datetime import datetime,timezone

store=project/'runtime/discovery';repo=project/'repository'
while not (store/'qa-rework-lead.json').exists() or json.loads((store/'qa-rework-lead.json').read_text())['status']=='running':
    time.sleep(3)
while not (repo/'docs/local-tabletop.md').exists() or '## Recorded local exercise' not in (repo/'docs/local-tabletop.md').read_text():
    time.sleep(3)
base=store/'qa-retest-source'
if not base.exists():
    shutil.copytree(repo,base,ignore=shutil.ignore_patterns('.git','__pycache__','*.pyc'))
    for args in [['git','init','-q'],['git','add','.'],['git','-c','user.name=Monitoring Local Coordinator','-c','user.email=local@localhost','commit','-qm','Pin local rework for independent acceptance']]:
        subprocess.run(args,cwd=base,check=True)
rev=subprocess.check_output(['git','rev-parse','HEAD'],cwd=base,text=True).strip()
old=(store/'local-qa-report.txt').read_text()
plan=run('architect','gpt-6-astra',_codex,'Independently specify the retest for each defect. The runner supports all of: full suite, externally isolated two-run verifier with writable temp output, independent manifests, missing-ID regression, evidence metadata, individual cases, browser mobile/desktop, tabletop receipts and source cleanliness. Return a concise decision on scope and request any unresolved checks. You will receive observed outputs before giving a verdict.',old+'\nPinned SHA '+rev,'retest-plan')
if plan['status']!='returned':raise SystemExit(1)
out=Path(tempfile.mkdtemp(prefix='monitoring-independent-qa-'));m=base/'local_m1'
env=dict(__import__('os').environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(out))
def check(args,cwd=base):
    try:
        p=subprocess.run(args,cwd=cwd,capture_output=True,text=True,timeout=240,env=env)
        return dict(exit_code=p.returncode,output=(p.stdout+p.stderr)[-5500:])
    except subprocess.TimeoutExpired:return dict(exit_code=None,output='Timed out')
results=dict(revision=rev,qa_plan=plan['id'],observed=datetime.now(timezone.utc).isoformat())
results['suite']=check(['/usr/bin/sandbox-exec','-p','(version 1)(allow default)(deny network*)','/opt/homebrew/bin/python3','-B','-m','unittest','discover','-s','local_m1','-p','test_*.py'])
results['verifier']=check(['/opt/homebrew/bin/python3','-B','local_m1/verify.py','--offline','--as-of','2026-11-11T17:00:00Z','--snapshot','local_m1/snapshot','--output',str(out/'verified')])
results['hashes']={f:hashlib.sha256((m/'snapshot/evidence'/f).read_bytes()).hexdigest()==h for f,h in json.loads((m/'snapshot/evidence/manifest.json').read_text()).items()}
results['missing_id']=check(['/opt/homebrew/bin/python3','-B','-c',"import analysis,json; a=json.load(open('snapshot/register.json'))[0];del a['id']; print(analysis.validate_register([a]));assert analysis.validate_register([a])"],m)
items=json.loads((m/'snapshot/register.json').read_text())
results['metadata']=all(set(('subtype','scope','collection_time','timestamp_precision','sanitization')).issubset(x) for x in items)
if (out/'verified/run-1/results.json').exists():
 rows=json.loads((out/'verified/run-1/results.json').read_text())
 results['case_evidence']=[{'id':row['id'],'status':row['status'],'fields':list(row),'examples':{k:v[:1] for k,v in row.items() if isinstance(v,list) and v}} for row in rows]
manifest=(out/'verified/verification.json')
if manifest.exists():results['verification']=json.loads(manifest.read_text())
results['tabletop']=(base/'docs/local-tabletop.md').read_text()[-2300:]
results['repo_clean']=check(['git','status','--porcelain'])
pw=project.parent/'76b4915d-7b69-4756-8eff-71d5c0f923e7/runtime/office-team/providers/browser/node_modules/playwright-core'
script="""const {chromium}=require(process.argv[1]);(async()=>{const b=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});for(const w of [390,1440]){const p=await b.newPage({viewport:{width:w,height:900},isMobile:w<500});await p.goto(process.argv[2]);console.log(JSON.stringify(await p.evaluate(()=>({width:innerWidth,pageWidth:document.documentElement.scrollWidth,h1:document.querySelector('h1').textContent,passRows:[...document.querySelectorAll('tr')].filter(e=>/T[0-8]pass/.test(e.textContent)).length}))));await p.close()}await b.close()})().catch(e=>{console.error(e.message);process.exitCode=1});"""
results['browser']=check(['/opt/homebrew/bin/node','-e',script,str(pw),(m/'report/index.html').as_uri()])
save('retest-observations.json',results)
verdict=run('architect','gpt-6-astra',_codex,'Independently issue PASS, FAIL or PARTIAL for local M1. Compare original issues with these actual runner outcomes. Distinguish checked facts from remaining gaps and coordinator signoff. Production stays outside scope.',old+'\n'+json.dumps(results),'retest-verdict')
if verdict['status']=='returned':(store/'final-qa-report.txt').write_text(verdict['result']+'\n')

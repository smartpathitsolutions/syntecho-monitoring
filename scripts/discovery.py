"""Run isolated Monitoring System discovery using the installed exact-model Office adapters."""
import concurrent.futures
import datetime
import json
import os
from pathlib import Path
import sys
import tempfile
import uuid

project = Path(__file__).resolve().parents[2]
runtime = project / 'runtime/discovery'
adapters = project.parent / '76b4915d-7b69-4756-8eff-71d5c0f923e7/runtime/office-team'
sys.path.insert(0, str(adapters))
from portal_providers import _claude, _codex, ProviderError

def save(name, data):
    dest = runtime / name
    temp = dest.with_name(dest.name + '.' + uuid.uuid4().hex)
    temp.write_text(json.dumps(data, indent=2))
    temp.replace(dest)

def run(role, model, fn, scope, evidence, phase):
    key = phase+'-'+role
    existing=runtime/(key+'.json')
    if existing.is_file():
        prior=json.loads(existing.read_text())
        if prior.get('status')=='returned':
            return prior
    receipt = dict(id=str(uuid.uuid4()), project=project.name, role=role, requested_model=model, phase=phase,
                   pid=os.getpid(), started_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), status='running')
    save(key+'.json',receipt)
    try:
        prompt = ('You are the '+role+' for the isolated Monitoring System project. Write your response in English. '+scope+
                  ' Only use the evidence below. Separate observed facts, gaps and proposals. No production changes.\n'+evidence)
        with tempfile.TemporaryDirectory(prefix='monitoring-system-') as isolated:
            result,proof=fn(model,prompt,Path(isolated),360 if phase.startswith(('file-','separate-grafana-adr')) else 120)
        receipt.update(status='returned', observed_model=model, proof=proof, result=result)
    except Exception as e:
        receipt.update(status='blocked',reason=str(e)[:200] if isinstance(e,ProviderError) else type(e).__name__)
    receipt['completed_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    save(key+'.json',receipt)
    return receipt

if __name__=='__main__':
    evidence='\n'.join(p.read_text() for p in sorted((project/'repository/docs').glob('discovery-*.md')))
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        calls=[pool.submit(run,'architect','gpt-6-astra',_codex,'Develop a discovery architecture, risks and evidence requirements.',evidence,'discovery'),
               pool.submit(run,'lead','claude-fable-5-2',_claude,'Review technical feasibility, propose verifiable design, local tests and staffing contingent on discovery.',evidence,'discovery')]
        receipts=[f.result() for f in calls]
    if all(r['status']=='returned' for r in receipts):
        context=evidence+'\n'+'\n'.join(r['role']+': '+r['result'] for r in receipts)
        draft=run('architect','gpt-6-astra',_codex,'Reconcile both analyses. Produce a concrete local-first specification and staffing proposal. Identify any live-data gate explicitly.',context,'agreement')
        if draft['status']=='returned':
            run('lead','claude-fable-5-2',_claude,'Independently review the proposed specification. Start with APPROVED or CHANGES REQUIRED. Explain decisions, remaining prerequisites and precise local acceptance tests.',draft['result'],'agreement')

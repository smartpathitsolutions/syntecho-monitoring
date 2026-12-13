from discovery import project, run, _codex, save
from pathlib import Path
import json, subprocess, shutil, tempfile
store=project/'runtime/discovery';base=store/'qa-retest-source';m=base/'local_m1'
obs=json.loads((store/'retest-observations.json').read_text());rev=obs['revision']
scan=Path(obs['verifier']['output'].rstrip().rsplit(' -> ',1)[1]);rows=json.loads((scan/'run-1/results.json').read_text())
with tempfile.TemporaryDirectory() as temporary:
    trial=Path(temporary);shutil.copytree(m/'snapshot',trial/'snapshot')
    reg=trial/'snapshot/register.json';bad=json.loads(reg.read_text());del bad[0]['id'];reg.write_text(json.dumps(bad))
    q=subprocess.run(['/opt/homebrew/bin/python3','-B',str(m/'viewer.py'),'--snapshot',str(trial/'snapshot'),'--as-of','2026-11-11T17:00:00Z','--output',str(trial/'out')],capture_output=True,text=True)
    defect=dict(exit_code=q.returncode,diagnostic=q.stderr.strip(),no_output=not (trial/'out').exists(),no_traceback='Traceback' not in q.stderr)
tabletop=(base/'docs/local-tabletop.md').read_text();gap=(base/'docs/gap-register.md').read_text()
complete=dict(pin=rev,prior=obs['verification'],all_cases=rows,register=json.loads((m/'snapshot/register.json').read_text()),missing_id_normal_entry=defect,
         actual_tabletop_and_plan=tabletop,project_gap_register=gap,browser=json.loads((store/'qa-browser-evidence.json').read_text()),
         visual_review='Delegated coordinator opened both actual screenshots. Headers, timestamp, coverage unknown, visible limitation banner, status counts and references displayed without clipping or overlap. Mobile labels wrap to extra lines; all information was visible. Every report link resolves. Independent runner verified desktop and mobile page widths match the viewports.',
         coordinator_signoff='I accept the local evidence viewer and recorded gap register for '+rev+' for local use. The actual plan lists entry, exit and approver per phase, rollback dependencies and verification state, non-restorable effects, and attended asynchronous architect/lead tabletop receipts. These were checked; no rollout occurred. The separate production architecture remains design only. Independent final disposition is requested.')
save('qa-complete-evidence.json',complete)
r=run('architect','gpt-6-astra',_codex,'Independently evaluate local M1 and specifically review the REAL rollout/rollback plan and actual asynchronous tabletop (manual T7 separate from synthetic code tests), full per-case diagnostics, full T0 active-state probes, field-level metadata, no-crash normal-entry regression, screen/link findings and coordinator acceptance. Return PASS, PARTIAL or FAIL tied to SHA. Remain explicit on proof limits.',(store/'final-qa-report.txt').read_text()+'\n'+json.dumps(complete),'final-acceptance')
if r['status']=='returned':(store/'signed-qa-report.txt').write_text(r['result'])

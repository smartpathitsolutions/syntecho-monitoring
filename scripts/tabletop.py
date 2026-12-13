from discovery import project, run, _claude, _codex
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
source=project/'repository/docs/local-tabletop.md'
scenario=source.read_text()
with ThreadPoolExecutor(2) as pool:
    futures=[pool.submit(run,role,model,fn,'Participate now in this asynchronous project-local tabletop. Decide what to do when shadow differs from the current paging system, how to record evidence and recover. Use no tools, send no notifications; respond in 100 words at most. Explicitly distinguish this exercise from production verification.',scenario,'tabletop') for role,model,fn in [('architect','gpt-6-astra',_codex),('lead','claude-fable-5-2',_claude)]]
    receipts=[f.result() for f in futures]
if all(r['status']=='returned' for r in receipts):
 with source.open('a') as f:
    f.write('\n## Recorded local exercise\n\nCoordinator facilitated these asynchronous role responses. No paging or production action ran.\n')
    for r in receipts:f.write('\n### '+r['role'].title()+'\n\n'+r['observed_model']+' · '+r['completed_at']+' · '+r['id']+'\n\n'+r['result']+'\n')

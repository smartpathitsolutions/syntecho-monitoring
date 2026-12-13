"""Distribute a single Fable engineering seat's work into bounded, validated file outputs."""
import json
import re
from pathlib import Path
from discovery import _claude, project, run
from portal_providers import CLAUDE_EFFORT
CLAUDE_EFFORT.set("medium")

repo=project/'repository'
design=(repo/'docs/inventory-design.md').read_text()
inventory=(repo/'docs/discovery-inputs.md').read_text()
base=repo/'local_m1';base.mkdir(exist_ok=True)
deliverables=[
    ('analysis.py','Implement pure Python 3 stdlib logic for versioned evidence references, coverage gap calculation, tags, deterministic log filtering/sampling, Decimal cost and monitor transitions as defined in T1-T6. Public functions for later tests; no external I/O.'),
    ('viewer.py','Build the offline static HTML viewer and deterministic machine-readable report for this entire approved spec. Read checked-in snapshot and prior analysis functions. Provide a CLI; escape all input for display. Include all actual observed evidence and limitations.'),
    ('test_m1.py','Write comprehensive offline unittest coverage of T1-T8, positive and negative cases using prior modules. Tests must be runnable locally without credentials, network or dependencies.'),
    ('verify.py','Create a stdlib CLI that performs T0 isolation probe/scan and starts tests under macOS sandbox-exec deny network, produces evidence, determinism and hash verification. Never modify production or call external APIs.'),
    ('README.md','Document single command to generate/report/test, precise requirements and actual limitations. List the evidence custody and local QA/rollout/rollback acceptance steps and unverified sign-offs; no invented receipts.')
]
for name,instruction in deliverables:
    p=base/name
    context=design+'\nObserved aggregate evidence:\n'+inventory
    for other,_ in deliverables:
        if (base/other).exists():
            context+='\n'+other+':\n'+(base/other).read_text()
    task='Be concise. Write maintainable code, limiting implementation to the requirements for this file. Deliver exactly the contents of '+name+' in a single fenced code block; no surrounding prose. '+instruction
    receipt=run('lead','claude-fable-5-2',_claude,task,context,'file-'+name.replace('.','-'))
    if receipt['status']!='returned':raise SystemExit(1)
    body=receipt['result'].strip()
    if body.startswith('```'):
        match=re.fullmatch(r'```[^\n]*\n(.*)\n```',body,re.S)
        if match:body=match.group(1)
    if name.endswith('.py'):compile(body,name,'exec')
    p.write_text(body+'\n')

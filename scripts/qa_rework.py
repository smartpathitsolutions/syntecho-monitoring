"""Route independent findings to the exact lead and stage a clean independent QA rerun."""
from pathlib import Path
import json
from discovery import project, run, _claude, _codex
from portal_providers import CLAUDE_EFFORT
CLAUDE_EFFORT.set('medium')
r=project/'repository';m=r/'local_m1'
failure=(project/'runtime/discovery/local-qa-report.txt').read_text()
def snippet(name,lo,hi):
    return ''.join((m/name).read_text().splitlines(True)[lo-1:hi])
context=failure+'\n'+snippet('analysis.py',54,91)+'\n'+snippet('verify.py',311,351)+'\n'+snippet('verify.py',379,420)+'\n'+(r/'docs/inventory-design.md').read_text()
req='Provide a JSON object only, keys "format_reference" and "run_suite", each containing the entire replacement Python function. Fix missing/non-string artifact IDs and invalid primitive types. Make run_suite record individual case names, diagnostics and actual return codes deterministically, preserving existing callers, all original output keys and stable output. Keep human duration data out of machine report.'
v=run('lead','claude-fable-5-2',_claude,req,context,'qa-rework')
if v['status']!='returned':raise SystemExit(1)
text=v['result'];i=text.find('{');payload,_=json.JSONDecoder().raw_decode(text[i:])
import ast
for name,file in [('format_reference','analysis.py'),('run_suite','verify.py')]:
    p=m/file;src=p.read_text();node=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name==name)
    lines=src.splitlines(True);lines[node.lineno-1:node.end_lineno]=[payload[name].strip()+'\n'];new=''.join(lines);compile(new,str(p),'exec');p.write_text(new)

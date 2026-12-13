from pathlib import Path
import sys, re
from discovery import project, _claude, run
from portal_providers import CLAUDE_EFFORT
CLAUDE_EFFORT.set('low')
p=project/'repository/local_m1/viewer.py'
s=p.read_text();style=s[s.index('_STYLE ='):s.index('def _text')]
r=run('lead','claude-fable-5-2',_claude,'UI QA verified the page scrollWidth 755 at a 390px viewport. Return ONLY a short CSS media query that prevents viewport overflow, wraps long values and allows table-internal scrolling if necessary while preserving desktop. Python template will add standard viewport meta and append your CSS exactly. No markdown.',style,'mobile-fix')
if r['status']!='returned':sys.exit(1)
css=r['result'].strip()
if css.startswith('```'):css=css.split('\n',1)[1].rsplit('```',1)[0].strip()
css=re.sub(r'/\*.*?\*/','',css,flags=re.S).strip()
if '<' in css or 'url(' in css or not css.startswith('@media'):sys.exit(2)
if '_MOBILE_STYLE' not in s:
 s=s.replace('def _text(value):', '_MOBILE_STYLE = '+repr(css)+'\n\n\ndef _text(value):').replace('f"<style>{_STYLE}</style>','f"<style>{_STYLE}{_MOBILE_STYLE}</style>').replace("'<meta http-equiv=", """'<meta name="viewport" content="width=device-width, initial-scale=1">'\n        '<meta http-equiv=""")
 p.write_text(s)

from discovery import project, run, _codex
import json
store=project/'runtime/discovery'
matrix=json.loads((store/'negative-case-matrix.json').read_text());actual=json.loads((store/'qa-complete-evidence.json').read_text())
items=[dict(test=r['test'].split('.')[-1],line=r['line'],sub=r['subcase'],kind=r.get('assertion',r['layer']),expected=r['expected_diagnostic'][:130],actual=r['actual_diagnostic'][:180],expected_exit=r['expected_exit'],actual_exit=r['actual_exit'],assertion=r['passed']) for r in matrix['cases']]
data=dict(revision=matrix['revision'],suite=matrix['tests'],suite_pass=matrix['passed'],note=matrix['note'],cases=items,
          t0_negative=actual['all_cases'][0]['negative_cases'],missing_ID=actual['missing_id_normal_entry'])
r=run('architect','gpt-6-astra',_codex,'Review the one outstanding condition in your previous independent verdict. Here is the SHA-linked complete negative-case execution matrix from an OS-isolated 77-test run on exactly the same pin. CLI rows include actual exit and stderr; API calls have no process exit and show actual exceptions or assertions. The assertion name defines the left/right operands for assertIn/NotIn. Give final PASS, PARTIAL or FAIL for local M1 only. Coordinator already signed the reviewed pin. Do not require a production action.',(store/'signed-qa-report.txt').read_text()+'\n'+json.dumps(data),'negative-matrix-review')
if r['status']=='returned':(store/'local-m1-final.txt').write_text(r['result']+'\n')

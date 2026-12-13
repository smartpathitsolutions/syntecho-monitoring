"""Request an exact-model architecture decision and independent technical review."""
from pathlib import Path
from discovery import project, run, _claude, _codex
docs=project/'repository/docs'
evidence=(docs/'discovery-inputs.md').read_text()+'\n'+(docs/'owner-architecture-requirements.md').read_text()
brief="""Owner requests architecture of an actual production-target replacement for Datadog, separate from the offline viewer. MANDATORY OWNER DECISION: use a NEW separate Grafana instance. Never reuse or change existing Grafana. New Grafana does not mean dedicated EC2 nor authorization to provision. Compare isolated instance hosting topologies, OTel Collector/Alloy or managed agents, Prometheus-compatible metrics including Prometheus/Mimir, Loki or managed log search, Alertmanager/Grafana Alerting, traces/Tempo when needed. Compare self-hosted and managed paths. Allocate ownership for AWS EC2, Lambda/Fargate, Twilio, Redis/Nginx/TLS, security, tenancy, cardinality, retention and budget. Include a phased parallel trial, parity by actual alert conditions and delivery/recovery, rollback, acceptance and decommission gate. Mark observed inventory, inferred risks, recommended choices and contra-indications separately. No invented usage or prices. Do not activate external systems. The user wants a clear recommendation on what foundation to build from and why."""
a=run('architect','gpt-6-astra',_codex,brief,evidence,'separate-grafana-adr')
if a['status']!='returned':raise SystemExit(1)
(docs/'platform-architecture-decision.md').write_text(a['result']+'\n')
b=run('lead','claude-fable-5-2',_claude,'Independently review the production-target ADR for implementation feasibility, operational complexity, Datadog parity, AWS/Twilio coverage, new-instance isolation and cost boundaries. Return APPROVED or CHANGES REQUIRED with specific corrections and an actionable foundation. Local design only.',brief+'\n'+evidence+'\n'+a['result'],'separate-grafana-adr')
if b['status']!='returned':raise SystemExit(1)
(docs/'platform-architecture-review.md').write_text(b['result']+'\n')
if 'CHANGES REQUIRED' in b['result'][:90].upper():
    a=run('architect','gpt-6-astra',_codex,'Amend the production-target ADR, addressing the lead review. Output the complete corrected ADR, without inventing measurements or access.',a['result']+'\n'+b['result']+'\n'+evidence,'separate-grafana-adr-revision')
    if a['status']!='returned':raise SystemExit(1)
    (docs/'platform-architecture-decision.md').write_text(a['result']+'\n')
    b=run('lead','claude-fable-5-2',_claude,'Independently assess this amended ADR. Start with APPROVED or CHANGES REQUIRED. Separate approval for local design from any production action.',b['result']+'\n'+a['result'],'separate-grafana-adr-revision')
    if b['status']!='returned':raise SystemExit(1)
    (docs/'platform-architecture-review.md').write_text(b['result']+'\n')
if b.get('status')=='returned' and 'APPROVED' in b['result'][:30].upper():
    file=docs/'platform-architecture-decision.md'
    file.write_text(file.read_text().replace('**Status:** Revised proposal; approval pending','**Status:** Approved as a local design baseline by the technical lead at '+b['completed_at']+'; trial choices remain gated'))

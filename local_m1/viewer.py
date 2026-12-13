"""Offline static HTML viewer and deterministic report for M1 (T8).

Reads a checked-in snapshot, validates it with the prior analysis functions
and writes a self-contained ``index.html`` plus ``report.json``. Standard
library only; no network, clock or environment access. Output depends only on
the snapshot bytes and the injected ``--as-of`` value.

Snapshot layout (read-only):
  evidence/manifest.json   name -> SHA-256 hex of each preserved evidence file
  evidence/<name>          supplied text, preserved byte-for-byte
  register.json            list of artifacts (id, version, sha256, label, ...)
  claims.json              list of claims (id, kind, references, status, ...)
  results.json             optional list of recorded test results (id, status, ...)

Observed facts (supplied observations, not inspected here):
  - All observed evidence is shown from the snapshot: preserved evidence text
    in full with its hash, register entries and evidence-linked claims.
  - Supplied observations are summaries, never raw exports.

Gaps:
  - The live-data gate is unmet and no expected inventory exists, so coverage
    stays ``unknown``.
  - E04 provenance must remain ``unknown`` (T1). A later supplied text stating
    an observer and method is displayed as preserved text but not reconciled.
  - The viewer displays recorded T0-T8 results; it does not execute them.
  - The snapshot field names above are this file's assumption; other fields
    are rendered generically.

Proposals:
  - Live-data gate thresholds and the local timebox are shown as proposals.

The viewer fails closed: any validation finding (tampered evidence, dangling
reference, reserved label, prohibited field, E04 provenance not ``unknown``)
is printed to stderr and nothing is written.
"""

import argparse
import html
import json
import os
import re
import sys
from urllib.parse import quote

try:
    from . import analysis
except ImportError:  # run as a script next to analysis.py
    import analysis

MANIFEST_NAME = "manifest.json"
HTML_NAME = "index.html"
JSON_NAME = "report.json"
TEST_IDS = tuple(f"T{number}" for number in range(9))
NOT_RECORDED = "not recorded"
NOT_RAW_EXPORT = "not a raw export"
PROVENANCE_LOCKED_ARTIFACT = "E04"

_AS_OF_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

# --------------------------------------------------------------------------
# Fixed M1 statements (from the approved specification and supplied text)
# --------------------------------------------------------------------------

GATE_STATUS = "unmet"
GATE_UNVERIFIED = (
    "organization identity",
    "accountable owner",
    "expected inventory",
    "workload boundaries",
    "reporting sources",
    "tag policy",
    "collection settings",
    "ingestion overlap",
    "usage, pricing and retention",
    "routing and recovery semantics",
    "cutover definition",
)

GAPS = (
    "The live-data gate is unmet; no M1 output establishes production "
    "coverage, costs, recovery, restoration or readiness.",
    "E04's observer, collection method and access sequence relative to E03 "
    "are unknown; its UI description is not a raw export.",
    "A later supplied text states an observer and method for the 16:56 UTC "
    "snapshot; it is displayed as preserved text and not reconciled with E04.",
    "E03 and E04 are separate observations; neither invalidates the other.",
    "The 11 hosts in a 15-minute window are not verified fleet coverage; "
    "there is no independent denominator.",
    "Active-agent, cloud-integration and host counts use different entities "
    "and windows and must not be used to infer missing hosts.",
    "Log volume, per-index retention, actual or projected charges, production "
    "trace count, instrumented-service coverage and end-to-end alert delivery "
    "are unverified.",
    "The absence of Datadog tooling or environment-variable names in the "
    "discovery session does not prove missing instrumentation.",
    "Present repository state and sensitive-evidence access controls are "
    "unverified.",
    "This viewer displays recorded T0-T8 results; it does not execute them.",
)

PROOF_LIMITS = (
    "SHA-256 establishes integrity relative to intake bytes, not authenticity "
    "or fidelity to the original Datadog source.",
    "Monitor states and definitions do not prove notification delivery.",
    "\"$50\" in a monitor name establishes neither spend nor enforcement.",
    "Offline simulations do not establish production coverage, costs, "
    "recovery, restoration or readiness.",
    "Scanning and a failed connection probe provide bounded assurance, not "
    "proof against arbitrary secrets or every possible network path.",
)

PROPOSALS = (
    "Later live-data gate: inventory, monitor state/routing, collection and "
    "retention observed within the 24 hours preceding as_of.",
    "Later live-data gate: usage/cost over seven complete UTC days ending no "
    "more than 48 hours before as_of, with pricing effective for that period.",
    "Later live-data gate: expected inventory independently verified within "
    "24 hours of observed inventory.",
    "The three-working-day local timebox is a proposal, not an estimate or "
    "commitment.",
    "No production changes, onboarding, active production tests or cutover.",
)

# --------------------------------------------------------------------------
# Snapshot loading and validation
# --------------------------------------------------------------------------


def _load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def load_snapshot(root):
    """Read the snapshot under ``root``; malformed input raises ``ValueError``."""
    evidence_dir = os.path.join(root, "evidence")
    manifest = _load_json(os.path.join(evidence_dir, MANIFEST_NAME))
    if not isinstance(manifest, dict):
        raise ValueError("evidence manifest must map names to SHA-256 digests")
    contents = {}
    for name in sorted(os.listdir(evidence_dir)):
        path = os.path.join(evidence_dir, name)
        if name != MANIFEST_NAME and os.path.isfile(path):
            with open(path, "rb") as handle:
                contents[name] = handle.read()
    results_path = os.path.join(root, "results.json")
    results = _load_json(results_path) if os.path.exists(results_path) else []
    if not isinstance(results, list) or not all(
        isinstance(result, dict) and isinstance(result.get("id"), str)
        for result in results
    ):
        raise ValueError("results must be a list of objects with a string id")
    return {
        "manifest": manifest,
        "contents": contents,
        "register": _load_json(os.path.join(root, "register.json")),
        "claims": _load_json(os.path.join(root, "claims.json")),
        "results": results,
    }


def validate_snapshot(snapshot):
    """Return all T1 findings for the snapshot; empty means it may be shown."""
    manifest, register = snapshot["manifest"], snapshot["register"]
    claims, results = snapshot["claims"], snapshot["results"]
    findings = analysis.verify_manifest(manifest, snapshot["contents"])
    findings += analysis.validate_register(register)
    findings += analysis.validate_claims(claims, register)
    for part in (register, claims, results):
        findings += analysis.find_prohibited_labels(part)
    for part in (claims, results):  # register fields: see validate_register
        findings += analysis.find_prohibited_fields(part)
    artifacts = [artifact for artifact in register if isinstance(artifact, dict)]
    digests = set(manifest.values())
    for artifact in artifacts:
        if artifact.get("sha256") not in digests:
            findings.append(
                {"code": "artifact-without-evidence", "artifact": artifact.get("id")}
            )
    locked = [a for a in artifacts if a.get("id") == PROVENANCE_LOCKED_ARTIFACT]
    if not locked:
        findings.append(
            {"code": "missing-artifact", "artifact": PROVENANCE_LOCKED_ARTIFACT}
        )
    for artifact in locked:
        findings += analysis.provenance_findings(artifact)
    return findings


# --------------------------------------------------------------------------
# Machine-readable report
# --------------------------------------------------------------------------


def _unknown_paths(obj, path):
    """Yield the path of every ``unknown`` or null value under ``obj``."""
    if isinstance(obj, dict):
        for key in sorted(obj, key=str):
            yield from _unknown_paths(obj[key], f"{path}.{key}")
    elif isinstance(obj, list):
        for index, item in enumerate(obj):
            yield from _unknown_paths(item, f"{path}[{index}]")
    elif obj is None or obj == analysis.UNKNOWN:
        yield path


def test_rows(results):
    """Recorded results in input order, then T0-T8 entries with no record."""
    recorded = {result["id"] for result in results}
    missing = [
        {"id": test_id, "status": NOT_RECORDED}
        for test_id in TEST_IDS
        if test_id not in recorded
    ]
    return list(results) + missing


def build_report(snapshot, as_of):
    """Assemble the report from a validated snapshot. No clock access."""
    manifest = snapshot["manifest"]
    artifacts = sorted(snapshot["register"], key=lambda a: (a["id"], a["version"]))
    claims = snapshot["claims"]
    unknowns = set()
    for artifact in artifacts:
        reference = analysis.format_reference(artifact["id"], artifact["version"])
        unknowns.update(_unknown_paths(artifact, reference))
    for claim in claims:
        unknowns.update(_unknown_paths(claim, claim["id"]))
    return {
        "as_of": as_of,
        "as_of_note": "Injected evaluation time; never an evidence timestamp.",
        "labels": sorted({artifact["label"] for artifact in artifacts}),
        "gate": {"status": GATE_STATUS, "unverified": list(GATE_UNVERIFIED)},
        # No expected inventory exists in M1, so coverage cannot be computed.
        "coverage": analysis.coverage_gaps(None, None),
        "evidence": [
            {
                "name": name,
                "sha256": manifest[name],
                "bytes": len(snapshot["contents"][name]),
            }
            for name in sorted(manifest)
        ],
        "artifacts": [
            {
                "reference": analysis.format_reference(a["id"], a["version"]),
                "evidence": sorted(n for n in manifest if manifest[n] == a["sha256"]),
                "record": a,
            }
            for a in artifacts
        ],
        "claims": {
            kind: [claim for claim in claims if claim.get("kind") == kind]
            for kind in sorted(analysis.CLAIM_KINDS)
        },
        "gaps": list(GAPS),
        "proof_limits": list(PROOF_LIMITS),
        "proposals": list(PROPOSALS),
        "unknowns": sorted(unknowns),
        "validation": {"findings": []},
        "tests": test_rows(snapshot["results"]),
    }


def render_json(report):
    """Deterministic JSON bytes: sorted keys, fixed indent, trailing newline."""
    text = json.dumps(report, sort_keys=True, indent=2, ensure_ascii=True)
    return (text + "\n").encode("utf-8")


# --------------------------------------------------------------------------
# HTML rendering - every value passes through _esc
# --------------------------------------------------------------------------

_STYLE = (
    "body{font-family:sans-serif;margin:2em;max-width:70em}"
    "table{border-collapse:collapse;margin:.5em 0}"
    "th,td{border:1px solid #999;padding:.3em .6em;text-align:left;"
    "vertical-align:top}"
    "pre{background:#f4f4f4;padding:1em;white-space:pre-wrap}"
    "code{word-break:break-all}"
    ".banner{border:2px solid #a00;padding:.6em;font-weight:bold}"
)


_MOBILE_STYLE = '@media (max-width:600px){\nbody{margin:1em;max-width:100%;overflow-wrap:anywhere}\ntable{display:block;max-width:100%;overflow-x:auto}\nth,td{overflow-wrap:anywhere;word-break:break-word}\npre{max-width:100%;overflow-x:auto}\n}'


def _text(value):
    """Display text for a JSON value; null and empty display ``unknown``."""
    if value is None or isinstance(value, str):
        return analysis.display_timestamp(value)
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _esc(value):
    return html.escape(_text(value), quote=True)


def _items(values):
    if not values:
        return "<p>None recorded.</p>"
    return "<ul>" + "".join(f"<li>{_esc(value)}</li>" for value in values) + "</ul>"


def _table(rows, headers=None):
    """Table from rows of already-escaped cells."""
    head = ""
    if headers:
        head = "<tr>" + "".join(f"<th>{_esc(h)}</th>" for h in headers) + "</tr>"
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows
    )
    return f"<table>{head}{body}</table>"


def _anchor(reference):
    return _esc("artifact-" + reference.replace("@", "-"))


def _claims_html(claims):
    if not claims:
        return "<p>None recorded.</p>"
    parts = []
    for claim in claims:
        references = ", ".join(
            f'<a href="#{_anchor(reference)}">{_esc(reference)}</a>'
            for reference in claim.get("references", [])
        )
        rows = [
            (_esc(key), _esc(claim[key]))
            for key in sorted(claim)
            if key not in ("id", "references")
        ]
        rows.append((_esc("references"), references or _esc("none")))
        parts.append(f"<h4>{_esc(claim['id'])}</h4>{_table(rows)}")
    return "".join(parts)


def _artifacts_html(entries, evidence_index):
    parts = []
    for entry in entries:
        record = entry["record"]
        heading = f"{entry['reference']} ({record['label']})"
        banner = ""
        if record["label"] == "supplied-observation":
            banner = f'<p class="banner">{_esc(NOT_RAW_EXPORT.capitalize())}</p>'
        rows = [(_esc(key), _esc(record[key])) for key in sorted(record)]
        links = ", ".join(
            f'<a href="#evidence-{evidence_index[name]}">{_esc(name)}</a>'
            for name in entry["evidence"]
        )
        rows.append((_esc("preserved evidence"), links))
        parts.append(
            f'<h4 id="{_anchor(entry["reference"])}">{_esc(heading)}</h4>'
            f"{banner}{_table(rows)}"
        )
    return "".join(parts)


def _evidence_html(evidence, contents, hrefs, evidence_index):
    parts = []
    for item in evidence:
        name = item["name"]
        excerpt = contents[name].decode("utf-8", errors="replace")
        parts.append(
            f'<h4 id="evidence-{evidence_index[name]}">{_esc(name)}</h4>'
            f"<p>SHA-256: <code>{_esc(item['sha256'])}</code> "
            f"({_esc(item['bytes'])} bytes) - "
            f'<a href="{_esc(hrefs[name])}">preserved file</a></p>'
            f"<pre>{_esc(excerpt)}</pre>"
        )
    return "".join(parts) or "<p>None recorded.</p>"


def _tests_html(tests):
    rows = []
    for test in tests:
        details = {k: v for k, v in test.items() if k not in ("id", "status")}
        rows.append(
            (
                _esc(test["id"]),
                _esc(test.get("status")),
                _esc(details) if details else "",
            )
        )
    return _table(rows, headers=("Test", "Status", "Recorded details"))


def render_html(report, contents, hrefs):
    """Self-contained page: inline style only, no scripts or remote assets."""
    evidence_index = {
        item["name"]: number for number, item in enumerate(report["evidence"], 1)
    }
    claims = report["claims"]
    summary = _table(
        [
            (_esc("Evaluation time (as_of)"), _esc(report["as_of"])),
            (_esc("as_of note"), _esc(report["as_of_note"])),
            (_esc("Live-data gate"), _esc(report["gate"]["status"])),
            (_esc("Coverage"), _esc(report["coverage"]["status"])),
            (_esc("Evidence labels in use"), _esc(", ".join(report["labels"]))),
            (
                _esc("Labels reserved for later qualifying evidence"),
                _esc("none present (validated)"),
            ),
            (_esc("Snapshot validation findings"), _esc("0")),
        ]
    )
    body = (
        "<h1>M1 offline evidence and validation viewer</h1>"
        f'<p class="banner">Supplied observation summaries - {_esc(NOT_RAW_EXPORT)}. '
        "Fixtures and simulated outputs are synthetic. "
        "No production changes.</p>"
        f"{summary}"
        "<h2>1. Observed facts</h2>"
        "<p>Supplied observations, not inspections performed by this viewer.</p>"
        f"<h3>Observations</h3>{_claims_html(claims['observation'])}"
        "<h3>Evidence register</h3>"
        f"{_artifacts_html(report['artifacts'], evidence_index)}"
        "<h3>Preserved evidence</h3>"
        f"{_evidence_html(report['evidence'], contents, hrefs, evidence_index)}"
        "<h2>2. Interpretations</h2>"
        f"{_claims_html(claims['interpretation'])}"
        "<h2>3. Gaps and limitations</h2>"
        f"<h3>Live-data gate: {_esc(report['gate']['status'])}</h3>"
        f"<p>Unverified:</p>{_items(report['gate']['unverified'])}"
        f"<h3>Gaps</h3>{_items(report['gaps'])}"
        f"<h3>Proof limits</h3>{_items(report['proof_limits'])}"
        f"<h3>Unknowns in register and claims</h3>{_items(report['unknowns'])}"
        "<h2>4. Proposals</h2>"
        f"{_claims_html(claims['proposal'])}{_items(report['proposals'])}"
        "<h2>5. Test results (T0-T8)</h2>"
        "<p>Recorded results only; this viewer does not execute tests.</p>"
        f"{_tests_html(report['tests'])}"
    )
    page = (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" '
        "content=\"default-src 'none'; style-src 'unsafe-inline'\">"
        "<title>M1 offline evidence and validation viewer</title>"
        f"<style>{_STYLE}{_MOBILE_STYLE}</style></head><body>{body}</body></html>\n"
    )
    return page.encode("utf-8")


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def _as_of(value):
    if not _AS_OF_RE.match(value):
        raise argparse.ArgumentTypeError(
            f"--as-of must look like 2026-11-11T17:00:00Z: {value!r}"
        )
    return value


def _write(path, data):
    with open(path, "wb") as handle:
        handle.write(data)


def main(argv=None):
    """Exit 0 when both outputs are written, 1 on findings, 2 on bad input."""
    parser = argparse.ArgumentParser(
        description="Build the offline M1 HTML viewer and JSON report."
    )
    parser.add_argument("--snapshot", default=".", help="snapshot directory")
    parser.add_argument(
        "--as-of",
        required=True,
        type=_as_of,
        help="injected evaluation time (UTC); never read from the clock",
    )
    parser.add_argument("--output", help="output directory (default: SNAPSHOT/report)")
    args = parser.parse_args(argv)
    output = args.output or os.path.join(args.snapshot, "report")

    try:
        snapshot = load_snapshot(args.snapshot)
        findings = validate_snapshot(snapshot)
    except (OSError, ValueError) as error:
        print(f"viewer: {error}", file=sys.stderr)
        return 2
    if findings:
        for finding in findings:
            print(json.dumps(finding, sort_keys=True), file=sys.stderr)
        print("viewer: snapshot rejected; nothing written", file=sys.stderr)
        return 1

    report = build_report(snapshot, args.as_of)
    evidence_dir = os.path.join(args.snapshot, "evidence")
    hrefs = {
        name: quote(
            os.path.relpath(os.path.join(evidence_dir, name), output).replace(
                os.sep, "/"
            )
        )
        for name in snapshot["manifest"]
    }
    os.makedirs(output, exist_ok=True)
    _write(os.path.join(output, HTML_NAME), render_html(report, snapshot["contents"], hrefs))
    _write(os.path.join(output, JSON_NAME), render_json(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())

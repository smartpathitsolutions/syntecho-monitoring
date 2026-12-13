"""Offline verification runner for M1: T0 isolation, test launch, determinism.

Standard library only. Re-executes itself under macOS ``sandbox-exec`` with a
deny-all network profile, then inside that boundary probes it, scans the tree,
runs the ``test_m1`` suites, recomputes evidence hashes and builds the viewer.
The whole sandboxed run happens twice and the outputs are compared by SHA-256.

    python3 verify.py --offline --as-of 2026-11-11T17:00:00Z

Exit 0 only when both runs pass and are byte-identical; 1 on a failed check;
2 when the boundary cannot be enforced or input is unusable (blocks acceptance).

Output layout (``--output``, default ``SNAPSHOT/verify-out``, must be empty):
  run-1/, run-2/      staged evidence copy, results.json, report/ (HTML, JSON)
  run-1.log, run-2.log  command, exit code, complete output, Python and OS;
                        may contain durations, so kept out of the JSON outputs
  verification.json   boundary configuration, run exit codes, hash comparisons

Observed facts:
  - None. This file was not executed for this response; it records what it
    observes at run time and reads only the local snapshot.

Gaps:
  - ``sandbox_check`` and the Seatbelt profile language are undocumented macOS
    interfaces and ``sandbox-exec`` is deprecated; if either is unavailable
    the run is blocked rather than passed.
  - No name lookup is attempted, so that no query is emitted if the boundary
    were inactive; DNS denial is evidenced by payload-free connects to UDP
    port 53 and to the resolver's Unix socket.
  - The scan is pattern based: bounded assurance, not proof against arbitrary
    secrets or every network path.
  - T1-T8 negative cases are recorded per suite (exit code), not per case.
    T7 covers a synthetic plan only; the real draft and tabletop record stay
    with the coordinator.
  - The T8 row shown in the viewer is the suite result; the cross-run hash
    comparison of this execution is in ``verification.json``.
  - The ``python3 -m monitoring_local verify`` entry point is not provided
    here. Clean-checkout, pinned-commit QA and viewer review remain with Astra.

Proposals:
  - Probe destination 192.0.2.1 (RFC 5737 documentation range), the scan
    rules and the output layout are this file's choices, open to review.
"""

import argparse
import ctypes
import hashlib
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile

import errno as errno_names

THIS_FILE = os.path.abspath(__file__)
SOURCE_DIR = os.path.dirname(THIS_FILE)
PASS, FAIL = "pass", "fail"
SUITE_TIMEOUT = 300

_AS_OF_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

# --------------------------------------------------------------------------
# T0 - boundary and probes
# --------------------------------------------------------------------------

SANDBOX_EXEC = "/usr/bin/sandbox-exec"
SANDBOX_PROFILE = "(version 1)(allow default)(deny network*)"
SANDBOX_MECHANISM = "macOS sandbox-exec (Seatbelt), inherited by descendants"
PROBE_DESTINATION = ("192.0.2.1", 9)  # fixed, numeric, non-loopback
PROBE_TIMEOUT = 2.0
RESOLVER_SOCKET = "/var/run/mDNSResponder"
CONTROL_LABEL = "127.0.0.1:<control-port>"


def _connect(family, kind, address):
    """Attempt one connection with no payload; return the observed outcome."""
    destination = address if isinstance(address, str) else f"{address[0]}:{address[1]}"
    outcome = {"destination": destination, "connected": False, "errno": None, "error": None}
    try:
        with socket.socket(family, kind) as sock:
            sock.settimeout(PROBE_TIMEOUT)
            sock.connect(address)
        outcome["connected"] = True
    except OSError as error:
        outcome["errno"] = errno_names.errorcode.get(error.errno)
        outcome["error"] = f"{type(error).__name__}: {error}"
    return outcome


def sandbox_check():
    """1 when the kernel reports this process sandboxed, 0 if not, None if unavailable."""
    try:
        check = ctypes.CDLL("/usr/lib/libSystem.B.dylib").sandbox_check
    except (AttributeError, OSError):
        return None
    check.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
    check.restype = ctypes.c_int
    return check(os.getpid(), None, 0)


def boundary_state(control_port):
    """Active-state evidence for this process: kernel status and denied connects.

    The loopback target is a listener held open by the launcher, which
    connected to it successfully from outside the boundary.
    """
    loopback = _connect(socket.AF_INET, socket.SOCK_STREAM, ("127.0.0.1", control_port))
    loopback["destination"] = CONTROL_LABEL  # the port is ephemeral; see run log
    return {
        "sandbox_check": sandbox_check(),
        "probes": {
            "tcp_loopback": loopback,
            "udp_dns_port": _connect(
                socket.AF_INET, socket.SOCK_DGRAM, (PROBE_DESTINATION[0], 53)
            ),
            "resolver_unix_socket": _connect(
                socket.AF_UNIX, socket.SOCK_STREAM, RESOLVER_SOCKET
            ),
        },
    }


def boundary_active(state):
    """True only when sandboxed and every boundary probe was denied by policy."""
    probes = state.get("probes") or {}
    return (
        state.get("sandbox_check") == 1
        and bool(probes)
        and all(probe.get("errno") == "EPERM" for probe in probes.values())
    )


def descendant_state(control_port):
    """Run the same boundary checks in a child process."""
    command = [sys.executable, THIS_FILE, "--stage", "probe",
               "--control-port", str(control_port)]
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, timeout=SUITE_TIMEOUT
        )
        return json.loads(completed.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {"sandbox_check": None, "probes": {}}


def datadog_environment_names():
    """Names only, never values."""
    return sorted(
        name for name in os.environ if name.upper().startswith(("DD_", "DATADOG"))
    )


# --------------------------------------------------------------------------
# T0 - scan (findings name rule, path and line; never the matched text)
# --------------------------------------------------------------------------

SCAN_RULES = tuple(
    (category, rule, re.compile(pattern))
    for category, rule, pattern in (
        ("secret", "datadog-key-assignment",
         r"(?i)(?:api|app(?:lication)?)[_-]?key[\"']?\s*[:=]\s*[\"']?[0-9a-f]{32,40}\b"),
        ("secret", "aws-access-key-id", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
        ("secret", "private-key-block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
        ("write-capable-api-call", "datadog-api-host",
         r"(?i)\bapi\.(?:[a-z0-9-]+\.)?datadoghq\."),
        ("write-capable-api-call", "datadog-client",
         r"datadog[_-]api[_-]client|^\s*(?:import|from)\s+datadog\b"),
        ("write-capable-api-call", "http-client-call",
         r"requests\.(?:post|put|patch|delete)\s*\(|urlopen\s*\(|HTTPS?Connection\s*\("
         r"|curl\s[^\n]*-X\s*(?:POST|PUT|PATCH|DELETE)"),
    )
)
SCAN_SKIP_DIRS = frozenset({".git", "__pycache__"})
HOOK_DIRS = frozenset({".github", ".circleci"})
HOOK_FILES = frozenset(
    {"Dockerfile", "Procfile", "Jenkinsfile", ".gitlab-ci.yml", "serverless.yml", "deploy.sh"}
)


def _scan_finding(category, rule, path, line):
    return {"category": category, "rule": rule, "path": path, "line": line}


def scan_tree(root, skip=()):
    """Scan regular files under ``root``; return ``(files_scanned, findings)``."""
    root = os.path.abspath(root)
    skip = {os.path.abspath(path) for path in skip}
    scanned, findings = 0, []
    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(
            name for name in dirs
            if name not in SCAN_SKIP_DIRS and os.path.join(current, name) not in skip
        )
        for name in sorted(files):
            path = os.path.join(current, name)
            if os.path.islink(path) or not os.path.isfile(path):
                continue
            relative = os.path.relpath(path, root).replace(os.sep, "/")
            if (name in HOOK_FILES or name.endswith(".tf")
                    or HOOK_DIRS.intersection(relative.split("/"))):
                findings.append(_scan_finding("deployment-hook", "deployment-file", relative, 0))
            with open(path, "rb") as handle:
                text = handle.read().decode("utf-8", errors="replace")
            scanned += 1
            for number, line in enumerate(text.splitlines(), 1):
                for category, rule, pattern in SCAN_RULES:
                    if pattern.search(line):
                        findings.append(_scan_finding(category, rule, relative, number))
    hooks = os.path.join(root, ".git", "hooks")
    if os.path.isdir(hooks):
        for name in sorted(os.listdir(hooks)):
            if not name.endswith(".sample"):
                findings.append(
                    _scan_finding("deployment-hook", "git-hook", f".git/hooks/{name}", 0)
                )
    return scanned, findings


def run_scan_stage(root):
    """Scan CLI: print one JSON finding per line; exit 1 on any finding."""
    _scanned, findings = scan_tree(root)
    for finding in findings:
        print(json.dumps(finding, sort_keys=True))
    return 1 if findings else 0


def fake_token_case():
    """Negative case: a generated fake token must make the scan exit non-zero."""
    token = hashlib.sha256(b"synthetic fake-token fixture").hexdigest()[:32]
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "fixture.env"), "w", encoding="utf-8") as handle:
            handle.write(f"DD_API_KEY={token}\n")
        completed = subprocess.run(
            [sys.executable, THIS_FILE, "--stage", "scan", "--scan-root", tmp],
            capture_output=True, text=True, timeout=SUITE_TIMEOUT,
        )
    diagnostic = completed.stdout.strip()
    return {
        "case": "temporary generated fake-token fixture (synthetic)",
        "expected": "scan exits non-zero naming datadog-key-assignment",
        "exit_code": completed.returncode,
        "diagnostic": diagnostic,
        "passed": completed.returncode == 1 and "datadog-key-assignment" in diagnostic,
    }


def isolation_record(args):
    """Assemble the T0 result inside the boundary."""
    own = boundary_state(args.control_port)
    descendant = descendant_state(args.control_port)
    probe = _connect(socket.AF_INET, socket.SOCK_STREAM, PROBE_DESTINATION)
    names = datadog_environment_names()
    roots = [SOURCE_DIR]
    if os.path.commonpath([SOURCE_DIR, args.snapshot]) != SOURCE_DIR:
        roots.append(args.snapshot)
    scanned, findings = 0, []
    for root in roots:
        count, found = scan_tree(root, skip=[args.output])
        scanned += count
        findings += found
    negative = fake_token_case()
    active = boundary_active(own) and boundary_active(descendant)
    passed = (
        active and not probe["connected"] and not names and not findings
        and negative["passed"]
    )
    return {
        "id": "T0",
        "status": PASS if passed else FAIL,
        "boundary": {
            "mechanism": SANDBOX_MECHANISM,
            "command": [SANDBOX_EXEC, "-p", SANDBOX_PROFILE],
            "active": active,
            "loopback_control_outside_boundary": "connected (performed by launcher)",
            "process": own,
            "descendant": descendant,
        },
        "probe": dict(probe, timeout_seconds=PROBE_TIMEOUT, payload="none",
                      expected="connection fails"),
        "environment_names": names,
        "scan": {"exit_code": 1 if findings else 0, "files_scanned": scanned,
                 "findings": findings},
        "negative_cases": [negative],
        "limitations": [
            "The failed probe alone is not evidence of blocking; see boundary.",
            "Scanning and probes give bounded assurance, not proof against "
            "arbitrary secrets or every possible network path.",
            "Absent environment-variable names do not prove missing instrumentation.",
        ],
    }


# --------------------------------------------------------------------------
# T1-T8 - suites and evidence hashes
# --------------------------------------------------------------------------

SUITES = (
    ("T1", "T1EvidenceTests"),
    ("T2", "T2InventoryTests"),
    ("T3", "T3TagTests"),
    ("T4", "T4LogTests"),
    ("T5", "T5CostTests"),
    ("T6", "T6MonitorTests"),
    ("T7", "T7PlanTests"),
    ("T8", "T8ViewerTests"),
)
SUITE_LIMITATIONS = {
    "T7": ["Structural checks over a synthetic plan only; the real draft and "
           "the actual tabletop record are not validated here."],
    "T8": ["Suite result only; the cross-run hash comparison of this "
           "execution is recorded in verification.json."],
}


def run_suite(test_id, class_name):
    """Run one ``test_m1`` class as a child process; output goes to the run log.

    Observed: QA found results without individual diagnostics and exit codes.
    Gap: ``test_m1`` was not in the supplied evidence, so the exit code of a
    validator rejected inside a negative case is not captured here, and failure
    messages that embed temporary paths can differ between runs; this function
    has not been executed.
    Proposal: the class runs once as before (now ``-v``) for the original keys,
    then each case named in that output runs as its own child so its name,
    return code and diagnostic are recorded as observed, in sorted order.
    Diagnostics come from unittest's stderr without tracebacks or the
    ``Ran N tests in ...s`` line, so no duration reaches the record; the full
    output stays in the run log only.
    """
    suite = f"test_m1.{class_name}"
    noise = re.compile(r"Ran \d+ tests? in |Traceback |[=-]{10,}$|[.EFsxu]+$"
                       r"|\w+ \([\w.]+\)$|.* \.\.\. ok$")

    def execute(label, target, *flags):
        command = [sys.executable, "-m", "unittest", *flags, target]
        try:
            completed = subprocess.run(
                command, cwd=SOURCE_DIR, capture_output=True, text=True, timeout=SUITE_TIMEOUT
            )
            code, output = completed.returncode, completed.stdout + completed.stderr
            errors = completed.stderr
        except subprocess.TimeoutExpired:
            code, output = None, f"timed out after {SUITE_TIMEOUT}s\n"
            errors = output
        print(f"--- {label}: {' '.join(command)} (exit {code})\n{output}", flush=True)
        kept = [line for line in errors.splitlines()
                if line and not line[0].isspace() and not noise.match(line)]
        return code, output, errors, "\n".join(kept)

    code, output, errors, diagnostic = execute(test_id, suite, "-v")
    ran = re.search(r"^Ran (\d+) tests?", output, re.MULTILINE)
    tests_run = int(ran.group(1)) if ran else 0
    names = sorted(set(re.findall(
        rf"^(\w+) \({re.escape(suite)}(?:\.\1)?\)", errors, re.MULTILINE
    )))
    cases = []
    for name in names:
        case_code, _, _, case_diagnostic = execute(f"{test_id}/{name}", f"{suite}.{name}")
        cases.append({
            "name": name,
            "status": PASS if case_code == 0 else FAIL,
            "exit_code": case_code,
            "diagnostic": case_diagnostic,
        })
    passed = (code == 0 and tests_run > 0 and len(cases) == tests_run
              and all(case["exit_code"] == 0 for case in cases))
    record = {
        "id": test_id,
        "status": PASS if passed else FAIL,
        "suite": suite,
        "exit_code": code,
        "tests_run": tests_run,
        "diagnostic": diagnostic,
        "cases": cases,
    }
    if test_id in SUITE_LIMITATIONS:
        record["limitations"] = SUITE_LIMITATIONS[test_id]
    return record


def _sha256_file(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def recompute_manifest(evidence_dir):
    """Recompute every evidence hash with hashlib alone, independent of analysis.

    Integrity relative to intake bytes only; not authenticity.
    """
    with open(os.path.join(evidence_dir, "manifest.json"), encoding="utf-8") as handle:
        manifest = json.load(handle)
    if not isinstance(manifest, dict):
        raise ValueError("evidence manifest must map names to SHA-256 digests")
    present = {
        name for name in os.listdir(evidence_dir)
        if name != "manifest.json" and os.path.isfile(os.path.join(evidence_dir, name))
    }
    rows = []
    for name in sorted(set(manifest) | present):
        actual = _sha256_file(os.path.join(evidence_dir, name)) if name in present else None
        expected = manifest.get(name)
        rows.append({"name": name, "expected": expected, "actual": actual,
                     "match": actual is not None and actual == expected})
    return rows


def _json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode()


def _write(path, data):
    with open(path, "wb") as handle:
        handle.write(data)


# --------------------------------------------------------------------------
# Stages
# --------------------------------------------------------------------------


def run_inner(args):
    """One complete run inside the boundary, writing only under ``--run-dir``."""
    isolation = isolation_record(args)
    print(json.dumps(isolation, sort_keys=True, indent=2), flush=True)
    if not isolation["boundary"]["active"]:
        print("verify: network boundary not shown active; tests not started",
              file=sys.stderr)
        return 2
    try:
        hashes = recompute_manifest(os.path.join(args.snapshot, "evidence"))
        os.makedirs(args.run_dir)
        shutil.copytree(os.path.join(args.snapshot, "evidence"),
                        os.path.join(args.run_dir, "evidence"))
        for name in ("register.json", "claims.json"):
            shutil.copyfile(os.path.join(args.snapshot, name),
                            os.path.join(args.run_dir, name))
    except (OSError, ValueError) as error:
        print(f"verify: {error}", file=sys.stderr)
        return 2
    results = [isolation] + [run_suite(test_id, name) for test_id, name in SUITES]
    evidence = results[1]
    evidence["manifest_recomputation"] = hashes
    if not hashes or not all(row["match"] for row in hashes):
        evidence["status"] = FAIL
    _write(os.path.join(args.run_dir, "results.json"), _json_bytes(results))

    import viewer  # deferred: only the sandboxed stage loads project modules
    viewer_exit = viewer.main(["--snapshot", args.run_dir, "--as-of", args.as_of])
    print(f"--- viewer exit {viewer_exit}", flush=True)
    passed = viewer_exit == 0 and all(result["status"] == PASS for result in results)
    return 0 if passed else 1


def _output_hashes(run_dir):
    """SHA-256 of the HTML and every JSON file under ``run_dir``."""
    hashes = {}
    for current, _dirs, files in os.walk(run_dir):
        for name in files:
            if name.endswith((".html", ".json")):
                path = os.path.join(current, name)
                hashes[os.path.relpath(path, run_dir).replace(os.sep, "/")] = _sha256_file(path)
    return hashes


def compare_runs(first_dir, second_dir):
    first, second = _output_hashes(first_dir), _output_hashes(second_dir)
    return [
        {"path": path, "run_1": first.get(path), "run_2": second.get(path),
         "match": path in first and first.get(path) == second.get(path)}
        for path in sorted(set(first) | set(second))
    ]


def _blocked(reason):
    print(f"verify: blocked - {reason}", file=sys.stderr)
    return 2


def run_outer(args):
    """Launch two sandboxed runs, compare their outputs and record the result."""
    if sys.platform != "darwin" or not os.access(SANDBOX_EXEC, os.X_OK):
        return _blocked(f"{SANDBOX_EXEC} is unavailable; the boundary cannot be enforced")
    if os.path.exists(args.output) and (
        not os.path.isdir(args.output) or os.listdir(args.output)
    ):
        return _blocked(f"output must be absent or empty: {args.output}")
    os.makedirs(args.output, exist_ok=True)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        # Local-only control: reachable here, so a denial inside the boundary
        # is attributable to the boundary. The listener stays open for both runs.
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        control = _connect(socket.AF_INET, socket.SOCK_STREAM, ("127.0.0.1", port))
        if not control["connected"]:
            return _blocked(f"loopback control failed outside the boundary: {control['error']}")
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        runs, run_dirs = [], []
        for number in (1, 2):
            run_dir = os.path.join(args.output, f"run-{number}")
            command = [
                SANDBOX_EXEC, "-p", SANDBOX_PROFILE, sys.executable, THIS_FILE,
                "--offline", "--as-of", args.as_of, "--snapshot", args.snapshot,
                "--output", args.output, "--stage", "inner", "--run-dir", run_dir,
                "--control-port", str(port),
            ]
            completed = subprocess.run(
                command, capture_output=True, text=True, env=environment
            )
            log = (
                f"command: {json.dumps(command)}\nexit code: {completed.returncode}\n"
                f"python: {sys.version}\nos: {platform.platform()}\n"
                f"launcher sandbox_check: {sandbox_check()}\ncontrol port: {port}\n"
                f"--- stdout\n{completed.stdout}--- stderr\n{completed.stderr}"
            )
            _write(os.path.join(args.output, f"run-{number}.log"), log.encode("utf-8"))
            runs.append({"run": number, "exit_code": completed.returncode})
            run_dirs.append(run_dir)

    comparisons = compare_runs(*run_dirs)
    produced = {row["path"] for row in comparisons}
    deterministic = (
        {"report/index.html", "report/report.json", "results.json"} <= produced
        and all(row["match"] for row in comparisons)
    )
    exit_codes = [run["exit_code"] for run in runs]
    if 2 in exit_codes:
        code = 2
    else:
        code = 0 if exit_codes == [0, 0] and deterministic else 1
    record = {
        "as_of": args.as_of,
        "as_of_note": "Injected evaluation time; never an evidence timestamp.",
        "status": {0: PASS, 1: FAIL, 2: "blocked"}[code],
        "boundary": {
            "mechanism": SANDBOX_MECHANISM,
            "command": [SANDBOX_EXEC, "-p", SANDBOX_PROFILE],
            "loopback_control_outside_boundary": "connected",
            "active_state_evidence": "run-N/results.json, T0.boundary",
        },
        "runs": runs,
        "deterministic": deterministic,
        "comparisons": comparisons,
        "limitations": [
            "SHA-256 establishes integrity relative to intake bytes, not "
            "authenticity or fidelity to the original source.",
            "Offline results do not establish production coverage, costs, "
            "recovery, restoration or readiness.",
            "Run logs hold complete output, Python version and OS; QA and "
            "review timing are recorded separately by the people involved.",
        ],
    }
    _write(os.path.join(args.output, "verification.json"), _json_bytes(record))
    print(f"verify: {record['status']} (runs {exit_codes}, "
          f"byte-identical outputs: {deterministic}) -> {args.output}")
    return code


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run M1 offline verification under a deny-all network boundary."
    )
    parser.add_argument("--offline", action="store_true", help="required; no other mode exists")
    parser.add_argument("--as-of", help="injected evaluation time (UTC); never read from the clock")
    parser.add_argument("--snapshot", default=".", help="snapshot directory (read-only)")
    parser.add_argument("--output", help="empty output directory (default: SNAPSHOT/verify-out)")
    # Internal: stages this file starts for itself.
    parser.add_argument("--stage", choices=("outer", "inner", "probe", "scan"),
                        default="outer", help=argparse.SUPPRESS)
    parser.add_argument("--run-dir", help=argparse.SUPPRESS)
    parser.add_argument("--control-port", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--scan-root", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.stage == "scan":
        if not args.scan_root:
            parser.error("--scan-root is required")
        return run_scan_stage(args.scan_root)
    if args.control_port is None and args.stage != "outer":
        parser.error("--control-port is required")
    if args.stage == "probe":
        print(json.dumps(boundary_state(args.control_port), sort_keys=True))
        return 0

    if not args.offline:
        parser.error("--offline is required")
    if not args.as_of or not _AS_OF_RE.match(args.as_of):
        parser.error("--as-of must look like 2026-11-11T17:00:00Z")
    args.snapshot = os.path.abspath(args.snapshot)
    args.output = os.path.abspath(args.output or os.path.join(args.snapshot, "verify-out"))
    if args.stage == "inner":
        if not args.run_dir:
            parser.error("--run-dir is required")
        return run_inner(args)
    return run_outer(args)


if __name__ == "__main__":
    sys.exit(main())

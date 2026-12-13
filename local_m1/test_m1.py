"""Offline unittest coverage of M1 acceptance tests T1-T8.

Standard library only; no credentials, network, clock or environment access.
Every file is written under a temporary directory. Run next to the prior
modules with ``python3 -m unittest test_m1``.

Observed facts (supplied observations, not inspected here):
  - E01, E03 and E04 fixtures are verbatim excerpts of the supplied text; the
    E04 counts and the 2026-11-11 16:56 UTC observation time come from it.
  - Expected values for T2-T6 are those stated in the M1 specification.

Gaps:
  - This file was not executed for this response.
  - T0 (isolation) needs an externally enforced boundary and is not covered.
  - No prior module implements T7. The T7 checks are test-local, run over a
    synthetic plan, and do not validate the real draft or tabletop record; a
    test cannot establish that attendees or times are actual.
  - The ``python3 -m monitoring_local verify --offline`` entry point is not
    among the prior modules; T8 exercises ``viewer.main``. Clean-checkout,
    pinned-commit QA and viewer review remain with Astra.
  - The real ``evidence/``, ``register.json`` and ``claims.json`` are not read.
  - A later supplied text states an observer and method for the 16:56 UTC
    snapshot; the fixture keeps E04 provenance ``unknown`` as T1 requires and
    does not reconcile it.
  - ``analysis.validate_register`` accepts an artifact without an ``id`` (it
    formats as ``None@1``); not asserted here, returned to the author.

Proposals (synthetic only):
  - Inventory, tag, log, cost, monitor and plan fixtures are synthetic, as are
    the claim field names used to carry the E04 counts.
"""

import contextlib
import hashlib
import html
import inspect
import io
import json
import os
import re
import tempfile
import unittest

try:
    from . import analysis, viewer
except ImportError:  # run as a script next to analysis.py and viewer.py
    import analysis
    import viewer

AS_OF = "2026-11-11T17:00:00Z"
E04_OBSERVED_AT = "2026-11-11T16:56Z"

# --------------------------------------------------------------------------
# Fixtures - verbatim excerpts of supplied text, not raw exports
# --------------------------------------------------------------------------

E01_TEXT = b"The historical task is in backlog with no subtasks.\n"
E03_TEXT = (
    b"Chrome verification on November 11, 2026: opening the supplied US5 "
    b"monitors URL in the work profile redirected to the Datadog login screen.\n"
)
E04_TEXT = (
    b"Authenticated Datadog US5 UI observations at 2026-11-11 16:56 UTC\n\n"
    b"The unfiltered monitor list showed 21 published monitors: 15 OK, 2 Alert, "
    b"4 No Data, 0 Warn. Twelve were muted and nine unmuted. All 21 had no "
    b"defined priority. Types: ten log, six metric, four integration, one "
    b"forecast. Seven have the host monitor-pack tag, twelve the Twilio dialer "
    b"service tag. The two in Alert were host disk usage (unmuted) and "
    b"production voicemail path (indefinitely muted). The four No Data monitors "
    b"were fleet log budget guidance ($50 in the name), Redis high memory and "
    b"production/staging Lambda errors. The budget name does not establish "
    b"spend or enforce a limit. The infrastructure Hosts list showed 11 hosts "
    b"in the 15-minute window. Full fleet coverage requires an independent "
    b"denominator.\n"
)

E04_COUNTS = {
    "monitors_total": 21,
    "state_ok": 15,
    "state_alert": 2,
    "state_no_data": 4,
    "state_warn": 0,
    "muted": 12,
    "unmuted": 9,
    "without_defined_priority": 21,
    "type_log": 10,
    "type_metric": 6,
    "type_integration": 4,
    "type_forecast": 1,
    "tag_host_monitor_pack": 7,
    "tag_twilio_dialer_service": 12,
    "hosts": 11,
    "host_window_minutes": 15,
}


def _artifact(artifact_id, sha256, observed_at, precision):
    return {
        "id": artifact_id,
        "version": 1,
        "sha256": sha256,
        "label": "supplied-observation",
        "subtype": "supplied-observation-summary",
        "observed_at": observed_at,
        "timestamp_precision": precision,
        "provenance": {field: analysis.UNKNOWN for field in analysis.PROVENANCE_FIELDS},
    }


def make_snapshot():
    """Fresh, valid in-memory snapshot in the shape ``viewer.load_snapshot`` returns."""
    contents = {"E01.txt": E01_TEXT, "E03.txt": E03_TEXT, "E04.txt": E04_TEXT}
    manifest = {name: hashlib.sha256(data).hexdigest() for name, data in contents.items()}
    register = [
        _artifact("E01", manifest["E01.txt"], analysis.UNKNOWN, analysis.UNKNOWN),
        _artifact("E03", manifest["E03.txt"], "2026-11-11", "date"),
        _artifact("E04", manifest["E04.txt"], E04_OBSERVED_AT, "minute"),
    ]
    claims = [
        {"id": "C-E01", "kind": "observation", "references": ["E01@1"],
         "observed_at": analysis.UNKNOWN, "text": "Task is in backlog without subtasks."},
        {"id": "C-E03", "kind": "observation", "references": ["E03@1"],
         "observed_at": "2026-11-11", "text": "Supplied US5 URL redirected to login."},
        {"id": "C-E04-counts", "kind": "observation", "references": ["E04@1"],
         "observed_at": E04_OBSERVED_AT, **E04_COUNTS},
        {"id": "C-coverage", "kind": "observation", "references": [],
         "status": analysis.UNKNOWN, "text": "Fleet coverage."},
        {"id": "I-separate", "kind": "interpretation", "references": ["E03@1", "E04@1"],
         "text": "E03 and E04 remain separate observations."},
        {"id": "P-timebox", "kind": "proposal", "references": [],
         "text": "Three-working-day local timebox."},
    ]
    results = [
        {"id": "T1", "status": "pass", "negative_cases": [
            {"case": "dangling reference", "expected": "rejection",
             "exit_code": 1, "diagnostic": "dangling-reference"}]},
    ]
    return {"manifest": manifest, "contents": contents, "register": register,
            "claims": claims, "results": results}


def _codes(findings):
    return sorted(finding["code"] for finding in findings)


def _row(key, value):
    return f"<tr><td>{html.escape(str(key))}</td><td>{html.escape(str(value))}</td></tr>"


class ViewerCase(unittest.TestCase):
    """Helpers that write a snapshot to a temporary directory and run the viewer."""

    def materialize(self, snapshot):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        evidence = os.path.join(root, "evidence")
        os.makedirs(evidence)
        for name, data in snapshot["contents"].items():
            with open(os.path.join(evidence, name), "wb") as handle:
                handle.write(data)
        documents = {
            os.path.join("evidence", viewer.MANIFEST_NAME): snapshot["manifest"],
            "register.json": snapshot["register"],
            "claims.json": snapshot["claims"],
            "results.json": snapshot["results"],
        }
        for relative, value in documents.items():
            with open(os.path.join(root, relative), "w", encoding="utf-8") as handle:
                json.dump(value, handle)
        return root

    def run_viewer(self, root, as_of=AS_OF):
        """Return ``(exit_code, stderr)`` for one viewer run."""
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = viewer.main(["--snapshot", root, "--as-of", as_of])
        return code, stderr.getvalue()

    def read_output(self, root, name):
        with open(os.path.join(root, "report", name), "rb") as handle:
            return handle.read()

    def build(self, snapshot=None, as_of=AS_OF):
        """Run the viewer on a valid snapshot; return ``(root, html, json)`` bytes."""
        root = self.materialize(make_snapshot() if snapshot is None else snapshot)
        code, stderr = self.run_viewer(root, as_of)
        self.assertEqual((code, stderr), (0, ""))
        return (root, self.read_output(root, viewer.HTML_NAME),
                self.read_output(root, viewer.JSON_NAME))

    def assert_rejected(self, root, diagnostic, exit_code=1):
        """Negative case: required exit code and diagnostic, and nothing written."""
        code, stderr = self.run_viewer(root)
        self.assertEqual(code, exit_code, stderr)
        self.assertIn(diagnostic, stderr)
        self.assertFalse(os.path.exists(os.path.join(root, "report")))


# --------------------------------------------------------------------------
# T1 - evidence
# --------------------------------------------------------------------------

class T1EvidenceTests(ViewerCase):

    def test_valid_snapshot_has_no_findings(self):
        snapshot = make_snapshot()
        self.assertEqual(analysis.validate_register(snapshot["register"]), [])
        self.assertEqual(
            analysis.validate_claims(snapshot["claims"], snapshot["register"]), [])
        self.assertEqual(viewer.validate_snapshot(snapshot), [])

    def test_fixture_counts_are_internally_consistent(self):
        counts = E04_COUNTS
        total = counts["monitors_total"]
        self.assertEqual(sum(counts[k] for k in counts if k.startswith("state_")), total)
        self.assertEqual(sum(counts[k] for k in counts if k.startswith("type_")), total)
        self.assertEqual(counts["muted"] + counts["unmuted"], total)

    def test_references_round_trip_and_reject_malformed(self):
        self.assertEqual(analysis.parse_reference("E04@1"), ("E04", 1))
        self.assertEqual(analysis.format_reference("E04", 1), "E04@1")
        for reference in ("E04", "E04@0", "E04@v1", "@1", "4E@1", None, 4):
            with self.subTest(reference=reference):
                with self.assertRaises(ValueError):
                    analysis.parse_reference(reference)

    def test_observation_needs_reference_or_unknown_status(self):
        register = make_snapshot()["register"]
        supported = {"id": "C1", "kind": "observation", "references": ["E04@1"]}
        unknown = {"id": "C2", "kind": "observation", "references": [],
                   "status": analysis.UNKNOWN}
        self.assertEqual(analysis.validate_claims([supported, unknown], register), [])
        unsupported = {"id": "C3", "kind": "observation"}
        self.assertEqual(
            analysis.validate_claims([unsupported], register),
            [{"code": "unsupported-observation", "claim": "C3"}])

    def test_dangling_and_malformed_references_are_rejected(self):
        register = make_snapshot()["register"]
        cases = (("E09@1", "dangling-reference"), ("E04@2", "dangling-reference"),
                 ("E04", "malformed-reference"))
        for reference, code in cases:
            with self.subTest(reference=reference):
                claim = {"id": "C1", "kind": "observation", "references": [reference]}
                self.assertEqual(
                    analysis.validate_claims([claim], register),
                    [{"code": code, "claim": "C1", "reference": reference}])

    def test_malformed_claims_are_rejected(self):
        register = make_snapshot()["register"]
        with self.assertRaises(ValueError):
            analysis.validate_claims({}, register)
        claims = [
            "not-a-claim",
            {"id": "C1", "kind": "rumour", "references": ["E04@1"]},
            {"id": "C2", "kind": "proposal", "references": "E04@1"},
        ]
        self.assertEqual(
            _codes(analysis.validate_claims(claims, register)),
            ["invalid-claim-kind", "malformed-claim", "malformed-claim"])

    def test_malformed_register_is_rejected(self):
        with self.assertRaises(ValueError):
            analysis.validate_register({})
        good = make_snapshot()["register"][0]
        cases = (
            ("not-an-artifact", "malformed-artifact"),
            (dict(good, version=0), "malformed-artifact"),
            (dict(good, sha256="abc"), "invalid-sha256"),
            (dict(good, sha256=good["sha256"].upper()), "invalid-sha256"),
            (dict(good, label="verified"), "invalid-label"),
        )
        for artifact, code in cases:
            with self.subTest(code=code):
                self.assertEqual(_codes(analysis.validate_register([artifact])), [code])
        self.assertEqual(
            _codes(analysis.validate_register([good, dict(good)])), ["duplicate-artifact"])

    def test_unknown_timestamps_display_as_unknown(self):
        for value in (None, "", analysis.UNKNOWN):
            with self.subTest(value=value):
                self.assertEqual(analysis.display_timestamp(value), "unknown")
        # Partial precision is kept; no time is invented for E03.
        self.assertEqual(analysis.display_timestamp("2026-11-11"), "2026-11-11")
        self.assertEqual(analysis.display_timestamp(E04_OBSERVED_AT), E04_OBSERVED_AT)

    def test_hashes_recompute_independently(self):
        root = self.materialize(make_snapshot())
        loaded = viewer.load_snapshot(root)
        self.assertEqual(sorted(loaded["contents"]), sorted(loaded["manifest"]))
        for name, data in loaded["contents"].items():
            with self.subTest(name=name):
                digest = hashlib.sha256(data).hexdigest()
                self.assertEqual(digest, loaded["manifest"][name])
                self.assertEqual(analysis.sha256_hex(data), digest)
        self.assertEqual(analysis.verify_manifest(loaded["manifest"], loaded["contents"]), [])
        with self.assertRaises(TypeError):
            analysis.sha256_hex("text")

    def test_manifest_detects_tampered_missing_and_unlisted_evidence(self):
        snapshot = make_snapshot()
        manifest, contents = snapshot["manifest"], snapshot["contents"]
        tampered = dict(contents, **{"E04.txt": E04_TEXT.replace(b"21", b"22")})
        self.assertEqual(
            analysis.verify_manifest(manifest, tampered),
            [{"code": "hash-mismatch", "name": "E04.txt"}])
        missing = {k: v for k, v in contents.items() if k != "E03.txt"}
        self.assertEqual(
            analysis.verify_manifest(manifest, missing),
            [{"code": "missing-evidence", "name": "E03.txt"}])
        unlisted = dict(contents, **{"extra.txt": b"x"})
        self.assertEqual(
            analysis.verify_manifest(manifest, unlisted),
            [{"code": "unlisted-evidence", "name": "extra.txt"}])

    def test_reserved_labels_are_absent_and_rejected(self):
        snapshot = make_snapshot()
        for part in ("register", "claims", "results"):
            self.assertEqual(analysis.find_prohibited_labels(snapshot[part]), [])
        for label in sorted(analysis.PROHIBITED_LABELS):
            with self.subTest(label=label):
                artifact = dict(snapshot["register"][0], label=label)
                self.assertEqual(
                    _codes(analysis.validate_register([artifact])), ["prohibited-label"])
                nested = [{"id": "C1", "evidence": [{"label": label}]}]
                self.assertEqual(
                    _codes(analysis.find_prohibited_labels(nested)), ["prohibited-label"])

    def test_seeded_raw_event_and_customer_fields_are_rejected(self):
        self.assertEqual(analysis.find_prohibited_fields(make_snapshot()["claims"]), [])
        for field in ("raw_event", "customer_id", "Customer_Email", "message_body", "api_key"):
            with self.subTest(field=field):
                seeded = [{"id": "C1", "detail": [{field: "synthetic-seed"}]}]
                findings = analysis.find_prohibited_fields(seeded)
                self.assertEqual(_codes(findings), ["prohibited-field"])
                self.assertEqual(findings[0]["field"], field)
        artifact = dict(make_snapshot()["register"][0], raw_events=[])
        self.assertEqual(_codes(analysis.validate_register([artifact])), ["prohibited-field"])

    def test_e04_provenance_must_remain_unknown(self):
        e04 = make_snapshot()["register"][2]
        self.assertEqual(analysis.provenance_findings(e04), [])
        e04["provenance"]["observer"] = "synthetic-observer"
        self.assertEqual(
            analysis.provenance_findings(e04),
            [{"code": "provenance-not-unknown", "artifact": "E04", "field": "observer"}])
        del e04["provenance"]
        self.assertEqual(len(analysis.provenance_findings(e04)), len(analysis.PROVENANCE_FIELDS))

    def test_snapshot_requires_e04_and_evidence_for_every_artifact(self):
        snapshot = make_snapshot()
        snapshot["register"][0]["sha256"] = "0" * 64
        self.assertEqual(
            _codes(viewer.validate_snapshot(snapshot)), ["artifact-without-evidence"])
        snapshot = make_snapshot()
        del snapshot["register"][2]
        self.assertIn("missing-artifact", _codes(viewer.validate_snapshot(snapshot)))

    # Viewer fails closed: exit 1, diagnostic on stderr, nothing written.

    def test_viewer_rejects_tampered_evidence(self):
        root = self.materialize(make_snapshot())
        with open(os.path.join(root, "evidence", "E04.txt"), "ab") as handle:
            handle.write(b"tampered\n")
        self.assert_rejected(root, "hash-mismatch")

    def test_viewer_rejects_unlisted_evidence(self):
        snapshot = make_snapshot()
        snapshot["contents"]["extra.txt"] = b"x"
        self.assert_rejected(self.materialize(snapshot), "unlisted-evidence")

    def test_viewer_rejects_dangling_reference(self):
        snapshot = make_snapshot()
        snapshot["claims"].append(
            {"id": "C-dangling", "kind": "observation", "references": ["E09@1"]})
        self.assert_rejected(self.materialize(snapshot), "dangling-reference")

    def test_viewer_rejects_reserved_labels(self):
        snapshot = make_snapshot()
        snapshot["register"][0]["label"] = "export-backed"
        self.assert_rejected(self.materialize(snapshot), "prohibited-label")
        snapshot = make_snapshot()
        snapshot["results"].append({"id": "T2", "status": "live-verified"})
        self.assert_rejected(self.materialize(snapshot), "prohibited-label")

    def test_viewer_rejects_seeded_customer_field(self):
        snapshot = make_snapshot()
        snapshot["claims"][0]["customer_id"] = "synthetic-seed"
        self.assert_rejected(self.materialize(snapshot), "prohibited-field")

    def test_viewer_rejects_e04_provenance(self):
        snapshot = make_snapshot()
        snapshot["register"][2]["provenance"]["collection_method"] = "synthetic-method"
        self.assert_rejected(self.materialize(snapshot), "provenance-not-unknown")

    def test_viewer_rejects_malformed_input_with_exit_2(self):
        snapshot = make_snapshot()
        snapshot["manifest"] = []
        self.assert_rejected(self.materialize(snapshot), "viewer:", exit_code=2)
        snapshot = make_snapshot()
        snapshot["results"] = {"id": "T1"}
        self.assert_rejected(self.materialize(snapshot), "viewer:", exit_code=2)
        root = self.materialize(make_snapshot())
        os.remove(os.path.join(root, "register.json"))
        self.assert_rejected(root, "viewer:", exit_code=2)
        root = self.materialize(make_snapshot())
        with open(os.path.join(root, "claims.json"), "w", encoding="utf-8") as handle:
            handle.write("{")
        self.assert_rejected(root, "viewer:", exit_code=2)


# --------------------------------------------------------------------------
# T2 - inventory
# --------------------------------------------------------------------------

INVENTORY_BEFORE = [
    {"id": "host-a", "type": "host"},
    {"id": "host-b", "type": "host", "agent": "7.1"},
    {"id": "svc-c", "type": "service"},
    {"id": "fn-d", "type": "lambda"},
]
INVENTORY_AFTER = [
    {"id": "host-a", "type": "host"},
    {"id": "host-b", "type": "host", "agent": "7.2"},
    {"id": "svc-c", "type": "service"},
    {"id": "host-e", "type": "host"},
    {"id": "fn-f", "type": "lambda"},
]
NO_DIFFERENCES = {"added": [], "removed": [], "changed": []}


class T2InventoryTests(unittest.TestCase):

    def test_fixture_yields_two_additions_one_removal_one_change(self):
        self.assertEqual(
            analysis.diff_inventory(INVENTORY_BEFORE, INVENTORY_AFTER),
            {"added": ["fn-f", "host-e"], "removed": ["fn-d"], "changed": ["host-b"]})

    def test_identical_and_reordered_snapshots_yield_no_differences(self):
        self.assertEqual(
            analysis.diff_inventory(INVENTORY_BEFORE, list(INVENTORY_BEFORE)), NO_DIFFERENCES)
        self.assertEqual(
            analysis.diff_inventory(INVENTORY_BEFORE, INVENTORY_BEFORE[::-1]), NO_DIFFERENCES)

    def test_malformed_input_fails(self):
        cases = (
            {"id": "host-a"},
            ["host-a"],
            [{"type": "host"}],
            [{"id": ""}],
            [{"id": 7}],
            [{"id": "host-a"}, {"id": "host-a"}],
        )
        for malformed in cases:
            with self.subTest(malformed=malformed):
                with self.assertRaises(ValueError):
                    analysis.diff_inventory(INVENTORY_BEFORE, malformed)
                with self.assertRaises(ValueError):
                    analysis.diff_inventory(malformed, INVENTORY_AFTER)

    def test_missing_expected_inventory_yields_unknown_coverage(self):
        unknown = {"status": "unknown", "covered": [], "missing": [], "unexpected": []}
        self.assertEqual(analysis.coverage_gaps(None, INVENTORY_AFTER), unknown)
        self.assertEqual(analysis.coverage_gaps(INVENTORY_BEFORE, None), unknown)

    def test_known_denominator_reports_coverage(self):
        self.assertEqual(
            analysis.coverage_gaps(INVENTORY_BEFORE, INVENTORY_AFTER),
            {"status": "known", "covered": ["host-a", "host-b", "svc-c"],
             "missing": ["fn-d"], "unexpected": ["fn-f", "host-e"]})
        with self.assertRaises(ValueError):
            analysis.coverage_gaps(INVENTORY_BEFORE, [{"type": "host"}])


# --------------------------------------------------------------------------
# T3 - tags
# --------------------------------------------------------------------------

TAGS_COMPLIANT = [
    {"id": "host-a", "tags": {"env": "production"}},
    {"id": "host-b", "tags": {"env": "staging", "team": "voice"}},
]
TAGS_MISSING = {"id": "host-c", "tags": {"team": "voice"}}
TAGS_INVALID = {"id": "host-d", "tags": {"env": "dev"}}


class T3TagTests(unittest.TestCase):

    def test_synthetic_policy_requires_production_or_staging(self):
        self.assertEqual(analysis.SYNTHETIC_TAG_POLICY, {"env": ("production", "staging")})

    def test_compliant_fixture_has_zero_findings(self):
        findings = analysis.validate_tags(TAGS_COMPLIANT)
        self.assertEqual(findings, [])
        self.assertEqual(analysis.exit_code(findings), 0)

    def test_missing_and_invalid_env_yield_one_finding_each(self):
        findings = analysis.validate_tags(TAGS_COMPLIANT + [TAGS_MISSING, TAGS_INVALID])
        self.assertEqual(findings, [
            {"code": "tag-policy", "resource": "host-c", "key": "env", "problem": "missing"},
            {"code": "tag-policy", "resource": "host-d", "key": "env", "problem": "invalid"},
        ])
        self.assertNotEqual(analysis.exit_code(findings), 0)

    def test_each_violation_alone_exits_non_zero(self):
        for resource, problem in ((TAGS_MISSING, "missing"), (TAGS_INVALID, "invalid"),
                                  ({"id": "host-e"}, "missing")):
            with self.subTest(resource=resource["id"]):
                findings = analysis.validate_tags([resource])
                self.assertEqual(len(findings), 1)
                self.assertEqual(
                    (findings[0]["resource"], findings[0]["key"], findings[0]["problem"]),
                    (resource["id"], "env", problem))
                self.assertNotEqual(analysis.exit_code(findings), 0)

    def test_malformed_resources_fail(self):
        for malformed in ({"id": "host-a"}, ["host-a"], [{"tags": {}}],
                          [{"id": "host-a", "tags": ["env:production"]}]):
            with self.subTest(malformed=malformed):
                with self.assertRaises(ValueError):
                    analysis.validate_tags(malformed)


# --------------------------------------------------------------------------
# T4 - logs
# --------------------------------------------------------------------------

LOG_RULES = [
    {"name": "drop-healthcheck", "match": {"service": "healthcheck"}},
    {"name": "drop-debug", "match": {"level": "debug"}},
]
SAMPLE_STREAM = [0.1, 0.7, 0.4, 0.9]


def _log_events():
    events = [
        {"id": 1, "service": "healthcheck", "level": "info"},
        {"id": 2, "service": "healthcheck", "level": "debug"},
        {"id": 3, "service": "api", "level": "debug"},
    ]
    return events + [{"id": n, "service": "api", "level": "info"} for n in range(4, 11)]


def _ids(events):
    return [event["id"] for event in events]


class T4LogTests(unittest.TestCase):

    def test_first_match_keeps_seven_and_drops_three(self):
        result = analysis.filter_logs(_log_events(), LOG_RULES)
        self.assertEqual(_ids(result["dropped"]), [1, 2, 3])
        self.assertEqual(_ids(result["kept"]), list(range(4, 11)))
        self.assertEqual(
            list(result["drops_by_rule"].items()),
            [("drop-healthcheck", 2), ("drop-debug", 1)])

    def test_rule_two_alone_matches_ids_two_and_three(self):
        result = analysis.filter_logs(_log_events(), LOG_RULES[1:])
        self.assertEqual(_ids(result["dropped"]), [2, 3])

    def test_unmatched_events_remain_kept(self):
        events = _log_events()
        result = analysis.filter_logs(events, [])
        self.assertEqual((result["kept"], result["dropped"]), (events, []))
        result = analysis.filter_logs([{"id": 11}], LOG_RULES)
        self.assertEqual(_ids(result["kept"]), [11])
        self.assertEqual(result["drops_by_rule"], {"drop-healthcheck": 0, "drop-debug": 0})

    def test_list_valued_match_and_all_fields_required(self):
        rules = [{"name": "noisy", "match": {"service": "api", "level": ["debug", "trace"]}}]
        result = analysis.filter_logs(_log_events(), rules)
        self.assertEqual(_ids(result["dropped"]), [3])

    def test_malformed_rules_and_events_fail(self):
        bad_rules = (
            [{"name": "empty", "match": {}}],
            [{"match": {"level": "debug"}}],
            [{"name": "no-match"}],
            [LOG_RULES[0], LOG_RULES[0]],
            ["drop-debug"],
        )
        for rules in bad_rules:
            with self.subTest(rules=rules):
                with self.assertRaises(ValueError):
                    analysis.filter_logs(_log_events(), rules)
        with self.assertRaises(ValueError):
            analysis.filter_logs(["raw line"], LOG_RULES)

    def test_sampling_keeps_values_below_rate(self):
        self.assertEqual(analysis.sample_stream(SAMPLE_STREAM, 0.5), [0.1, 0.4])
        self.assertEqual(analysis.sample_stream(SAMPLE_STREAM, 0), [])
        self.assertEqual(analysis.sample_stream(SAMPLE_STREAM, 1), SAMPLE_STREAM)

    def test_sampling_boundaries(self):
        self.assertFalse(analysis.sample_keep(0.5, 0.5))
        self.assertFalse(analysis.sample_keep(0, 0))
        self.assertTrue(analysis.sample_keep(0, 1))

    def test_sampling_rejects_out_of_range_input(self):
        for value, rate in ((1, 0.5), (1.0, 1), (-0.1, 0.5), (0.5, 1.1), (0.5, -0.1),
                            ("0.1", 0.5), (0.1, "0.5"), (None, 0.5), (0.1, None),
                            (True, 0.5), (0.1, True)):
            with self.subTest(value=value, rate=rate):
                with self.assertRaises(ValueError):
                    analysis.sample_keep(value, rate)
        with self.assertRaises(ValueError):
            analysis.sample_stream([0.1, 1.0], 0.5)


# --------------------------------------------------------------------------
# T5 - cost
# --------------------------------------------------------------------------

class T5CostTests(unittest.TestCase):

    def test_specified_products(self):
        for volume, price, expected in (("100", "0.10", "10.00"), ("25", "0.20", "5.00"),
                                        ("3", "0.335", "1.01")):
            with self.subTest(volume=volume, price=price):
                self.assertEqual(analysis.compute_cost(volume, price), expected)

    def test_rounds_half_up_to_cents(self):
        # Half-even would give 0.12 and 0.00 for the first two cases.
        for volume, price, expected in (("1", "0.125", "0.13"), ("1", "0.005", "0.01"),
                                        ("1", "0.004", "0.00"), ("1", "0.115", "0.12")):
            with self.subTest(price=price):
                self.assertEqual(analysis.compute_cost(volume, price), expected)

    def test_zero_volume_with_known_price_is_zero(self):
        self.assertEqual(analysis.compute_cost("0", "0.10"), "0.00")

    def test_missing_price_or_volume_is_unknown(self):
        self.assertEqual(analysis.compute_cost(None, "0.10"), "unknown")
        self.assertEqual(analysis.compute_cost("100", None), "unknown")
        self.assertEqual(analysis.compute_cost(None, None), "unknown")

    def test_non_string_operands_are_rejected(self):
        for volume, price in ((3, "0.335"), ("3", 0.335), (3.0, "0.335")):
            with self.subTest(volume=volume, price=price):
                with self.assertRaises(TypeError):
                    analysis.compute_cost(volume, price)

    def test_invalid_decimals_are_rejected(self):
        for volume, price in (("abc", "0.10"), ("", "0.10"), ("-1", "0.10"),
                              ("1", "-0.10"), ("NaN", "0.10"), ("1", "Infinity")):
            with self.subTest(volume=volume, price=price):
                with self.assertRaises(ValueError):
                    analysis.compute_cost(volume, price)

    def test_record_identifies_synthetic_unit_and_assumptions(self):
        record = analysis.cost_record(
            "3", "0.335", "synthetic-gb", ["synthetic flat price per unit"])
        self.assertEqual(record, {
            "label": "synthetic", "unit": "synthetic-gb", "volume": "3",
            "unit_price": "0.335", "cost": "1.01",
            "assumptions": ["synthetic flat price per unit"]})
        missing = analysis.cost_record(None, "0.335", "synthetic-gb")
        self.assertEqual(
            (missing["label"], missing["volume"], missing["cost"]),
            ("synthetic", "unknown", "unknown"))


# --------------------------------------------------------------------------
# T6 - monitors
# --------------------------------------------------------------------------

OK, ALERT, NO_DATA = "OK", "Alert", "No Data"
ABOVE = ("above", 80, 70)
BELOW = ("below", 20, 30)


class T6MonitorTests(unittest.TestCase):

    def test_state_names(self):
        self.assertEqual(
            (analysis.OK, analysis.ALERT, analysis.NO_DATA), (OK, ALERT, NO_DATA))

    def test_initial_state_is_ok(self):
        self.assertEqual(analysis.monitor_states([], *ABOVE), [])
        self.assertEqual(analysis.monitor_states([75], *ABOVE), [OK])
        self.assertEqual(analysis.monitor_states([25], *BELOW), [OK])

    def test_hysteresis_sequences(self):
        expected = [OK, ALERT, ALERT, OK]
        self.assertEqual(analysis.monitor_states([60, 85, 75, 65], *ABOVE), expected)
        self.assertEqual(analysis.monitor_states([40, 15, 25, 35], *BELOW), expected)

    def test_threshold_equality_retains_last_state(self):
        self.assertEqual(analysis.monitor_states([80, 85, 70, 80], *ABOVE),
                         [OK, ALERT, ALERT, ALERT])
        self.assertEqual(analysis.monitor_states([20, 15, 30, 20], *BELOW),
                         [OK, ALERT, ALERT, ALERT])

    def test_equal_or_inverted_thresholds_are_rejected(self):
        for direction, alert, recover in (("above", 80, 80), ("above", 70, 80),
                                          ("below", 20, 20), ("below", 30, 20),
                                          ("sideways", 80, 70), ("above", "80", 70),
                                          ("above", 80, None)):
            with self.subTest(direction=direction, alert=alert, recover=recover):
                with self.assertRaises(ValueError):
                    analysis.validate_thresholds(direction, alert, recover)
                with self.assertRaises(ValueError):
                    analysis.monitor_states([60], direction, alert, recover)
        analysis.validate_thresholds(*ABOVE)
        analysis.validate_thresholds(*BELOW)

    def test_null_displays_no_data_and_retains_state(self):
        expected = [ALERT, NO_DATA, ALERT, OK]
        self.assertEqual(analysis.monitor_states([85, None, 75, 65], *ABOVE), expected)
        self.assertEqual(analysis.monitor_states([15, None, 25, 35], *BELOW), expected)

    def test_initial_null_then_deadband_returns_ok(self):
        self.assertEqual(analysis.monitor_states([None, 75], *ABOVE), [NO_DATA, OK])
        self.assertEqual(analysis.monitor_states([None, 25], *BELOW), [NO_DATA, OK])
        self.assertEqual(analysis.monitor_states([None, None], *ABOVE), [NO_DATA, NO_DATA])

    def test_non_numeric_values_are_rejected(self):
        for value in ("85", True, [85]):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    analysis.monitor_states([60, value], *ABOVE)

    def test_routes_are_placeholders_and_nothing_is_delivered(self):
        result = analysis.evaluate_monitor([60, 85, None, 65], *ABOVE)
        self.assertEqual(result["states"], [OK, ALERT, NO_DATA, OK])
        self.assertEqual(result["route"], "placeholder")
        self.assertEqual(result["notification"], "No notification delivered.")
        self.assertEqual(result["label"], "synthetic")
        with self.assertRaises(ValueError):
            analysis.evaluate_monitor([60], "above", 70, 80)


# --------------------------------------------------------------------------
# T7 - plans (test-local checks over a synthetic plan; see module Gaps)
# --------------------------------------------------------------------------

def _plan():
    """Synthetic plan; names and time are placeholders, not an actual record."""
    return {
        "label": "synthetic",
        "executed": False,
        "phases": [
            {"name": "phase-1", "entry": "synthetic entry", "exit": "synthetic exit",
             "approver": "synthetic-approver"},
            {"name": "phase-2", "entry": "phase-1 exit met", "exit": "synthetic exit",
             "approver": "synthetic-approver"},
        ],
        "rollback": [
            {"step": "revert phase-2", "depends_on": "phase-2",
             "verification": "unverified", "evidence": None},
            {"step": "revert phase-1", "depends_on": "revert phase-2",
             "verification": "unverified", "evidence": None},
        ],
        "non_restorable": ["synthetic effect that cannot be undone"],
        "tabletop": {"attendees": ["synthetic-attendee"], "time": "synthetic-time"},
    }


def _plan_findings(plan):
    """Structural T7 findings for a plan; an empty list means it conforms."""
    findings = []
    phases = plan.get("phases") or []
    if not phases:
        findings.append("no-phases")
    for index, phase in enumerate(phases):
        for field in ("entry", "exit", "approver"):
            if not phase.get(field):
                findings.append(f"phase[{index}]-missing-{field}")
    for index, step in enumerate(plan.get("rollback") or []):
        if not step.get("depends_on"):
            findings.append(f"rollback[{index}]-missing-dependency")
        if step.get("verification") not in ("verified", "unverified"):
            findings.append(f"rollback[{index}]-missing-verification")
        elif step["verification"] == "verified" and not step.get("evidence"):
            findings.append(f"rollback[{index}]-verified-without-evidence")
    if not isinstance(plan.get("non_restorable"), list):
        findings.append("non-restorable-not-listed")
    tabletop = plan.get("tabletop") or {}
    for field in ("attendees", "time"):
        if not tabletop.get(field):
            findings.append(f"tabletop-missing-{field}")
    if plan.get("executed") is not False:
        findings.append("rollout-executed")
    return findings


class T7PlanTests(unittest.TestCase):

    def test_conforming_plan_has_no_findings(self):
        plan = _plan()
        self.assertEqual(_plan_findings(plan), [])
        self.assertEqual(plan["label"], "synthetic")
        self.assertEqual(analysis.find_prohibited_labels(plan), [])

    def test_every_phase_needs_entry_exit_and_approver(self):
        for field in ("entry", "exit", "approver"):
            with self.subTest(field=field):
                plan = _plan()
                del plan["phases"][1][field]
                self.assertEqual(_plan_findings(plan), [f"phase[1]-missing-{field}"])
        plan = _plan()
        plan["phases"] = []
        self.assertEqual(_plan_findings(plan), ["no-phases"])

    def test_every_rollback_step_needs_dependency_and_verification_status(self):
        plan = _plan()
        plan["rollback"][0]["depends_on"] = ""
        self.assertEqual(_plan_findings(plan), ["rollback[0]-missing-dependency"])
        plan = _plan()
        del plan["rollback"][1]["verification"]
        self.assertEqual(_plan_findings(plan), ["rollback[1]-missing-verification"])

    def test_no_restoration_is_verified_without_evidence(self):
        plan = _plan()
        plan["rollback"][0]["verification"] = "verified"
        self.assertEqual(_plan_findings(plan), ["rollback[0]-verified-without-evidence"])
        plan["rollback"][0]["evidence"] = "E99@1"
        self.assertEqual(_plan_findings(plan), [])

    def test_non_restorable_effects_must_be_listed(self):
        plan = _plan()
        del plan["non_restorable"]
        self.assertEqual(_plan_findings(plan), ["non-restorable-not-listed"])

    def test_tabletop_needs_attendees_and_time(self):
        plan = _plan()
        plan["tabletop"] = {"attendees": [], "time": ""}
        self.assertEqual(
            _plan_findings(plan), ["tabletop-missing-attendees", "tabletop-missing-time"])

    def test_no_rollout_executes(self):
        for executed in (True, None, "false"):
            with self.subTest(executed=executed):
                plan = _plan()
                plan["executed"] = executed
                self.assertEqual(_plan_findings(plan), ["rollout-executed"])


# --------------------------------------------------------------------------
# T8 - reproduction/viewer
# --------------------------------------------------------------------------

class T8ViewerTests(ViewerCase):

    def test_one_command_exits_zero_and_writes_html_and_json(self):
        root, page, report = self.build()
        self.assertEqual(
            sorted(os.listdir(os.path.join(root, "report"))),
            sorted([viewer.HTML_NAME, viewer.JSON_NAME]))
        self.assertTrue(page.startswith(b"<!DOCTYPE html>"))
        self.assertTrue(report.endswith(b"\n"))
        json.loads(report)

    def test_two_runs_are_byte_identical(self):
        digests = []
        for _run in range(2):  # separate checkouts of the same inputs
            _root, page, report = self.build()
            digests.append(
                (hashlib.sha256(page).hexdigest(), hashlib.sha256(report).hexdigest()))
        self.assertEqual(digests[0], digests[1])

    def test_rerun_in_place_is_byte_identical(self):
        root, page, report = self.build()
        self.assertEqual(self.run_viewer(root), (0, ""))
        self.assertEqual(self.read_output(root, viewer.HTML_NAME), page)
        self.assertEqual(self.read_output(root, viewer.JSON_NAME), report)

    def test_report_json_matches_build_report(self):
        snapshot = make_snapshot()
        _root, _page, report = self.build(snapshot)
        self.assertEqual(report, viewer.render_json(viewer.build_report(snapshot, AS_OF)))

    def test_injected_time_never_changes_evidence_timestamps(self):
        _root, _page, first = self.build()
        _root, page, second = self.build(as_of="2026-11-12T09:00:00Z")
        first, second = json.loads(first), json.loads(second)
        self.assertEqual(first["as_of"], AS_OF)
        self.assertEqual(second["as_of"], "2026-11-12T09:00:00Z")
        self.assertEqual(first["artifacts"], second["artifacts"])
        self.assertEqual(first["claims"], second["claims"])
        self.assertIn(_row("observed_at", E04_OBSERVED_AT), page.decode("utf-8"))

    def test_as_of_is_required_and_validated(self):
        root = self.materialize(make_snapshot())
        for argv in (["--snapshot", root],
                     ["--snapshot", root, "--as-of", "2026-11-11 17:00"],
                     ["--snapshot", root, "--as-of", "now"]):
            with self.subTest(argv=argv[2:]):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as raised:
                        viewer.main(argv)
                self.assertEqual(raised.exception.code, 2)
        self.assertFalse(os.path.exists(os.path.join(root, "report")))

    def test_modules_import_no_clock_or_network(self):
        # Bounded assurance only: a source scan, not proof of isolation (T0).
        pattern = re.compile(
            r"^\s*(?:import|from)\s+"
            r"(?:time|datetime|socket|ssl|subprocess|http|urllib\.request|requests)\b",
            re.MULTILINE)
        for module in (analysis, viewer):
            with self.subTest(module=module.__name__):
                self.assertIsNone(pattern.search(inspect.getsource(module)))

    def test_html_is_self_contained(self):
        _root, page, _report = self.build()
        page = page.decode("utf-8")
        self.assertIn("default-src 'none'", page)
        lowered = page.lower()
        for needle in ("<script", "<link", "<img", "<iframe", " src=", "http://",
                       "https://", "@import", "url("):
            with self.subTest(needle=needle):
                self.assertNotIn(needle, lowered)
        hrefs = re.findall(r'href="([^"]*)"', page)
        self.assertTrue(hrefs)
        for href in hrefs:
            self.assertTrue(href.startswith(("#", "../evidence/")), href)

    def test_html_displays_e04_counts_time_and_host_window(self):
        _root, page, report = self.build()
        page = page.decode("utf-8")
        for key, value in E04_COUNTS.items():
            with self.subTest(key=key):
                self.assertIn(_row(key, value), page)
        self.assertIn(_row("observed_at", E04_OBSERVED_AT), page)
        self.assertIn("11 hosts in the 15-minute window", page)
        claims = {c["id"]: c for c in json.loads(report)["claims"]["observation"]}
        for key, value in E04_COUNTS.items():
            self.assertEqual(claims["C-E04-counts"][key], value)
        self.assertEqual(claims["C-E04-counts"]["observed_at"], E04_OBSERVED_AT)

    def test_html_displays_coverage_unknown_and_unmet_gate(self):
        _root, page, report = self.build()
        page, report = page.decode("utf-8"), json.loads(report)
        self.assertIn(_row("Coverage", "unknown"), page)
        self.assertIn(_row("Live-data gate", "unmet"), page)
        self.assertIn(_row("Evaluation time (as_of)", AS_OF), page)
        self.assertEqual(
            report["coverage"],
            {"status": "unknown", "covered": [], "missing": [], "unexpected": []})
        self.assertEqual(report["gate"]["status"], "unmet")
        self.assertEqual(report["gate"]["unverified"], list(viewer.GATE_UNVERIFIED))
        for item in viewer.GATE_UNVERIFIED:
            self.assertIn(f"<li>{html.escape(item, quote=True)}</li>", page)

    def test_html_displays_evidence_excerpts_links_and_hashes(self):
        snapshot = make_snapshot()
        _root, page, report = self.build(snapshot)
        page, report = page.decode("utf-8"), json.loads(report)
        for name, data in snapshot["contents"].items():
            with self.subTest(name=name):
                self.assertIn(html.escape(data.decode("utf-8"), quote=True), page)
                self.assertIn(f"<code>{snapshot['manifest'][name]}</code>", page)
                self.assertIn(f'href="../evidence/{name}"', page)
        self.assertIn('<a href="#artifact-E04-1">E04@1</a>', page)
        self.assertIn('<h4 id="artifact-E04-1">', page)
        self.assertEqual(
            {item["name"]: item["sha256"] for item in report["evidence"]},
            snapshot["manifest"])
        self.assertEqual(
            {a["reference"]: a["evidence"] for a in report["artifacts"]},
            {"E01@1": ["E01.txt"], "E03@1": ["E03.txt"], "E04@1": ["E04.txt"]})

    def test_html_displays_limitations_and_unknowns(self):
        _root, page, report = self.build()
        page, report = page.decode("utf-8"), json.loads(report)
        for text in viewer.GAPS + viewer.PROOF_LIMITS + viewer.PROPOSALS:
            self.assertIn(f"<li>{html.escape(text, quote=True)}</li>", page)
        expected = ["C-coverage.status", "E01@1.observed_at"] + [
            f"E04@1.provenance.{field}" for field in analysis.PROVENANCE_FIELDS]
        for path in expected:
            with self.subTest(path=path):
                self.assertIn(path, report["unknowns"])
                self.assertIn(f"<li>{html.escape(path, quote=True)}</li>", page)
        # Unknown timestamps display as such; E03 keeps its date without a time.
        self.assertIn(_row("observed_at", "unknown"), page)
        self.assertIn(_row("observed_at", "2026-11-11"), page)
        self.assertNotIn("2026-11-11T00:00", page)

    def test_labels_and_not_raw_export_banner(self):
        _root, page, report = self.build()
        for label in sorted(analysis.PROHIBITED_LABELS):
            self.assertNotIn(label.encode("utf-8"), page)
            self.assertNotIn(label.encode("utf-8"), report)
        self.assertEqual(json.loads(report)["labels"], ["supplied-observation"])
        page = page.decode("utf-8")
        self.assertIn('<p class="banner">Not a raw export</p>', page)
        self.assertIn(_row("subtype", "supplied-observation-summary"), page)

    def test_recorded_and_missing_test_results_are_displayed(self):
        snapshot = make_snapshot()
        _root, page, report = self.build(snapshot)
        page, tests = page.decode("utf-8"), json.loads(report)["tests"]
        self.assertEqual(
            [test["id"] for test in tests], ["T1", "T0"] + [f"T{n}" for n in range(2, 9)])
        self.assertEqual(tests[0], snapshot["results"][0])
        self.assertIn("<td>T1</td><td>pass</td>", page)
        self.assertIn("dangling-reference", page)
        for test in tests[1:]:
            self.assertEqual(test, {"id": test["id"], "status": viewer.NOT_RECORDED})
            self.assertIn(f"<td>{test['id']}</td><td>not recorded</td>", page)
        self.assertEqual(json.loads(report)["validation"], {"findings": []})

    def test_viewer_without_results_file_reports_all_tests_not_recorded(self):
        root = self.materialize(make_snapshot())
        os.remove(os.path.join(root, "results.json"))
        self.assertEqual(self.run_viewer(root), (0, ""))
        tests = json.loads(self.read_output(root, viewer.JSON_NAME))["tests"]
        self.assertEqual(
            tests, [{"id": test_id, "status": "not recorded"} for test_id in viewer.TEST_IDS])


if __name__ == "__main__":
    unittest.main()

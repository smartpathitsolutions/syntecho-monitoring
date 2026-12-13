"""Offline analysis logic for the M1 evidence and validation viewer (T1-T6).

Pure standard-library functions over supplied or synthetic inputs. No file,
network, clock or environment access; callers pass data in and persist results.

Observed facts (supplied observations, not inspected here):
  - E01-E04 are references into preserved supplied text, never raw exports.
  - A later supplied text states an observer and method for the 16:56 UTC
    snapshot.

Gaps:
  - Expected inventory is unverified, so coverage stays ``unknown``.
  - M1 T1 requires E04 provenance to remain ``unknown``. The later supplied
    statement is not reconciled here; it must enter as a new artifact version,
    not as an edit to an existing one.
  - Nothing here proves notification delivery, spend, production coverage or
    readiness.

Proposals (synthetic only):
  - Tag policy, log rules, sampling rates, prices and monitor thresholds are
    synthetic fixtures; their outputs carry the ``synthetic`` label.
"""

import hashlib
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

UNKNOWN = "unknown"

# --------------------------------------------------------------------------
# T1 - evidence
# --------------------------------------------------------------------------

ALLOWED_LABELS = frozenset({"supplied-observation", "synthetic"})
PROHIBITED_LABELS = frozenset({"export-backed", "live-verified"})
PROHIBITED_FIELDS = frozenset(
    {"raw_event", "raw_events", "message", "message_body", "customer_id",
     "customer_identifier", "customer_email", "credentials", "api_key", "app_key"}
)
PROVENANCE_FIELDS = ("observer", "collection_method", "access_sequence")
CLAIM_KINDS = frozenset({"observation", "interpretation", "proposal"})

_REFERENCE_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*)@([1-9][0-9]*)$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _finding(code, **detail):
    return {"code": code, **detail}


def sha256_hex(data):
    """Return the SHA-256 hex digest of ``data`` (bytes only)."""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("sha256_hex requires bytes")
    return hashlib.sha256(bytes(data)).hexdigest()


def parse_reference(reference):
    """Parse a versioned reference ``"<artifact_id>@<version>"``.

    Returns ``(artifact_id, version)``; unversioned or malformed references
    raise ``ValueError``.
    """
    match = _REFERENCE_RE.match(reference) if isinstance(reference, str) else None
    if match is None:
        raise ValueError(f"malformed evidence reference: {reference!r}")
    return match.group(1), int(match.group(2))


def format_reference(artifact_id, version):
    """Inverse of :func:`parse_reference`.

    Observed: QA removed an artifact ID from synthetic input, validation
    reported nothing, and report generation crashed with ``KeyError: 'id'``.
    Gap: ``_REFERENCE_RE`` and the register validator were not in the supplied
    evidence, so the validator itself is not fixed here; this function has not
    been executed.
    Proposal: a missing, empty or non-string artifact ID, or a version that is
    not a plain ``int`` (``bool`` included), raises ``ValueError`` like any
    other malformed reference, and the result must round-trip.
    """
    if not isinstance(artifact_id, str) or not artifact_id:
        raise ValueError(f"missing or non-string artifact id: {artifact_id!r}")
    if type(version) is not int:
        raise ValueError(f"reference version must be an int: {version!r}")
    reference = f"{artifact_id}@{version}"
    if parse_reference(reference) != (artifact_id, version):
        raise ValueError(f"malformed evidence reference: {reference!r}")
    return reference


def display_timestamp(value):
    """Render a timestamp as supplied; missing values display ``unknown``.

    Partial precision (e.g. a date without a time) is returned unchanged so no
    time is invented.
    """
    if value is None or value == "" or value == UNKNOWN:
        return UNKNOWN
    return str(value)


def verify_manifest(manifest, contents):
    """Recompute hashes and compare with the manifest.

    ``manifest`` maps name -> expected SHA-256 hex; ``contents`` maps
    name -> bytes. Returns findings; an empty list means evidence is intact
    relative to intake bytes (integrity only, not authenticity).
    """
    findings = []
    for name in sorted(set(manifest) | set(contents)):
        if name not in contents:
            findings.append(_finding("missing-evidence", name=name))
        elif name not in manifest:
            findings.append(_finding("unlisted-evidence", name=name))
        elif sha256_hex(contents[name]) != manifest[name]:
            findings.append(_finding("hash-mismatch", name=name))
    return findings


def _walk(obj, path="$"):
    """Yield ``(path, key, value)`` for every mapping entry and list item."""
    if isinstance(obj, dict):
        for key in sorted(obj, key=str):
            child = f"{path}.{key}"
            yield child, key, obj[key]
            yield from _walk(obj[key], child)
    elif isinstance(obj, (list, tuple)):
        for index, item in enumerate(obj):
            child = f"{path}[{index}]"
            yield child, None, item
            yield from _walk(item, child)


def find_prohibited_labels(obj):
    """Findings for any string value equal to a prohibited evidence label."""
    return [
        _finding("prohibited-label", path=path, label=value)
        for path, _key, value in _walk(obj)
        if isinstance(value, str) and value in PROHIBITED_LABELS
    ]


def find_prohibited_fields(obj):
    """Findings for raw-event, customer or credential field names."""
    return [
        _finding("prohibited-field", path=path, field=key)
        for path, key, _value in _walk(obj)
        if isinstance(key, str) and key.lower() in PROHIBITED_FIELDS
    ]


def provenance_findings(artifact, fields=PROVENANCE_FIELDS):
    """Findings for provenance fields that are not explicitly ``unknown``.

    Used for artifacts (E04 in M1) whose provenance must remain ``unknown``.
    """
    provenance = artifact.get("provenance")
    if not isinstance(provenance, dict):
        provenance = {}
    return [
        _finding("provenance-not-unknown", artifact=artifact.get("id"), field=field)
        for field in fields
        if provenance.get(field) != UNKNOWN
    ]


def validate_register(artifacts):
    """Validate register entries; return findings (empty means valid).

    Each artifact needs ``id``, positive integer ``version``, ``sha256`` and
    an allowed ``label``. ``(id, version)`` pairs are unique so a published
    version is never redefined.
    """
    if not isinstance(artifacts, list):
        raise ValueError("register must be a list of artifacts")
    findings = []
    seen = set()
    for index, artifact in enumerate(artifacts):
        if not isinstance(artifact, dict):
            findings.append(_finding("malformed-artifact", index=index))
            continue
        try:
            reference = format_reference(artifact.get("id"), artifact.get("version"))
        except ValueError:
            findings.append(_finding("malformed-artifact", index=index))
            continue
        if reference in seen:
            findings.append(_finding("duplicate-artifact", reference=reference))
        seen.add(reference)
        sha256 = artifact.get("sha256")
        if not (isinstance(sha256, str) and _SHA256_RE.match(sha256)):
            findings.append(_finding("invalid-sha256", reference=reference))
        label = artifact.get("label")
        if label in PROHIBITED_LABELS:
            findings.append(_finding("prohibited-label", reference=reference, label=label))
        elif label not in ALLOWED_LABELS:
            findings.append(_finding("invalid-label", reference=reference, label=label))
        findings.extend(find_prohibited_fields(artifact))
    return findings


def validate_claims(claims, artifacts):
    """Validate claims against the register; return findings.

    Every reference must be versioned and resolve. An observation without
    references must carry the explicit status ``unknown``.
    """
    if not isinstance(claims, list):
        raise ValueError("claims must be a list")
    known = set()
    for artifact in artifacts:
        try:
            known.add(format_reference(artifact.get("id"), artifact.get("version")))
        except (ValueError, AttributeError):
            continue  # reported by validate_register
    findings = []
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict) or not isinstance(claim.get("id"), str):
            findings.append(_finding("malformed-claim", index=index))
            continue
        claim_id = claim["id"]
        kind = claim.get("kind")
        if kind not in CLAIM_KINDS:
            findings.append(_finding("invalid-claim-kind", claim=claim_id, kind=kind))
        references = claim.get("references", [])
        if not isinstance(references, list):
            findings.append(_finding("malformed-claim", index=index))
            continue
        for reference in references:
            try:
                parse_reference(reference)
            except ValueError:
                findings.append(
                    _finding("malformed-reference", claim=claim_id, reference=reference)
                )
                continue
            if reference not in known:
                findings.append(
                    _finding("dangling-reference", claim=claim_id, reference=reference)
                )
        if kind == "observation" and not references and claim.get("status") != UNKNOWN:
            findings.append(_finding("unsupported-observation", claim=claim_id))
    return findings


# --------------------------------------------------------------------------
# T2 - inventory
# --------------------------------------------------------------------------

def _index_snapshot(snapshot):
    if not isinstance(snapshot, list):
        raise ValueError("inventory snapshot must be a list")
    indexed = {}
    for index, item in enumerate(snapshot):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            raise ValueError(f"inventory item {index} must be an object with a string id")
        if item["id"] in indexed:
            raise ValueError(f"duplicate inventory id: {item['id']!r}")
        indexed[item["id"]] = item
    return indexed


def diff_inventory(before, after):
    """Compare two snapshots by ``id``, independent of order.

    Returns sorted id lists under ``added``, ``removed`` and ``changed``.
    Malformed input raises ``ValueError``.
    """
    old, new = _index_snapshot(before), _index_snapshot(after)
    return {
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "changed": sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
    }


def coverage_gaps(expected, observed):
    """Compare observed inventory with the expected denominator.

    A missing expected (or observed) inventory yields status ``unknown``;
    absence of evidence is never reported as a gap or as coverage.
    """
    if expected is None or observed is None:
        return {"status": UNKNOWN, "covered": [], "missing": [], "unexpected": []}
    want, have = _index_snapshot(expected), _index_snapshot(observed)
    return {
        "status": "known",
        "covered": sorted(want.keys() & have.keys()),
        "missing": sorted(want.keys() - have.keys()),
        "unexpected": sorted(have.keys() - want.keys()),
    }


# --------------------------------------------------------------------------
# T3 - tags
# --------------------------------------------------------------------------

SYNTHETIC_TAG_POLICY = {"env": ("production", "staging")}


def validate_tags(resources, policy=None):
    """Check each resource's tags against ``policy`` (key -> allowed values).

    Returns one finding per violation naming the resource and key, with
    ``problem`` ``missing`` or ``invalid``.
    """
    policy = SYNTHETIC_TAG_POLICY if policy is None else policy
    if not isinstance(resources, list):
        raise ValueError("resources must be a list")
    findings = []
    for index, resource in enumerate(resources):
        if (
            not isinstance(resource, dict)
            or not isinstance(resource.get("id"), str)
            or not isinstance(resource.get("tags", {}), dict)
        ):
            raise ValueError(f"resource {index} must be an object with id and tags")
        tags = resource.get("tags", {})
        for key in sorted(policy):
            if key not in tags:
                findings.append(
                    _finding("tag-policy", resource=resource["id"], key=key, problem="missing")
                )
            elif tags[key] not in policy[key]:
                findings.append(
                    _finding("tag-policy", resource=resource["id"], key=key, problem="invalid")
                )
    return findings


def exit_code(findings):
    """Validator exit status: zero only when there are no findings."""
    return 1 if findings else 0


# --------------------------------------------------------------------------
# T4 - logs
# --------------------------------------------------------------------------

def _rule_matches(rule, event):
    for field, allowed in rule["match"].items():
        if field not in event:
            return False
        value = event[field]
        if isinstance(allowed, (list, tuple)):
            if value not in allowed:
                return False
        elif value != allowed:
            return False
    return True


def filter_logs(events, rules):
    """Apply ordered drop rules; the first matching rule claims the event.

    Each rule is ``{"name": str, "match": {field: value | [values]}}`` and all
    fields must match. Unmatched events are kept. Returns ``kept``,
    ``dropped`` (input order) and ``drops_by_rule`` (rule order, zeros
    included).
    """
    drops_by_rule = {}
    for rule in rules:
        if (
            not isinstance(rule, dict)
            or not isinstance(rule.get("name"), str)
            or not isinstance(rule.get("match"), dict)
            or not rule["match"]
        ):
            raise ValueError("rule must have a name and a non-empty match")
        if rule["name"] in drops_by_rule:
            raise ValueError(f"duplicate rule name: {rule['name']!r}")
        drops_by_rule[rule["name"]] = 0
    kept, dropped = [], []
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("log event must be an object")
        for rule in rules:
            if _rule_matches(rule, event):
                drops_by_rule[rule["name"]] += 1
                dropped.append(event)
                break
        else:
            kept.append(event)
    return {"kept": kept, "dropped": dropped, "drops_by_rule": drops_by_rule}


def _is_number(value):
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)


def sample_keep(value, rate):
    """Keep iff ``value < rate``; ``value`` in [0, 1), ``rate`` in [0, 1]."""
    if not _is_number(rate) or not 0 <= rate <= 1:
        raise ValueError(f"sampling rate must be in [0, 1]: {rate!r}")
    if not _is_number(value) or not 0 <= value < 1:
        raise ValueError(f"sampling value must be in [0, 1): {value!r}")
    return value < rate


def sample_stream(values, rate):
    """Return the values kept at ``rate``, preserving order."""
    return [value for value in values if sample_keep(value, rate)]


# --------------------------------------------------------------------------
# T5 - cost
# --------------------------------------------------------------------------

_CENT = Decimal("0.01")


def _parse_decimal(text, name):
    if not isinstance(text, str):
        raise TypeError(f"{name} must be a decimal string, not {type(text).__name__}")
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"{name} is not a decimal: {text!r}") from None
    if not value.is_finite() or value < 0:
        raise ValueError(f"{name} must be finite and non-negative: {text!r}")
    return value


def compute_cost(volume, unit_price):
    """Multiply decimal strings exactly and round half-up to cents.

    Returns a string such as ``"1.01"``; a missing (``None``) volume or price
    returns ``"unknown"``. Floats are rejected to avoid binary conversion.
    """
    if volume is None or unit_price is None:
        return UNKNOWN
    quantity = _parse_decimal(volume, "volume")
    price = _parse_decimal(unit_price, "unit_price")
    with localcontext() as context:
        # Enough precision for an exact product before rounding.
        context.prec = len(quantity.as_tuple().digits) + len(price.as_tuple().digits) + 2
        return str((quantity * price).quantize(_CENT, rounding=ROUND_HALF_UP))


def cost_record(volume, unit_price, unit, assumptions=()):
    """Cost line identifying its synthetic unit and assumptions."""
    return {
        "label": "synthetic",
        "unit": unit,
        "volume": UNKNOWN if volume is None else volume,
        "unit_price": UNKNOWN if unit_price is None else unit_price,
        "cost": compute_cost(volume, unit_price),
        "assumptions": list(assumptions),
    }


# --------------------------------------------------------------------------
# T6 - monitors
# --------------------------------------------------------------------------

OK = "OK"
ALERT = "Alert"
NO_DATA = "No Data"
NO_NOTIFICATION = "No notification delivered."


def validate_thresholds(direction, alert, recover):
    """Require a real deadband: recover < alert (above), recover > alert (below)."""
    if direction not in ("above", "below"):
        raise ValueError(f"direction must be 'above' or 'below': {direction!r}")
    if not _is_number(alert) or not _is_number(recover):
        raise ValueError("thresholds must be numeric")
    valid = recover < alert if direction == "above" else recover > alert
    if not valid:
        raise ValueError(
            f"{direction} monitor has equal or inverted thresholds: "
            f"alert={alert!r}, recover={recover!r}"
        )


def monitor_states(values, direction, alert, recover):
    """Return the displayed state for each input.

    Starts at OK. Strict comparisons mean threshold equality and deadband
    values retain the last non-null state. ``None`` displays ``No Data``
    while that state is retained for the next numeric input.
    """
    validate_thresholds(direction, alert, recover)
    state = OK
    displayed = []
    for value in values:
        if value is None:
            displayed.append(NO_DATA)
            continue
        if not _is_number(value):
            raise ValueError(f"monitor value must be numeric or None: {value!r}")
        if direction == "above":
            alerting, recovering = value > alert, value < recover
        else:
            alerting, recovering = value < alert, value > recover
        if alerting:
            state = ALERT
        elif recovering:
            state = OK
        displayed.append(state)
    return displayed


def evaluate_monitor(values, direction, alert, recover, route="placeholder"):
    """Simulate a monitor; routes are placeholders and nothing is delivered."""
    return {
        "label": "synthetic",
        "direction": direction,
        "alert": alert,
        "recover": recover,
        "states": monitor_states(values, direction, alert, recover),
        "route": route,
        "notification": NO_NOTIFICATION,
    }

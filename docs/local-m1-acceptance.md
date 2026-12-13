## PASS — local M1 only

**SHA:** `a142b69dbe664889fb834f83c31af6035a8dc2ac`

The supplied matrix closes the sole outstanding negative-case diagnostic condition. This supersedes the previous **PARTIAL** verdict for this pin.

### Observed facts
- The SHA-linked, OS-isolated run reports all **77 tests passing**.
- CLI rejection rows expose actual diagnostics and matching expected/actual exits: **1** for rejected snapshots and **2** for malformed input.
- In-process cases expose actual exceptions or assertion operands and successful outcomes. Their null process exits are appropriate—not missing evidence.
- The previously highlighted grouped tag-policy test now separately exposes `host-c`, `host-d` and `host-e`, their missing/invalid findings, and asserted nonzero return values.
- Synthetic-secret rejection and the missing-ID no-output/no-traceback regression remain evidenced.
- Previously accepted local evidence and coordinator sign-off apply to the same pin.

### Gaps and proof limits
**No remaining blocking gap for local M1.** Some displayed operands and diagnostic tails are abbreviated; the relevant rejection codes, outcomes and grouped subcases are nevertheless exposed.

This is supplied-text review, not independent re-execution or source authentication. Production coverage, parity, delivery, cost and restoration remain unverified; isolation assurance remains bounded to exercised paths.

### Proposals
Record the outstanding condition as closed and retain this matrix with the signed pin. **No production action is required or authorized; this PASS makes no production-readiness claim.**

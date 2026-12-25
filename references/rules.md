# Decision rules

Scope each conclusion to the stated claim. A compilation claim may only need a correctly attributed compiler command and exit status. A release bundle needs every promised component. Undefined target or scope means INCOMPLETE.

| Verdict | Decisive evidence | Next step |
| --- | --- | --- |
| BLOCKED | An identified access or tool barrier leaves no usable saved evidence. | Request a readable export. |
| STALE | Only a different revision supports the claim. | Request the target revision’s run. |
| CONTRADICTED | A matching run directly refutes success, including a failed required check, nonzero exit, wrong deliverable or different observed test count. | Inspect the specific conflicting record. |
| INCOMPLETE | Missing or ambiguous linkage, wrong command, skipped coverage, incomplete checks or inconsistent report totals. | Request the smallest missing record. |
| VERIFIED | Every required fact agrees for the target attempt. | None within scope. |

Check applicability before judging success. Prefer relevant direct counterevidence over gaps. A missing tool does not invalidate sufficient saved evidence. With multiple runs use the designated attempt or request disambiguation. Never infer recency from a filename. For a blanket “all passed” count actual cases and distinguish failures, errors and skips. Deduplicate repeated exports. A check omitted from the report is unknown, not failed. Compare required names individually. For an artifact compare name, producing revision and expected digest against independently recorded metadata. A metadata match alone cannot prove file contents or authenticity.

## Optional checker contract

One UTF-8 JSON object per invocation, at most 1,000,000 bytes. See the [complete example](../tests/fixtures/match.json). The caller is responsible for authenticating the sources and grouping one attempt. VERIFIED applies only to normalized consistency. The helper cannot authenticate origin. If source provenance cannot be established, report the real CI claim as INCOMPLETE even if the normalized records agree.

This revision intentionally rejects older unbound records. Require positive integer run_id and attempt_id on claim, evidence, evidence.artifact, evidence.checks and evidence.junit. All five pairs must match. Use IDs actually recorded by the provider. Never generate IDs or copy them across records to force a match. Revision must be a full lowercase 40 or 64 hex commit identifier. Symbolic refs are unsupported. Use manual review for other formats.

Use exactly the fields shown in the matching fixture. Additional metadata requires manual review. An optional nonempty evidence.log cannot support VERIFIED. Any direct contradiction still takes precedence over unreviewed log text. Never discard contrary evidence.

- `claim` contains exact immutable revision, command, artifact name in `artifact`, lowercase SHA-256 string in `sha256`, positive integer `tests` and nonempty unique `required` names.
- `evidence` carries revision, command, integer `exit`, artifact object with name, revision, sha256 and both IDs, plus `checks.data` mapping only required names to pass or fail and `junit.data` as an XML string. Use top-level `blocked: true` only for an actual barrier when evidence is absent.
- Supply a single flat testsuite with decimal tests, failures, errors and skipped attributes. Each uniquely named testcase has zero or one outcome child (failure, error or skipped). Only the four count attributes on testsuite and name on testcase are supported. Non-whitespace direct case text, extra outcome attributes, processing instructions and declarations require manual review. Empty case means passed. Unsupported dialects, retries, aggregate suites and mixed attempts require manual review. Do not strip negative outcomes to fit the schema.
- Exit 0 means VERIFIED. Exit 1 with valid verdict JSON means review required. A crash or missing output establishes no verdict. Check indexes start at zero.

# ![Build Evidence Checker — Codex build review](docs/records.svg)

**The command exited 0. One test failed. Would you ship it?**

Give Codex a build claim and the saved records behind it. Get a verdict for each claim, the fields that support it and the smallest next check. The skill works read-only and never reruns the build.

## Catch the contradiction

From the unpacked folder, try this synthetic handoff with Python 3.9+ and the standard library.

```sh
python3 -I -B scripts/check.py < tests/fixtures/green-exit.json
```

![Command exit 0 and ten passing checks conflict with one JUnit failure. Verdict is CONTRADICTED.](docs/conflict.svg)

The checker exits **1**. In [green-exit.json](tests/fixtures/green-exit.json), inspect `evidence.junit.data` for the failed test named `close`. The claim “all tests passed” cannot hold.

Compare [match.json](tests/fixtures/match.json). Both tests pass, and the revision, command and artifact metadata agree. The checker returns **VERIFIED** and exits **0**.

> **What VERIFIED means** — The normalized records agree with the claim. The checker cannot authenticate their CI origin or verify the artifact bytes.

## Ask Codex

Open the unpacked folder in Codex and paste this request.

> Read ./SKILL.md and follow it. Audit the claim “all tests passed” in tests/fixtures/green-exit.json. Cite the conflicting fields and tell me what to inspect next. Do not rerun anything.

For your own review, supply authorized local records. Give the target revision, command, expected deliverable and required checks separately so the reviewer can compare them with the run.

## Prepare the evidence

The optional Python helper evaluates one normalized success claim at a time. Supply a full commit hash and matching numeric run and attempt IDs on each record. Review older records without IDs manually. Convert provider-specific CI data to the [input contract](references/rules.md) first.

The [decision rules](references/rules.md) cover `VERIFIED`, `CONTRADICTED`, `STALE`, `INCOMPLETE` and `BLOCKED`.

## Check the helper

```sh
python3 -I -B tests/benchmark.py
```

The [benchmark](tests/benchmark.py) covers 10 synthetic handoffs, 10 negative controls and 31 regression controls. Explicit manual invocation was exercised on two handoffs. Automatic discovery and production CI use remain unverified.

Private review candidate. No public license granted.

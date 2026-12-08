AI-assisted, reviewed by me, 8 Dec 2026.

# Semgrep rules: six custom SAST rules for Python and Flask

**Status:** Written 8 Dec 2026. The rule tests pass on the fictional test files (see `TEST-RESULT.md`). The rules
scanned VAmPI on 8 Dec 2026 (about 15:32Z, no network): 5 findings, where the upstream Python rules found 1. See
[`../findings/README.md`](../findings/README.md).

## What this folder holds

Each rule has two files with the same name:

- `<rule-id>.yaml`: the rule. It has the pattern, a message that tells how to fix the fault, and metadata (OWASP Top 10
  2021 item, CWE, severity, confidence).
- `<rule-id>.py`: the test file. It is fictional code for an invented garden-records API ("Field Notes"). Each line
  after `# ruleid: <rule-id>` must give a finding. Each line after `# ok: <rule-id>` must give no finding.

The test files do not come from VAmPI or from another project. The rules do not come from the Semgrep Registry.

## The rules

The last column shows where each rule should find the flaw in the practice API VAmPI. These locations are
**expected, not measured**. They come from a read of the VAmPI source in the pinned image. No scan made them.

| Rule ID | What it finds | OWASP Top 10 2021 | CWE | Severity | Expected VAmPI location (expected, not measured) |
|---|---|---|---|---|---|
| `python-sqli-formatted-query` | SQL text built with an f-string, `%`, `.format()` or `+` that goes to `execute()` or `text()`. Taint mode. | A03:2021 Injection | CWE-89 | ERROR | `models/user_model.py` line 73 |
| `flask-hardcoded-signing-key` | A Flask secret key or a JWT key that is a string literal in the code. | A02:2021 Cryptographic Failures | CWE-321 | ERROR | `config.py` line 13 |
| `pyjwt-decode-without-verification` | `jwt.decode()` with the signature check off, or with `"none"` in the algorithm list. | A02:2021 Cryptographic Failures | CWE-347 | ERROR | None. VAmPI gives `algorithms=["HS256"]` |
| `flask-debug-enabled` | Flask debug mode set to on in the code. | A05:2021 Security Misconfiguration | CWE-489 (see note 1) | WARNING | `app.py` line 17 |
| `python-secret-in-log` | A log call or `print()` that writes a value whose name looks like a password, token, secret or API key. | A09:2021 Security Logging and Monitoring Failures | CWE-532 | WARNING | None. The VAmPI source has no log call of this type |
| `flask-object-load-without-owner-check` | A request handler that loads a record with an ID from the client, with no owner filter and no owner check (IDOR / BOLA). | A01:2021 Broken Access Control | CWE-639 | WARNING | `api_views/books.py` line 51 and `api_views/users.py` line 187 |

Notes:

1. CWE-489 is not on the official CWE list of A05:2021. The rule maps it to A05 by category (an unsafe setting).
2. `flask-object-load-without-owner-check` has `confidence: LOW`. It finds a code shape, not a proven flaw. A person
   must read each finding.
3. Two rules have no expected finding in VAmPI. They show the same method on other flaw types.
4. VAmPI keeps the hard-coded key and the debug mode when `vulnerable=0`. Both lab targets use the same source.
   Thus SAST cannot show a difference between them.

## How to run the rule tests

Run this command in this folder. It uses the pinned Semgrep image, no network, and a 2 GB memory cap.

```
docker run --rm --network none --memory 2g --memory-swap 2g --cpus 2 --pids-limit 256 \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e SEMGREP_SEND_METRICS=off -e SEMGREP_ENABLE_VERSION_CHECK=0 \
  -v "$PWD:/rules:ro" --pull never \
  semgrep/semgrep@sha256:0c8dfa7aa1ca8c50233ec9110e8cd88d139dedd603d56507493f74c6f4b3e062 \
  semgrep scan --test --metrics=off --disable-version-check /rules
```

A good result ends with `6/6: ✓ All tests passed`.

## How to use the rules on code

The lab in `../security-lab` uses this folder by default. Run `make sast` there. To use the rules alone, give this
folder to `--config`. Do not use `--config auto` or a Registry pack: both download rules from the network.

## Limits

- The rules read one file at a time. They do not follow data across files.
- `python-secret-in-log` checks names, not values. A secret in a variable with a plain name gives no finding.
- `flask-object-load-without-owner-check` knows the owner fields `owner`, `owner_id`, `user` and `user_id`. Other
  field names give a finding that a person must check.

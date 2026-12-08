AI-assisted, reviewed by me, 8 Dec 2026.

# Test result: Semgrep rule tests

**Scope.** These runs used only the six rules and the six fictional test files in this folder. No run scanned VAmPI
or other code. Each run used no network.

| Item | Value |
|---|---|
| Date | 8 Dec 2026 |
| Tool | Semgrep Community Edition 1.187.0 |
| Image | `semgrep/semgrep@sha256:0c8dfa7aa1ca8c50233ec9110e8cd88d139dedd603d56507493f74c6f4b3e062` |
| Limits | `--network none`, 2 GB memory, no swap, 2 CPUs, 256 processes |

## Run 1: rule tests (`semgrep --test`)

Start time: 2026-12-08T15:26:32Z. The command ran in this folder:

```
docker run --rm --network none --memory 2g --memory-swap 2g --cpus 2 --pids-limit 256 \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e SEMGREP_SEND_METRICS=off -e SEMGREP_ENABLE_VERSION_CHECK=0 \
  -v "$PWD:/rules:ro" --pull never \
  semgrep/semgrep@sha256:0c8dfa7aa1ca8c50233ec9110e8cd88d139dedd603d56507493f74c6f4b3e062 \
  semgrep scan --test --metrics=off --disable-version-check /rules
```

Last lines of the output (the lines before them are progress boxes only):

```
6/6: ✓ All tests passed
No tests for fixes found.
```

Exit code: 0. Result: **PASS**. Each `# ruleid:` line gave a finding. No `# ok:` line gave a finding.

## Run 2: scan of the fictional test files

Start time: 2026-12-08T15:26:37Z. This run checks the same result in a second way. The command ran in this folder:

```
docker run --rm --network none --memory 2g --memory-swap 2g --cpus 2 --pids-limit 256 \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e SEMGREP_SEND_METRICS=off -e SEMGREP_ENABLE_VERSION_CHECK=0 \
  -v "$PWD:/rules:ro" -w /rules --pull never \
  semgrep/semgrep@sha256:0c8dfa7aa1ca8c50233ec9110e8cd88d139dedd603d56507493f74c6f4b3e062 \
  semgrep scan --config /rules --metrics=off --disable-version-check --oss-only --json --quiet /rules
```

Exit code: 0. A short Python script compared each finding with the comment line above it.

| Rule ID | Findings | On a `# ruleid:` line | On a `# ok:` line |
|---|---|---|---|
| `python-sqli-formatted-query` | 4 | 4 | 0 |
| `flask-hardcoded-signing-key` | 6 | 6 | 0 |
| `pyjwt-decode-without-verification` | 3 | 3 | 0 |
| `flask-debug-enabled` | 3 | 3 | 0 |
| `python-secret-in-log` | 4 | 4 | 0 |
| `flask-object-load-without-owner-check` | 4 | 4 | 0 |
| **Total** | **24** | **24** | **0** |

Semgrep errors: 0. Missed `# ruleid:` lines: 0. Result: **PASS**.

## Not tested

The VAmPI scan with these rules ran on 8 Dec 2026. Its result is in [`../findings/README.md`](../findings/README.md).

- The rules on other real code. The false-positive rate on real code is not known.

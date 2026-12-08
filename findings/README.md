AI-assisted, reviewed by me, 8 Dec 2026.

# Findings

This folder holds my finding reports. Each report gives the scope, the tools, the evidence, the severity, the OWASP
Top 10 item, the CWE, the fix and the re-test status. Each report says what it did not check.

## Reports

| File | Target | Tools | Status |
|---|---|---|---|
| [`VAMPI-FIRST-LABS-8DEC.md`](VAMPI-FIRST-LABS-8DEC.md) | VAmPI, a public practice API that its author made vulnerable on purpose. It ran in local containers only. | Trivy and OWASP Dependency-Check (SCA), Semgrep CE with upstream Python rules (SAST), ZAP passive baseline (DAST) | I ran the scans on 8 Dec 2026 at about 15:10Z. The triage is done. The SCA fix re-scan gave 0 (was 15), manifest only. The other fixes are planned. |

Counts from the first labs: Trivy 15 advisories (1 critical, 6 high, 6 medium, 2 low). Dependency-Check 13 (2 critical,
7 high, 3 medium, 1 low), with 1 false positive. Semgrep 1 (ERROR). ZAP baseline 2 alerts (both low).

## More results, 8 Dec

I ran this scan myself on 8 Dec 2026.

| Scan | Result | Status |
|---|---|---|
| Custom-rule scan with the six rules in [`../semgrep-rules/`](../semgrep-rules/README.md) (8 Dec, about 15:32Z, no network) | 5 findings on VAmPI: object load with no owner check 2, SQL built from a formatted string 1, debug mode 1, hard-coded signing key 1. The upstream Python rules found 1 (the key). | Done |

## Other finding records

- [`../access-control-tests/finding/LAB-DEF-001-finding-and-retest.html`](../access-control-tests/finding/LAB-DEF-001-finding-and-retest.html): one
  access-control finding (BOLA, CWE-639) in a fictional API, with its fix, its retest and the regression test that
  stays. The fault was planted on purpose.

## Related files

- [`../security-lab/README.md`](../security-lab/README.md): the packaged lab for these scans.
- [`../semgrep-rules/TEST-RESULT.md`](../semgrep-rules/TEST-RESULT.md): the rule tests for the custom rules.
- [`../README.md`](../README.md): every code folder, how to run it and its run evidence.

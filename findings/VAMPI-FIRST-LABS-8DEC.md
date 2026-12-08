AI-assisted, reviewed by me, 8 Dec 2026.

# VAmPI first labs: SCA, SAST and DAST findings, 8 Dec 2026

**Status.** I ran these scans on 8 Dec 2026 at about 15:10Z. The target is VAmPI, a public practice API that its
author made vulnerable on purpose. The target ran in local containers only. This file reads the four scan reports
and triages each result. Section 6 holds the SCA fix and its re-scan (15 to 0, manifest only). The other fixes are planned.

**Counts in one line.** Trivy: 15 advisories (1 critical, 6 high, 6 medium, 2 low). Dependency-Check: 13 (2
critical, 7 high, 3 medium, 1 low), with 1 false positive. Semgrep: 1 (ERROR). ZAP baseline: 2 alerts (both low).

## 1. Setup

1. **Target:** two containers from the local image `wb-target-vampi:20261208`, one with `vulnerable=1` and one with
   `vulnerable=0` (the "fixed twin"). Each has a 512 MB memory cap. Both are on the internal Docker network `wb-lab`.
2. **SCA:** Trivy 0.77.0 (`aquasec/trivy@sha256:2549d88efbca87517ad102cbd43e741624b5ecd04cb86fa17798774f5a80844c`)
   and OWASP Dependency-Check 13.0.0
   (`owasp/dependency-check@sha256:a56d7e182706a22fdf1a5f70421fa415b9a096c9a4ba5a479cd4936e90dd8ba9`). Both ran with
   `--network none` on a read-only copy of the VAmPI source, with offline data (Trivy DB built 13:05Z 8 Dec, NVD cache
   updated 13:00Z 8 Dec).
3. **SAST:** Semgrep 1.187.0 Community Edition
   (`semgrep/semgrep@sha256:0c8dfa7aa1ca8c50233ec9110e8cd88d139dedd603d56507493f74c6f4b3e062`), upstream Python rules
   (378 rules), `--network none`, metrics off, 32 paths scanned, 0 errors.
4. **DAST:** ZAP 2.17.1 (`zaproxy/zap-stable@sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c`),
   `zap-baseline.py` (passive rules only, 1-minute spider) on `wb-lab`, target `http://wb-target-vampi:5000`.
5. **Run:** one script, `$HOME/workbenches/first-labs-8dec.sh`. Every container has a memory cap. Every image is
   pinned by digest with `--pull never`. Report times: Trivy 15:10:55Z, Dependency-Check 15:10:59Z, ZAP 15:12:21Z.

The raw reports stay in the lab workspace. This file names them by path under `$HOME/workbenches/`:
`wb-sca/reports/trivy-practice.json`, `wb-sca/depcheck-reports/dependency-check-report.json`,
`wb-sast-semgrep/out/before.json` and `before.sarif`, `wb-dast-zap/wrk/baseline.json`.

## 2. Results per tool

| Tool | Critical | High | Medium | Low | Info | Total | Notes |
|---|---|---|---|---|---|---|---|
| Trivy 0.77.0 (SCA) | 1 | 6 | 6 | 2 | 0 | 15 | PyJWT 2.6.0: 13. flask 2.2.2: 2. Severity source: GitHub Advisory Database (GHSA). |
| Dependency-Check 13.0.0 (SCA) | 2 | 7 | 3 | 1 | 0 | 13 | All 13 on PyJWT 2.6.0. One is a false positive (CVE-2025-45770). Severity source: NVD CVSS v3. |
| Semgrep 1.187.0 (SAST) | n/a | n/a | n/a | n/a | n/a | 1 | Semgrep levels: ERROR 1, WARNING 0, INFO 0. Rule metadata: confidence LOW, impact LOW, likelihood LOW. |
| ZAP 2.17.1 baseline (DAST) | n/a | 0 | 0 | 2 | 0 | 2 | ZAP risk levels: High 0, Medium 0, Low 2, Informational 0. 3 instances in total. |

## 3. Triage

Status applies to the vulnerable instance (`vulnerable=1`). "Code read" means that I read the VAmPI source to check
if the vulnerable function is in the request path. It is not an exploit test.

| # | Issue | Tool and evidence | OWASP Top 10 2021 | OWASP Top 10 2025 | CWE | Impact | Fix | Status |
|---|---|---|---|---|---|---|---|---|
| F1 | Hard-coded JWT signing key (`SECRET_KEY`) | Semgrep rule `avoid_hardcoded_config_SECRET_KEY`, `config.py` line 13. The value is not quoted here. | A02:2021 Cryptographic Failures (rule metadata says A05:2021) | A04:2025 Cryptographic Failures (rule metadata says A02:2025) | CWE-321, CWE-798 (rule metadata says CWE-489) | Any person who reads the public source can sign a valid token for any user, because `models/user_model.py` signs and verifies HS256 tokens with this key. | Read the key from a secret store or an environment variable at start, stop the start if the key is missing, and rotate the key. | Open. The VAmPI README lists this flaw. Code read: the assignment does not depend on the `vulnerable` switch, so the fixed twin has it too. |
| F2 | PyJWT 2.6.0: token forgery and authentication bypass (CVE-2026-102268, CVE-2026-102271, CVE-2026-48526, CVE-2026-32597, CVE-2026-102275, GHSA-pxh4-856f-4h89) | Trivy (all 6), Dependency-Check (5, not the GHSA item) on `requirements.txt` | A06:2021 Vulnerable and Outdated Components (effect: A07:2021) | A03:2025 Software Supply Chain Failures (effect: A07:2025) | CWE-347, CWE-345, CWE-287, CWE-863 | An attacker can pass token checks in applications that mix HMAC and asymmetric algorithms, load JWK or OKP keys, or depend on `crit` headers. | Upgrade PyJWT to 2.15.0. | Open. Code read: VAmPI decodes with one HS256 string key and `algorithms=["HS256"]`. Only CVE-2026-32597 (`crit`) is in that path, and VAmPI uses no `crit` extension. |
| F3 | PyJWT 2.6.0: JWKS client fetch flaws (CVE-2026-102267, CVE-2026-48522) | Trivy, Dependency-Check | A06:2021 (effect: A10:2021 SSRF) | A03:2025 | CWE-918, CWE-345, CWE-441 | `PyJWKClient` can fetch key material from an attacker URL or follow an attacker redirect. | Upgrade PyJWT to 2.15.0. | Open. Code read: VAmPI does not use `PyJWKClient`. |
| F4 | PyJWT 2.6.0: denial of service (CVE-2026-101917, CVE-2026-101918, CVE-2026-102270, CVE-2026-48524) | Trivy, Dependency-Check | A06:2021 | A03:2025 | CWE-770, CWE-248, CWE-1333, CWE-755 | Crafted tokens or key inputs can use much CPU or cause many outbound JWKS requests. | Upgrade PyJWT to 2.15.0. | Open. Code read: VAmPI does not use `PyJWKClient` and gives no attacker input to the PEM check. |
| F5 | PyJWT 2.6.0: signature encoding not canonical (CVE-2026-102269) | Trivy, Dependency-Check | A06:2021 | A03:2025 | CWE-180 | One token can have many string forms, so a deny list that matches the raw token string misses the other forms. | Upgrade PyJWT to 2.15.0. | Open. Code read: the flaw is in the decode path, but VAmPI keeps no token deny list. |
| F6 | flask 2.2.2: session cookie sent to other users through a cache (CVE-2023-30861) | Trivy only | A06:2021 | A03:2025 | CWE-539 | A caching proxy can send the session cookie of one user to other users when the response has no `Vary: Cookie` header. | Upgrade flask to 3.1.3 (2.2.5 also fixes this CVE). | Open. Code read: VAmPI does not use the Flask `session` object, and the lab has no caching proxy. |
| F7 | flask 2.2.2: session data in caches (CVE-2026-27205) | Trivy only | A06:2021 | A03:2025 | CWE-524 | Some session access paths do not set `Vary: Cookie`, so a cache can keep user-specific data. | Upgrade flask to 3.1.3. | Open. Same code read as F6. |
| F8 | Server header shows versions | ZAP rule 10036, 2 instances (`/`, `/robots.txt`). The header shows Werkzeug 2.2.3 and Python 3.11.15. | A05:2021 Security Misconfiguration | A02:2025 Security Misconfiguration | CWE-497 | The exact versions help an attacker find public exploits. The header also shows that the Werkzeug development server serves the API. | Serve the app with a production WSGI server behind a proxy that removes or masks the `Server` header. | Open. |
| F9 | `X-Content-Type-Options` header missing | ZAP rule 10021, 1 instance (`/`) | A05:2021 | A02:2025 | CWE-693 | A browser can guess a different content type for a response. The risk is low for a JSON API. | Set `X-Content-Type-Options: nosniff` on every response (Flask `after_request` hook or the proxy). | Open. |
| F10 | Transitive packages not scanned (no scanner finding) | F8 shows Werkzeug 2.2.3 at run time. `requirements.txt` does not list Werkzeug. | A06:2021 | A03:2025 | CWE-1395 | Neither SCA tool checked Werkzeug, Jinja2, itsdangerous or the other transitive packages, so their advisories are not in any count above. | Scan the image (`trivy image`) or a full lock file made with `pip freeze` in the image. | Open. Not scanned yet. |
| FP1 | CVE-2025-45770 on PyJWT | Dependency-Check only. It matched the guessed CPE `jwt_project:jwt` (confidence LOW). | n/a | n/a | CWE-326 | None. The CVE is for a PHP JWT library, not PyJWT. | Add a suppression entry with the reason to a Dependency-Check suppression file. | False positive. |

## 4. Two SCA tools, one manifest

Both tools read the same `requirements.txt` (8 packages). Both found PyJWT 2.6.0. Only Trivy found the flask CVEs.

| ID | Package | Trivy (GHSA) | Dependency-Check (NVD CVSS v3) | Same severity? |
|---|---|---|---|---|
| CVE-2026-102268 | PyJWT | CRITICAL (9.1) | CRITICAL (9.1) | Yes |
| CVE-2026-102267 | PyJWT | HIGH (7.4) | CRITICAL (9.1) | No. NVD is higher. |
| CVE-2026-102271 | PyJWT | HIGH (7.4) | HIGH (7.4) | Yes |
| CVE-2026-32597 | PyJWT | HIGH (7.5) | HIGH (7.5) | Yes |
| CVE-2026-48526 | PyJWT | HIGH (7.4) | HIGH (7.4) | Yes |
| GHSA-pxh4-856f-4h89 | PyJWT | HIGH (7.4) | Not reported | Trivy only |
| CVE-2026-101917 | PyJWT | MEDIUM (5.3) | HIGH (7.5) | No. NVD is higher. |
| CVE-2026-101918 | PyJWT | MEDIUM (5.3) | HIGH (7.5) | No. NVD is higher. |
| CVE-2026-102275 | PyJWT | MEDIUM (6.5) | HIGH (8.2) | No. NVD is higher. |
| CVE-2026-102269 | PyJWT | MEDIUM (4.8) | MEDIUM (5.4) | Yes (scores differ) |
| CVE-2026-102270 | PyJWT | MEDIUM (4.4) | MEDIUM (4.9) | Yes (scores differ) |
| CVE-2026-48522 | PyJWT | MEDIUM (4.2) | MEDIUM (4.2) | Yes |
| CVE-2026-48524 | PyJWT | LOW (3.7) | LOW (3.7) | Yes |
| CVE-2023-30861 | flask | HIGH (7.5) | Not reported | Trivy only |
| CVE-2026-27205 | flask | LOW (CVSS 4.0: 2.3) | Not reported | Trivy only |
| CVE-2025-45770 | (PHP JWT library) | Not reported | HIGH (7.0) | Dependency-Check only. False positive. |

**Where they agree.** 12 IDs are in both reports. The two tools give the same severity to 8 of the 12.

**Where they differ, and why.**

- **Data source.** Trivy matches the pip package name and version against the GitHub Advisory Database. Dependency-Check
  first guesses a CPE (vendor and product) for each package, then looks up that CPE in the NVD. In this run, OSS Index
  and Maven Central were off (`--disableOssIndex`, `--disableCentral`), and the Python analyzer is experimental
  (`--enableExperimental`).
- **The flask CVEs.** Dependency-Check gave `flask:2.2.2` a package URL (`pkg:pypi/flask@2.2.2`) but no CPE. With no
  CPE, there is no NVD match. With OSS Index off, there is no package-URL lookup. Thus Dependency-Check reported 0 for
  flask. Trivy matched the package name in GHSA and reported CVE-2023-30861 (HIGH) and CVE-2026-27205 (LOW).
- **The GHSA-only advisory.** GHSA-pxh4-856f-4h89 has no CVE ID. The NVD holds CVE records only. Thus
  Dependency-Check cannot report it.
- **The false positive.** Dependency-Check guessed two CPEs for PyJWT, both with LOW confidence: `pyjwt_project:pyjwt`
  (correct) and `jwt_project:jwt` (wrong). The wrong CPE matched CVE-2025-45770, which is for a PHP library. Trivy
  matches by package name in the pip ecosystem, so it did not make this match.
- **Severity.** Trivy took each severity from GHSA (`SeveritySource: ghsa`). Dependency-Check took the NVD CVSS v3 base
  score. For 4 CVEs, the NVD severity is higher than the GHSA severity. For 2 more CVEs, only the NVD score is
  higher. Thus Dependency-Check shows 2 critical and 7 high,
  and Trivy shows 1 critical and 6 high, for nearly the same set of advisories.

**What I do with this.** I run both tools and merge the results by advisory ID. I keep a suppression file with a reason
for each false positive. I write down one rule for the severity source before triage (for example, use the higher of
GHSA and NVD). A count from one SCA tool alone is not the full list.

## 5. What the passive DAST baseline cannot see

The ZAP baseline found 2 low header issues. It found none of the 9 flaws that the VAmPI README lists. The cause is the
method, not the target:

- **No map of the API.** The spider follows links in HTML. A JSON API has no links. The alerts cite only `/` and
  `/robots.txt`. The OpenAPI file has 14 operations (for example `/users/v1/{username}`, `/books/v1/{book_title}`,
  `/users/v1/_debug`). The baseline did not use that file.
- **No login.** The scan had no token. No request reached an endpoint that needs authentication.
- **No attacks.** Passive rules only read the responses. They send no payloads. Thus the baseline cannot find SQL
  injection, broken object level authorization, mass assignment, an unauthorized password change, user enumeration,
  ReDoS or missing rate limits.

| VAmPI README flaw | First labs result | Next tool |
|---|---|---|
| JWT authentication bypass via weak signing key | Found by Semgrep (F1) | Re-test after the code fix |
| SQL injection | Not found | ZAP API scan (active), my own Semgrep rule for formatted SQL ([`../semgrep-rules/`](../semgrep-rules/)) |
| Broken object level authorization | Not found | API tests with two users, my own Semgrep rule for an object load with no owner check |
| Unauthorized password change | Not found | API tests with two users |
| Mass assignment | Not found | API tests (register with an extra `admin` field) |
| Excessive data exposure through the debug endpoint | Not found | ZAP API scan, API tests |
| User and password enumeration | Not found | API tests (compare the login error messages) |
| RegexDOS | Not found | API tests with a timing limit |
| Lack of resources and rate limiting | Not found | API tests (burst of requests) |

**Next step (planned, not run).** A ZAP API scan with the OpenAPI file. It sends attack payloads, so it runs only with
my OK as the owner, and only on `wb-lab` against the two local VAmPI containers. I run it on the vulnerable instance
first and then on the fixed twin, to compare. The command below is a plan. Check the flags with `zap-api-scan.py -h`
in the pinned image before the run. The file lists `http://localhost:5000` as its server, so `-O` sets the lab target.

```
cp "$HOME/workbenches/vampi/openapi_specs/openapi3.yml" "$HOME/workbenches/wb-dast-zap/wrk/"
docker run --rm --name wb-dast-zap-api --network wb-lab --memory 2g --memory-swap 2g --pull never \
  -v "$HOME/workbenches/wb-dast-zap/wrk:/zap/wrk:rw" \
  zaproxy/zap-stable@sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c \
  zap-api-scan.py -t /zap/wrk/openapi3.yml -f openapi -O http://wb-target-vampi:5000 \
  -r api-scan.html -J api-scan.json \
  -z "-silent -notel -Xmx1g -config start.checkForUpdates=false -config start.checkAddonUpdates=false"
```

A later step adds a login token to the scan, so that the active rules reach the endpoints that need authentication.

## 6. Fix and re-test

**Planned fix for the SCA items (F2 to F7).** I change a copy of the manifest, not the original. The original stays
as it is, so the "before" report stays valid. The copy is `$HOME/workbenches/vampi-fixed-src/requirements.txt`:

| Package | Before | After | Why this version |
|---|---|---|---|
| PyJWT | 2.6.0 | 2.15.0 | Highest `FixedVersion` for PyJWT in the Trivy report (values: 2.12.0, 2.13.0, 2.14.0, 2.15.0) |
| flask | 2.2.2 | 3.1.3 | Highest `FixedVersion` for flask in the Trivy report (values: "2.3.2, 2.2.5" and 3.1.3) |

**The re-scan (one command).** I run:

```
bash "$HOME/workbenches/vampi-sca-retest-8dec.sh"
```

The script does these steps:

1. It reads the "before" Trivy report and checks that 2.15.0 and 3.1.3 are the highest fixed versions. If not, it
   stops.
2. It writes the copy of `requirements.txt` with the two new versions and shows the difference.
3. It runs the same Trivy command as the first labs (same pinned image, `--network none`, same offline DB, no DB
   update, 2 GB memory cap) on the copy. The output is `wb-sca/reports/trivy-practice-fixed.json`.
4. It prints the counts before and after, by severity and by package, with each remaining advisory.

**Result.** I ran the re-scan on 8 Dec 2026 at 15:32Z. Trivy gives 0 advisories on the fixed copy (it was 15). The DB is
the same, so the change comes from the versions only. Lesson: the script took the highest fixed version. The smallest
fix that stays on the same version line (flask 2.2.5) is the safer first choice (see the limits below).

| Report | Critical | High | Medium | Low | Total |
|---|---|---|---|---|---|
| Before (`trivy-practice.json`) | 1 | 6 | 6 | 2 | 15 |
| After (`trivy-practice-fixed.json`), 15:32Z | 0 | 0 | 0 | 0 | 0 |

**Limits of this re-test.**

- The re-scan reads the manifest. It does not install the packages or start the API.
- Compatibility risk: connexion 2.x sets an upper limit on the flask version (below 2.3 for 2.14.x). This run did not
  check the package metadata. Thus flask 3.1.3 can fail to install with `connexion[swagger-ui]==2.14.2`. A
  build of the fixed image and a functional test must confirm the set. If the build fails, there are two options:
  move to connexion 3.x (a larger code change), or use flask 2.2.5. Flask 2.2.5 fixes CVE-2023-30861 but leaves
  CVE-2026-27205 (LOW) open as an accepted risk with a written reason.
- Dependency-Check needs its own re-scan on the copy, with the suppression entry for FP1.

**Fixes for the other items (planned).**

- F1: read the signing key from the environment and rotate it. Re-test: Semgrep with the same rules must give 0 results
  for that rule, and a token signed with the old key must fail.
- F8 and F9: run the API under a production WSGI server behind a proxy that sets `X-Content-Type-Options: nosniff`
  and masks the `Server` header. Re-test: the same ZAP baseline must show neither alert.
- F10: scan the built image with Trivy, so that the transitive packages get a count too.

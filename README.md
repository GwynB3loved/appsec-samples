# AppSec samples

Application security test samples: access-control tests in Java and Scala, excerpts from a passive web-security scanner, two tools for a Scala test layer that grows in parallel beside an existing test suite, and a portfolio that shows the testing method from scope to retest.

Built with AI coding tools under the author's direction, checked by the author.

All test data and fixtures in this repository are fictional: made-up users, records and tokens, hosts under `example.test`, and advisory ids that are not real. No code or data from an employer, a customer or a client system is in these samples.

## Contents

| Folder | What it shows | How to use it |
| --- | --- | --- |
| [`access-control-tests/`](access-control-tests/) | Five broken-access-control checks, written in ScalaTest and in REST Assured with JUnit 5, against a small fictional API; one finding-and-retest record | Run: Java 21 and Maven 3.9 |
| [`passive-scanner-excerpts/`](passive-scanner-excerpts/) | The verdict logic of five passive web-security checks, with fictional input fixtures | Read: excerpts, not runnable |
| [`scala-green-line/`](scala-green-line/) | A parity report for existing (blue) and new Scala (green) test results, and a safe Scala string-literal writer with a generated ScalaTest suite | Run: Python 3, standard library only |
| [`security-lab/`](security-lab/) | A Docker Compose security lab: a practice API and its fixed twin on an internal network, Semgrep (SAST), Trivy and OWASP Dependency-Check (SCA), the ZAP passive baseline (DAST), a Makefile, and a GitHub Actions workflow ([`.github/workflows/security-scan.yml`](.github/workflows/security-scan.yml)) with SARIF uploads and a two-way gate | Run: `make up`, `make sca`, `make sast`, `make dast`, `make down` (see its README) |
| [`semgrep-rules/`](semgrep-rules/) | Six custom Semgrep rules for Python Flask APIs, each mapped to an OWASP Top 10 item and a CWE, with fictional test files | Run: `semgrep scan --test` (see its README); 6/6 tests pass |
| [`findings/`](findings/) | My first hands-on labs (8 Dec 2026) on VAmPI, a public practice API with planted flaws: counts per tool, triage to OWASP and CWE, two SCA tools compared, a fix and re-scan (15 known flaws to 0), and my custom rules (5 findings against 1 from the standard rules) | Read |
| [`portfolio/`](portfolio/) | Seven short PDF documents on the vulnerability lifecycle, and an offline home page | View: open in a browser |

Each folder has its own README with the full detail.

## access-control-tests

**What it shows.** Five checks for broken access control (OWASP A01:2025):

1. No token gives 401.
2. A user on an admin route gets 403.
3. An admin on the admin route gets 200 (the control for check 2).
4. A user can read their own record (200).
5. A user cannot read another user's record: 403 or 404, and no data from that record in the body (broken object-level authorization: API1:2023, CWE-639).

The same five checks are written twice: in ScalaTest 3.2.19 (Scala 2.13.14), and in REST Assured with JUnit 5. The API under test uses only the JDK's built-in HTTP server on 127.0.0.1. It has one planted fault behind a switch (`LAB_FAULT=bola`). The finding record shows the fault caught, fixed, retested and kept as a regression test.

**How to run** (Java 21 and Maven 3.9):

```sh
cd access-control-tests/scalatest
mvn -B test                    # 5 checks pass
LAB_FAULT=bola mvn -B test     # check 5 fails: the planted fault is caught
```

For the REST Assured suite, run `mvn -B test` in `access-control-tests/java-restassured`. The first run downloads REST Assured and JUnit 5 from Maven Central.

**What ran.** The ScalaTest suite ran offline on 7 Dec 2026, in a container with no network. With the fault on, 4 of 5 checks passed and check 5 failed, as planned. With the fault off, 5 of 5 passed. See `access-control-tests/run-proof/RUN-PROOF.md`. The REST Assured suite has not been run yet.

## passive-scanner-excerpts

**What it shows.** How a passive scanner judges what one ordinary page visit returns. It sends no attack payloads, no extra requests and no login attempts. The five excerpts keep the functions that decide each verdict:

- TLS certificate: validity window, host name, chain trust, key size and signature algorithm (RFC 5280, CA/Browser Forum Baseline Requirements).
- Library versions: JavaScript and CSS libraries matched against a reviewed, pinned vulnerability feed in the retire.js format. No feed is pinned in this build, so the check reports `not_run` until a reviewed feed is pinned; the tool's own tests pin the fictional feed in the fixtures.
- Security headers: HSTS (RFC 6797) and a baseline header set, including framing protection and CORS with credentials.
- Cookie flags: `Secure`, `HttpOnly`, `SameSite`, cookie prefixes and parent-domain scope (RFC 6265bis).
- Cookies before consent: persistent, unclassified cookies set before any click on a consent banner.

The checks follow the same design rules. Raw values become fixed codes before a check runs, so no cookie value or header text reaches a check. "Cannot tell" is never a pass. The TLS, header and cookie-flag rules cite their RFC, WHATWG, W3C or CA/Browser Forum source; the library rule follows the retire.js feed format and semantic versioning; the cookies-before-consent rule is product policy. Failures have a graded severity from S1 to S4. Each check validates the input fields it reads and refuses a bad value rather than guess.

**How to use it.** These files are for reading. They are not runnable: the imports, the shared validation helpers and the code that turns verdicts into report rows are not included, and a comment marks each omitted block. Read each excerpt beside its fixtures in `tests/fixtures/scout/<check>/clean` (expected to pass) and `tests/fixtures/scout/<check>/defects` (each case expected to fail). The excerpts come from a candidate build, not yet merged, of a website-assessment tool that the author is building. Each file header gives its origin path and digest.

## scala-green-line

**What it shows.** A safe way to grow a new Scala (ScalaTest) test layer in parallel beside an existing, trusted test suite. The existing suite (blue) stays the build gate. The new layer (green) only reports while it grows.

- `parity-report/` reads blue and green JUnit XML results, a map of which tests check the same claim, and an optional mutation kill matrix. It writes a Markdown report and a JSON report, claim by claim. It is report only: a mismatch still exits 0. Moving the gate from blue to green is a separate decision that a person makes in writing.
- `scala-literal-emitter/` writes any string as a safe Scala 2.13 string literal. A generator turns the shared test fixture into a ScalaTest suite, so Scala itself confirms that each literal means exactly its input.

Each tool has numbered requirements, a requirement label on every test assertion, and one deliberate bug (a mutant) for each requirement. An independent AI review pass wrote its own mutants, found four gaps, and added the tests that close them (the reviewer's own mutants are not published).

**How to run** (Python 3, standard library only; neither tool opens a network connection):

```sh
cd scala-green-line/parity-report/parity
export TMPDIR="$(mktemp -d)"
python3 -m unittest -v              # 22 tests

cd ../../scala-literal-emitter
python3 -m unittest -v              # 15 tests
python3 tools/run_mutants.py        # last line: killed 12 of 12
```

Each tool's README gives the example run, the mutation runner and, for the literal writer, the Maven command for the generated ScalaTest suite. `scala-green-line/SHA256SUMS` lists a digest for every other file in that folder. To check it, run `sha256sum -c SHA256SUMS` in that folder.

**Measured for this edition (7 Dec 2026).** Parity report: 22 of 22 tests pass, 21 of 21 mutants caught, and the example output is byte-identical to its golden files. Literal writer: 15 of 15 tests pass, 12 of 12 mutants caught, and the generated suite is byte-identical to the shipped one (40 tests). The generated ScalaTest suite also compiled and passed 40 of 40 in an offline container run on 7 Dec 2026.

## portfolio

**What it shows.** The testing method as a lifecycle: scope, find, triage, report, fix, retest, and keep a regression test. The work is on systems the author owns: a self-built web application used as a security test sandbox, a web testing workbench, and a home-lab server. One document maps each OWASP Top 10 item to the author's own testing. The documents give the method, the named security claims and the security controls by OWASP class. They do not give finding counts, routes or reproduction steps.

**How to view.** Open `portfolio/index.html` in a browser. It works offline: it has no script and makes no external request. The seven PDFs are sized for US Letter, are tagged, and have an outline built from their headings.

## Limits

- The REST Assured suite is source only until it is run.
- The scanner excerpts are not runnable. The Content-Security-Policy checks, the Subresource Integrity check, the third-party host and tracker checks, and the tests that load the fixtures are not included.
- The green test harness (the part that runs the Scala suites in a pinned container) is not in this edition.
- The portfolio's OWASP document follows the 2021 Top 10 list. The access-control checks use the 2025 ids.
- These are samples and patterns to reuse. They are not full test plans for a real system.

## License

MIT. See [LICENSE](LICENSE). The web fonts in `portfolio/fonts/` are licensed under the SIL Open Font License 1.1, and their license texts are in `portfolio/fonts/licenses/`.

# Access-control tests in Java and Scala

Five API access-control checks for broken access control (OWASP A01:2025), written twice: in Java with REST Assured and
JUnit 5, and in Scala with ScalaTest 3.2.19. Both suites test the same small, fictional records API. A finding-and-retest
record shows the checks catch a planted broken object-level authorization (BOLA) fault, and pass again after the fix.

Built with AI coding tools under the author's direction, checked by the author.

**What ran.** The ScalaTest suite ran offline on 7 Dec 2026, in a container with no network. With the planted fault on,
4 checks passed and 1 failed, as planned. With the fault off, 5 of 5 passed. See `run-proof/RUN-PROOF.md`.

**What did not run.** The REST Assured and JUnit 5 suite is source only. It has not been run.

Everything here is fictional: two made-up users, two made-up records, fictional tokens such as `token-alice`, and an API
that listens on the loopback address (127.0.0.1) only. No code or data from a real system is in these samples.

## Contents

1. `scalatest/`: the five checks in ScalaTest 3.2.19 (Scala 2.13.14). **Run offline** (see `run-proof/RUN-PROOF.md`).
2. `java-restassured/`: the same five checks in Java with REST Assured and JUnit 5. **Not run.**
3. `finding/LAB-DEF-001-finding-and-retest.html`: one finding that these checks caught, with its severity, OWASP item,
   evidence, fix, retest, and the regression test that stays.

## The fictional API

`RecordsApi.java` (the same file in both projects) uses only the JDK's built-in HTTP server, on 127.0.0.1 and a free port.
It has three fictional tokens (`token-alice` and `token-bob` are users, `token-admin` is an admin) and two routes. Only
GET is allowed (any other method gets 405). The `Bearer` scheme name is matched without regard to case, as the HTTP
standard says; the token itself is exact.

| Route | Rule |
|---|---|
| `GET /api/records/{id}` | A signed-in user may read their own record; an admin may read any. Any other signed-in caller gets 404, the same answer as a missing id. No token, or an unknown one, gets 401. An id that is not a number gets 400. |
| `GET /api/admin/records` | Admins only (a user gets 403). Only this exact path; a longer path gets 404. |

It has one planted fault for the finding sample: with the environment variable `LAB_FAULT=bola`, the owner check is
skipped. The default build has no fault.

## The five checks, and their OWASP mapping

| # | Check | Expected | OWASP |
|---|---|---|---|
| 1 | No token | 401 | A01:2025 Broken Access Control (and A07:2025 Authentication Failures) |
| 2 | A user calls an admin route | 403 | A01:2025; API5:2023 Broken Function Level Authorization |
| 3 | An admin calls the admin route (control) | 200 | Shows that check 2's 403 comes from the role rule, not a broken route |
| 4 | A user reads their own record | 200, owner is the user | A01:2025 (the allowed path works) |
| 5 | A user reads another user's record | 403 or 404, and neither the other user's name nor their record title in the body | A01:2025; API1:2023 Broken Object Level Authorization; CWE-639 |

## How to run

**ScalaTest** (Java 21 and Maven 3.9):

```
cd scalatest
mvn -B test                      # 5 checks pass
LAB_FAULT=bola mvn -B test       # check 5 fails: the planted fault is caught
```

**REST Assured** (Java 21 and Maven 3.9; downloads REST Assured and JUnit 5 from Maven Central on the first run):

```
cd java-restassured
mvn -B test
```

The REST Assured project has not been run. Its libraries were not in the offline Maven cache used for the run, and
nothing was downloaded. Its API file is the same one that the ScalaTest run compiled and tested.

## Files

| File | What it is |
|---|---|
| `scalatest/src/test/scala/lab/AccessControlSpec.scala` | The five checks in ScalaTest (`AnyFunSuite`, `should` matchers, the JDK HTTP client) |
| `java-restassured/src/test/java/lab/AccessControlTest.java` | The five checks in REST Assured and JUnit 5 |
| `*/src/main/java/lab/RecordsApi.java` | The fictional API (the same file twice) |
| `*/pom.xml` | Pinned versions for each project |
| `finding/LAB-DEF-001-finding-and-retest.html` | The finding and retest record: finding, OWASP item, severity with a reason, evidence, fix, retest, regression test |
| `run-proof/RUN-PROOF.md` | How the ScalaTest suite was run offline, and both results |

## What these samples do not show

- They do not test a real system. The fault is planted on purpose with a switch.
- The REST Assured suite has not been run, so its pinned library versions are not yet proven to resolve and pass.
- Five checks on one API with two routes are a pattern to reuse, not a full access-control test plan.

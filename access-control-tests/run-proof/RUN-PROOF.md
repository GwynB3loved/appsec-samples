# Run proof: the ScalaTest access-control suite, run offline (7 Dec 2026)

Only the ScalaTest suite in `scalatest/` was run. The REST Assured suite in `java-restassured/` was **not run here**:
REST Assured and JUnit 5 were not in the offline Maven cache, and nothing was downloaded. Times are UTC.

## How it was run

| Setting | Value |
|---|---|
| Where | Inside a container on a local Linux computer |
| Image | `maven:3.9-eclipse-temurin-21` (Maven 3.9.16, JDK 21), not pulled for this run |
| Network | none (`--network none`); Maven in offline mode (`-o`) with a local cache |
| Limits | 2 GB memory, 512 processes, `MAVEN_OPTS=-Xmx1g` |
| Versions | Scala 2.13.14, ScalaTest 3.2.19, scala-maven-plugin 4.9.1, scalatest-maven-plugin 2.2.0 |
| Command | `mvn -B -o -s settings.xml test` in `scalatest/` (run 1 with `LAB_FAULT=bola`); the settings file holds one mirror entry whose id matches the repository id recorded in the local cache |
| The API | `RecordsApi.java`, compiled by `javac` in the same build (the same file as in `java-restassured/`) |

## Run 1: planted fault on (`LAB_FAULT=bola`), 2026-12-07T20:31:12Z

Result: exit 1, BUILD FAILURE. `Tests: succeeded 4, failed 1`. The failing check is the one that guards another
user's record, as planned. It stopped at its first assertion, the status code. The output below, with test durations, is ScalaTest's text file report. (Stack-trace lines are left out.)

```
Discovery starting.
Discovery completed in 250 milliseconds.
Run starting. Expected test count is: 5
AccessControlSpec:
- A01: no token gives 401 (73 milliseconds)
- A01: a user calling an admin route gets 403 (42 milliseconds)
- control: an admin can call the admin route (200) (44 milliseconds)
- A01: a user can read their own record (200) (44 milliseconds)
- A01: a user cannot read another user's record (403 or 404, no data) *** FAILED *** (52 milliseconds)
  Set(403, 404) did not contain element 200 (AccessControlSpec.scala:46)
Run completed in 536 milliseconds.
Total number of tests run: 5
Suites: completed 2, aborted 0
Tests: succeeded 4, failed 1, canceled 0, ignored 0, pending 0
*** 1 TEST FAILED ***
```

## Run 2: the retest, fault off, 2026-12-07T20:31:17Z

Result: exit 0, BUILD SUCCESS. `Tests: succeeded 5, failed 0`.

```
Discovery starting.
Discovery completed in 199 milliseconds.
Run starting. Expected test count is: 5
AccessControlSpec:
- A01: no token gives 401 (69 milliseconds)
- A01: a user calling an admin route gets 403 (43 milliseconds)
- control: an admin can call the admin route (200) (44 milliseconds)
- A01: a user can read their own record (200) (46 milliseconds)
- A01: a user cannot read another user's record (403 or 404, no data) (48 milliseconds)
Run completed in 477 milliseconds.
Total number of tests run: 5
Suites: completed 2, aborted 0
Tests: succeeded 5, failed 0, canceled 0, ignored 0, pending 0
All tests passed.
```

## What this proves, and what it does not

- The five checks run and pass against the fictional API as written.
- The check for another user's record catches the planted fault, and passes again once the owner check is back.
- It does not prove anything about a real system. The REST Assured version is source only until it is run.

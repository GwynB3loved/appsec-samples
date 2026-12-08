AI-assisted, reviewed by me, 8 Dec 2026.

# Security lab: SAST, SCA and DAST on a local practice API

**Status:** Built 8 Dec 2026. The first labs on VAmPI (8 Dec 2026) did not use these make targets. They ran from a
separate workbench script with the same pinned scanner images (see `../findings/VAMPI-FIRST-LABS-8DEC.md`). The CI
workflow is at the repository root, `../.github/workflows/security-scan.yml`. It runs on GitHub Actions on each
push to main (first push 8 Dec 2026).

## What this lab does

This lab runs three kinds of security test on one practice target:

- **SAST** (static analysis): Semgrep Community Edition reads the source code with local rules.
- **SCA** (software composition analysis): Trivy and OWASP Dependency-Check compare the dependency versions with
  known vulnerabilities.
- **DAST** (dynamic analysis): the ZAP baseline scan sends requests to the running API and applies passive rules.

The target is VAmPI, a small Python (Flask) REST API. Its author made it vulnerable on purpose, for practice. It
has flaws from the OWASP API Security Top 10. A switch (`vulnerable=0`) turns off most of the flaws. The lab runs two
copies: `vampi` (flaws on) and `vampi-fixed` (most flaws off). Thus you can compare the results before and after a fix.

## Files

| File | What it does |
|---|---|
| `docker-compose.yml` | Defines the two targets, the four scanners and the internal network `lab`. |
| `scripts/common.sh` | Holds the shared settings: paths, user ID, memory check and helper functions. |
| `scripts/lab-up.sh` | Starts `vampi` and `vampi-fixed`. Copies the source to `./target-src`. Fills the sample data. |
| `scripts/sca.sh` | Runs Trivy, then Dependency-Check, on `./target-src`. Both run with no network. |
| `scripts/sast.sh` | Runs Semgrep on `./target-src` with the local rules. It runs with no network. |
| `scripts/dast.sh` | Runs the ZAP passive baseline scan on `vampi` or `vampi-fixed`. |
| `scripts/lab-down.sh` | Removes the lab containers and the lab network. |
| `Makefile` | Gives one short command for each script. |
| [`../.github/workflows/security-scan.yml`](../.github/workflows/security-scan.yml) | Runs the same scans in GitHub Actions. |
| `.gitignore` | Keeps the reports, the target copy and the scanner data out of git. |
| `VALIDATION.md` | Records the offline checks of these files, with each command and result. |

## Before you start

You need these items on the machine:

1. Docker Engine with the Compose plugin.
2. The five images below, pulled by digest. The lab never pulls an image (`pull_policy: never`).
3. The Trivy vulnerability database in `./cache/trivy`, or in the folder that `TRIVY_CACHE_DIR` gives.
4. Optional: the Dependency-Check data in `./cache/depcheck-data`, or in the folder that `DEPCHECK_DATA_DIR` gives.
   Without this data, `make sca` runs Trivy only.
5. The local Semgrep rules in `../semgrep-rules`, or in the folder that `SEMGREP_RULES_DIR` gives.

| Tool | Version | Image digest |
|---|---|---|
| VAmPI | latest of 7 Apr 2026 | `erev0s/vampi@sha256:0a5a224b6e14ae7da6a6ea265178ff71286ff903aec74adee98f660bb0e4ca12` |
| Semgrep CE | 1.187.0 | `semgrep/semgrep@sha256:0c8dfa7aa1ca8c50233ec9110e8cd88d139dedd603d56507493f74c6f4b3e062` |
| Trivy | 0.77.0 | `aquasec/trivy@sha256:2549d88efbca87517ad102cbd43e741624b5ecd04cb86fa17798774f5a80844c` |
| Dependency-Check | 13.0.0 | `owasp/dependency-check@sha256:a56d7e182706a22fdf1a5f70421fa415b9a096c9a4ba5a479cd4936e90dd8ba9` |
| ZAP | 2.17.1 | `zaproxy/zap-stable@sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c` |

The database downloads need the network. The lab does not do them. Do each download as a separate step.

## How to run it

Run each command in this folder.

1. Start the targets:

   ```
   make up
   ```

2. Run the SCA scans:

   ```
   make sca
   ```

3. Run the SAST scan:

   ```
   make sast
   ```

4. Run the DAST scan on the vulnerable target, then on the fixed twin:

   ```
   make dast
   make dast TARGET=vampi-fixed
   ```

5. Stop the lab:

   ```
   make down
   ```

`make all` runs steps 1 to 5 in sequence. It does not run the scan on `vampi-fixed`. If a step stops, `make all`
does not get to step 5. Then run `make down` yourself.

To use other data folders, set the variables before the command. Example:

```
TRIVY_CACHE_DIR="$HOME/scanner-data/trivy" make sca
```

## Where the reports go

| Scan | Report files |
|---|---|
| Trivy | `reports/trivy/trivy.json` |
| Dependency-Check | `reports/depcheck/dependency-check-report.html` and `.json` |
| Semgrep | `reports/semgrep/semgrep.sarif` and `reports/semgrep/semgrep.json` |
| ZAP | `reports/zap/vampi-baseline.html` and `.json` (or `vampi-fixed-baseline.*`) |

## Safety rules

The lab obeys these rules. Do not remove a control to make a scan work.

1. **Internal network.** The network `lab` has the Docker setting `internal: true`. It has no route out of the host.
   Only the two targets and ZAP connect to it.
2. **No published port.** No service has a `ports:` key. VAmPI runs Flask in debug mode on all interfaces. Thus the
   LAN must never reach it.
3. **No network for the other scanners.** Semgrep, Trivy and Dependency-Check run with `network_mode: none`.
4. **Pinned digests.** Each image reference has a `sha256` digest. A moved tag cannot change what runs.
5. **Memory caps.** Each target has 512 MB. Each scanner has 2 GB. Swap is off for each container. Each script
   stops when less than 4,000,000 kB of memory is free.
6. **No calls home.** Each scanner has flags that stop update checks and telemetry. Semgrep uses only local rules.
   It never uses `--config auto` or a Registry pack.
7. **No outside targets.** `scripts/dast.sh` accepts only `vampi` and `vampi-fixed`. It refuses all other names.
8. **Clean stop.** `make down` removes only the containers and the network of the Compose project `appsec-lab`.
   It never prunes. It removes no image and no volume.
9. **Few privileges.** Each container has `no-new-privileges`. The targets and the offline scanners also drop all
   Linux capabilities.

## The CI workflow

The file [`../.github/workflows/security-scan.yml`](../.github/workflows/security-scan.yml) sits at the root of this repository:

```
.github/workflows/security-scan.yml
security-lab/
semgrep-rules/
```

The workflow has four jobs:

- `sast`: tests the local rules with `semgrep --test`. Then it scans the VAmPI source with Semgrep and uploads the
  SARIF file to GitHub code scanning.
- `sca-trivy`: downloads the Trivy database, scans the VAmPI source with no network and uploads the SARIF file. Its
  last steps show the gate both ways: the vulnerable source must trip it, and a fixed manifest (PyJWT 2.15.0,
  flask 3.1.3) must pass it with no HIGH or CRITICAL vulnerability.
- `sca-depcheck`: restores the Dependency-Check data from the cache, updates it and scans with no network.
- `dast`: starts VAmPI as a service container and runs the ZAP passive baseline. It keeps the report as an artifact.

Each job gets only the permissions that it needs. The default token scope is `contents: read`.

VAmPI is vulnerable on purpose. Thus a plain gate fails on every run. The two gate checks prove instead that the gate
trips on the vulnerable source and passes on the fixed manifest.

Each action is pinned to a full commit SHA. Each SHA was checked with `git ls-remote` on 8 Dec 2026.

## Limits

- `vulnerable=0` does not turn off all flaws. The debug endpoint `/users/v1/_debug` stays on. The signing key
  stays hard-coded in `config.py`. The flawed code stays in the source. Both targets use the same image, so SAST
  and SCA read the same source for both.
- VAmPI is a JSON API. The ZAP spider finds few pages. A later step can use the ZAP API scan with the OpenAPI file
  of VAmPI (`openapi_specs/openapi3.yml`).
- The ZAP image runs as uid 1000. If your user ID is different, make `reports/zap` writable for uid 1000.
- Dependency-Check reads Python files only with its experimental analyzer. Expect more false results than with Trivy.

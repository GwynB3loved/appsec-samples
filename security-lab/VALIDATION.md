AI-assisted, reviewed by me, 8 Dec 2026.

# Validation record: security lab files

Date: 8 Dec 2026. The checks below ran offline on the build machine. Each command ran from this folder unless the
line says otherwise. `$SCRATCH` is a private scratch folder outside this repository.

**Scope.** These checks test the lab files. They do not test the target. No check started VAmPI. No check scanned
VAmPI. No check used the network. The owner runs the lab scans. Thus this record contains no scan result of VAmPI.

## Tool versions on the build machine

| Item | Version |
|---|---|
| Docker Compose | v5.8.1 |
| Docker Engine | 29.10.1 |
| Python | python3 with PyYAML 6.0.3 |
| shellcheck | not installed |

## Checks and results

| # | Check | Command | Result |
|---|---|---|---|
| C1 | Compose file parses (default profile) | `docker compose -f docker-compose.yml config --quiet` | PASS, exit 0 |
| C2 | Compose file parses (all profiles) | `docker compose -f docker-compose.yml --profile sca --profile sast --profile dast config --quiet` | PASS, exit 0 |
| C3 | Service list | `... --profile sca --profile sast --profile dast config --services` | PASS: depcheck, semgrep, trivy, vampi, vampi-fixed, zap-baseline |
| C4 | Profiles | `docker compose -f docker-compose.yml config --profiles` | PASS: dast, sast, sca |
| C5 | Default services start only the targets | `docker compose -f docker-compose.yml config --services` | PASS: vampi, vampi-fixed |
| C6 | Every image is pinned by digest | `... config --images` | PASS: all 6 references have `@sha256:` and match the digests in the download plan |
| C7 | Safety settings in the rendered file | `... config --format json`, then a Python check of each service | PASS, see the table below |
| C8 | ZAP target override | `ZAP_TARGET_HOST=vampi-fixed docker compose ... --profile dast config --format json` | PASS: `http://vampi-fixed:5000`, `vampi-fixed-baseline.html`, `vampi-fixed-baseline.json` |
| C9 | Project name override (for the smoke tests) | `COMPOSE_PROJECT_NAME=claude-seclab-smoke docker compose ... config --format json` | PASS: project `claude-seclab-smoke`, network `claude-seclab-smoke_lab` |
| F1 | Tool flags exist in the pinned images | `docker run --rm --network none --memory 2g --memory-swap 2g --pull never <image@digest> <tool> --help` (Semgrep `scan --help`, Trivy `fs --help` and `image --help`, Dependency-Check `--advancedHelp`) | PASS: every flag in the compose file and the workflow is in the help text. Semgrep reports 1.187.0. Trivy reports 0.77.0. Dependency-Check reports 13.0.0 |
| S1 | Script syntax | `bash -n scripts/<name>.sh` for each of the 6 scripts | PASS: no syntax error |
| S2 | shellcheck | `command -v shellcheck` | NOT RUN: shellcheck is not installed. No download was made for it |
| M1 | Make targets, dry run | `make -n all` | PASS: lab-up.sh, sca.sh, sast.sh, dast.sh vampi, lab-down.sh, in this order |
| M2 | Make variable | `make -n dast TARGET=vampi-fixed` | PASS: `bash scripts/dast.sh vampi-fixed` |
| M3 | Make help | `make help` | PASS: prints the target list |
| W1 | Workflow YAML parses | `python3 -I -B` with `yaml.safe_load` on a copy of the workflow | PASS: 4 jobs (sast, sca-trivy, sca-depcheck, dast). Triggers: pull_request, push, workflow_dispatch |
| W2 | Workflow permissions | Python check of each job | PASS: top level `contents: read`. sast and sca-trivy add `security-events: write` and `actions: read`. sca-depcheck: `contents: read`. dast: `{}` |
| W3 | Workflow action pins | Python check of each `uses:` line | PARTIAL: 8 of 10 `uses:` lines have a 40-character SHA. The 2 `upload-sarif` lines use the tag `v4` with a TODO. No SHA was checked online |
| W4 | Workflow docker runs | Python check of each `docker run` | PASS: each has `--memory 2g --memory-swap 2g`. Each scan has `--network none`. The 3 runs without it are the Trivy DB download, the Dependency-Check data update and ZAP (on the service network) |
| W5 | Workflow service container | Python check | PASS: VAmPI by digest, no `ports:` key, `--memory 512m --memory-swap 512m --pids-limit 128` |
| W6 | `job` context placement | Python check and a read | PASS: `job.services.vampi.*` is in step-level env only. Job-level env does not accept the `job` context |
| W7 | Workflow lint (actionlint) | `command -v actionlint` | NOT RUN: actionlint is not installed |

### C7 detail (rendered compose file)

| Service | Digest | pull_policy | Ports | Network | Memory / swap cap | pids | cap_drop |
|---|---|---|---|---|---|---|---|
| vampi | yes | never | none | lab (internal) | 512 MiB / 512 MiB | 128 | ALL |
| vampi-fixed | yes | never | none | lab (internal) | 512 MiB / 512 MiB | 128 | ALL |
| trivy | yes | never | none | none | 2 GiB / 2 GiB | default | ALL |
| depcheck | yes | never | none | none | 2 GiB / 2 GiB | default | ALL |
| semgrep | yes | never | none | none | 2 GiB / 2 GiB | 256 | ALL |
| zap-baseline | yes | never | none | lab (internal) | 2 GiB / 2 GiB | default | not set |

Network `appsec-lab_lab`: `internal: true`. Every service has `no-new-privileges:true`.

## Smoke tests on fictional files

These tests ran in a copy of this folder in `$SCRATCH/smoke/security-lab`, with
`COMPOSE_PROJECT_NAME=claude-seclab-smoke`. Thus they did not touch the project `appsec-lab`. The target was a
fictional 7-line Flask file and a fictional one-line `requirements.txt`. The rule was a fictional one-pattern rule.

| # | Test | Command | Result |
|---|---|---|---|
| T1 | dast.sh refuses an outside target | `bash scripts/dast.sh example.com` | PASS: "STOP: target must be 'vampi' or 'vampi-fixed'", exit 1. No container started |
| T2 | sca.sh stops without the target copy | `bash scripts/sca.sh` | PASS: "STOP: ./target-src is missing", exit 1 |
| T3 | sast.sh stops without the target copy | `bash scripts/sast.sh` | PASS: "STOP: ./target-src is missing", exit 1 |
| T4 | Rule test, CI command shape | `docker run --rm --network none --memory 2g --memory-swap 2g --pull never --user "$(id -u):$(id -g)" -e HOME=/tmp -e SEMGREP_SEND_METRICS=off -e SEMGREP_ENABLE_VERSION_CHECK=0 -v "$SCRATCH/smoke/rules:/rules:ro" semgrep/semgrep@sha256:0c8d...e062 semgrep --test --metrics=off --disable-version-check /rules` | PASS: "1/1: All tests passed", exit 0 |
| T5 | Compose Semgrep service, end to end | `make sast SEMGREP_RULES_DIR="$SCRATCH/smoke/rules"` | PASS: exit 0. Memory check printed. 1 finding on the fictional `app.py` line 7. `semgrep.sarif` is SARIF 2.1.0 (tool "Semgrep OSS", 1 result). `semgrep.json` has 1 result and 0 errors |
| T6 | sca.sh stops without the Trivy database | `TRIVY_CACHE_DIR="$SCRATCH/smoke/empty-trivy-cache" bash scripts/sca.sh` | PASS: "STOP: no Trivy database ...", exit 1. No container started |
| T7 | dast.sh stops when the target does not run | `bash scripts/dast.sh vampi` | PASS: "STOP: vampi does not run", exit 1 |
| T8 | lab-down.sh removes only its own project | `bash scripts/lab-down.sh` (smoke project) | PASS: exit 0. After it: 0 containers and 0 networks with the smoke project label. The project `appsec-lab` did not exist before (`docker compose ls`) and had 0 containers after |

## Not tested (the owner runs these)

- `scripts/lab-up.sh`: it starts VAmPI. Not run, by rule.
- The Trivy and Dependency-Check scans: they need the vulnerability data and the VAmPI source. Not run, by rule.
- `scripts/dast.sh` with a running target: it scans VAmPI. Not run, by rule.
- `cap_drop: ALL` on the VAmPI containers. If VAmPI does not start, remove `cap_drop` for the two targets first.
- The CI workflow: it did not run during this validation. It runs on GitHub from the repository root after the 8 Dec 2026 push. The action SHAs were checked with git ls-remote on 8 Dec 2026, and the gate was changed to the two-way check.
- The action commit SHAs: they come from memory. Nobody checked them online.

## Review re-run, 8 Dec 2026 (second agent)

A second agent checked these files again. It used the same offline rules: no VAmPI start, no VAmPI scan, no network.
Each `docker run` had `--network none`, `--memory 2g --memory-swap 2g` and `--pull never`, with the image by digest.

| # | Check | Command | Result |
|---|---|---|---|
| R1 | Compose file parses | `docker compose -f docker-compose.yml config --quiet`, and the same with all 3 profiles | PASS, exit 0 for both (also after the fixes below) |
| R2 | Digests | `... config --images`, compared with the download plan | PASS: the 5 digests (6 references) are the same as the plan |
| R3 | Rendered safety settings | `... config --format json`, then a Python check | PASS: network `lab` internal, no `ports` on any service, caps as in the C7 table |
| R4 | Script syntax | `bash -n` on the 6 scripts | PASS (also after the fix to `sca.sh`) |
| R5 | Make dry runs | `make -n all`, `make -n dast TARGET=vampi-fixed` | PASS: same order as M1 and M2 |
| R6 | Workflow | `yaml.safe_load`, then a Python check of permissions, `uses:` pins and `docker run` lines | PASS for permissions and docker runs. PARTIAL for pins: 8 of 10 SHA-pinned, the same as W3 |
| R7 | Tool flags | `<tool> --help` in each pinned image (Trivy `fs` and `image`, Dependency-Check `--advancedHelp`, `zap-baseline.py -h`, Semgrep `scan --help`) | PASS: every flag in the compose file and the workflow is in the help text |
| R8 | Rule tests in `../semgrep-rules` | `semgrep scan --test` (the command is in `../semgrep-rules/TEST-RESULT.md`) | PASS: "6/6: All tests passed", exit 0 |
| R9 | Rule and test file syntax | Python `ast.parse` on the 6 test files, `yaml.safe_load` on the 6 rule files | PASS |
| R10 | Privacy | A text search of all files for personal names, host names, home paths and email addresses | PASS: no hits |
| R11 | No copied code | Line compare with the VAmPI source (lines of 25 characters or more), and a text search of a local copy of the Semgrep open rules for the rule messages and patterns | PASS: 0 lines in common with VAmPI. No message or rule body from the open rules. Some one-line patterns, for example `$APP.run(..., debug=True, ...)`, are common Semgrep forms |

Fixes from this review:

1. `scripts/sca.sh`: a missing `metadata.json` no longer stops the script after the database check.
2. `README.md` and `docker-compose.yml`: they now say that `vulnerable=0` keeps the hard-coded `SECRET_KEY`.
3. `README.md`: it now says to run `make down` when `make all` stops early.

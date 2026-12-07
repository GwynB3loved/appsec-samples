"""Run each frozen mutant with its baseline and own labelled test, one at a time."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "tmp"
SCRATCH = WORK / "scratch"
TEST = ROOT / "parity" / "test_parity.py"
TOOL = ROOT / "parity" / "parity.py"
# Baseline and full-file runs load exactly these two test modules from parity/, by name,
# and must count exactly FULL_TESTS tests. -I keeps parity/ off sys.path, so the loader
# puts it there first (argument 1), as unittest discovery would.
FULL_SUITE = ("test_parity", "test_expected_fail_pending")
FULL_TESTS = 22
LOADER = "import sys, unittest; sys.path.insert(0, sys.argv.pop(1)); unittest.main(module=None, verbosity=2)"


class StopCheck(Exception):
    pass


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_tests(tool, test_id=None):
    env = dict(os.environ, PARITY_TOOL=str(tool))
    if test_id is None:
        command = ["python3", "-I", "-B", "-c", LOADER, str(TEST.parent), *FULL_SUITE]
    else:
        command = ["python3", "-I", "-B", str(TEST), test_id]
    try:
        child = subprocess.run(command, env=env, capture_output=True, text=True, encoding="utf-8", timeout=300)
    except subprocess.TimeoutExpired:
        return {"result": "timeout", "tests": 0, "failures": 0, "errors": 0, "skips": 0,
                "failing_ids": [], "assertions": []}
    text = child.stdout + child.stderr
    count = re.search(r"^Ran (\d+) tests? in ", text, re.M)
    failing = re.findall(r"^(?:FAIL|ERROR): (test_\w+) ", text, re.M)
    failures = len(re.findall(r"^FAIL: ", text, re.M))
    errors = len(re.findall(r"^ERROR: ", text, re.M))
    skipped = re.search(r"skipped=(\d+)", text)
    skips = int(skipped.group(1)) if skipped else 0
    assertions = []
    for section in re.split(r"\n(?=FAIL: |ERROR: )", text)[1:]:
        if not section.startswith("FAIL: ") or "AssertionError:" not in section:
            continue
        frames = re.findall(r'File "[^"\n]*test_parity\.py", line (\d+)', section)
        labels = re.findall(r"\[R-\d{2}[a-z]?\]", section.split("AssertionError:", 1)[1])
        assertions.append({"test_id": section.split()[1], "line": int(frames[-1]) if frames else None,
                           "labels": sorted(set(labels))})
    passed = child.returncode == 0 and count is not None and re.search(r"^OK\s*$", text, re.M) is not None
    result = "pass" if passed else "fail" if failures and not errors and count is not None and child.returncode == 1 else "error"
    return {"result": result, "tests": int(count.group(1)) if count else 0, "failures": failures,
            "errors": errors, "skips": skips, "failing_ids": failing, "assertions": assertions}


def save(results, manifest):
    data = {"schema": "scala.parity-mutant-results/v1", "total": len(manifest["mutants"]),
            "completed": len(results), "killed": sum(row["kill"] == "killed" for row in results), "mutants": results}
    (WORK / "mutant-results.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def main():
    # This check uses this script's location, so the folder may be moved as a whole.
    given = os.environ.get("TMPDIR")
    if not given or Path(given).resolve() != SCRATCH.resolve() or not SCRATCH.is_dir():
        sys.stderr.write("mutants: refused tmpdir_must_be_tmp_scratch\n")
        return 2
    results = []
    try:
        manifest = json.loads((ROOT / "mutants" / "manifest.json").read_text(encoding="utf-8"))
        if digest(TOOL) != manifest["tool_sha256"]:
            raise StopCheck("tool_digest_changed")
        for name, expected in manifest["goldens"].items():
            if digest(ROOT / "parity" / "fixtures" / "golden" / name) != expected:
                raise StopCheck("golden_digest_changed")
        baseline_path = WORK / "baseline-parity.py"
        for item in manifest["mutants"]:
            operator = ROOT / "mutants" / (item["id"] + ".py")
            if digest(operator) != item["operator_sha256"]:
                raise StopCheck("operator_digest_changed_" + item["id"])
            baseline_path.write_bytes(TOOL.read_bytes())
            baseline = run_tests(baseline_path)
            if baseline["result"] != "pass" or baseline["tests"] != FULL_TESTS or baseline["skips"]:
                raise StopCheck("baseline_not_all_pass_" + item["id"])
            applied = subprocess.run(["python3", "-I", "-B", str(operator)], capture_output=True, text=True, timeout=300)
            if applied.returncode != 0:
                raise StopCheck("operator_refused_" + item["id"])
            mutant = WORK / (item["id"] + "-parity.py")
            own = run_tests(mutant, item["test_id"])
            matching = [a for a in own["assertions"] if a["test_id"] == item["test_id"].split(".")[-1]
                        and item["label"] in a["labels"] and a["line"] is not None]
            killed = own["result"] == "fail" and own["tests"] == 1 and own["errors"] == 0 and own["skips"] == 0 and bool(matching)
            full = run_tests(mutant)
            if full["tests"] != FULL_TESTS:
                raise StopCheck("full_file_not_all_tests_" + item["id"])
            row = {**item, "baseline": baseline, "own": own, "full_file": full,
                   "kill": "killed" if killed else "not_killed", "failing_line": matching[0]["line"] if matching else None}
            results.append(row)
            save(results, manifest)
            print(item["id"] + " " + row["kill"] + " " + item["label"], flush=True)
        return 0 if all(row["kill"] == "killed" for row in results) else 2
    except (StopCheck, OSError, ValueError, subprocess.TimeoutExpired) as error:
        if "manifest" in locals():
            save(results, manifest)
        sys.stderr.write("mutants: stopped " + str(error).splitlines()[0] + "\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())

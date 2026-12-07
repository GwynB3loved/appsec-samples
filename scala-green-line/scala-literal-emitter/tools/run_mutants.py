"""Run the fixture baseline, then each feature-removed mutant in a fresh copy.

Each file in mutants/ names one library file, one exact text that must occur
once, and its replacement. The runner copies scala_literal/ and tests/ into a
new temporary folder (under TMPDIR), applies one mutant there and runs the 15
tests of the two test modules named in _TEST_MODULES (12 requirement tests and
3 boundary tests). A run that does not count exactly 15 tests is incomplete.
The files in this folder are never changed.
Test failures count only when an AssertionError message contains the label.
Errors, timeouts, unexpected exits and incomplete runs never count as kills.
"""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


_ROOT = Path(__file__).resolve().parents[1]
_COPIED = ("scala_literal", "tests")
# Exactly these two test modules run, by name. -I leaves the copy's root off
# sys.path, so the loader puts it there first, as discovery with -t . would.
_TEST_MODULES = ("tests.test_scala_emitter", "tests.test_scala_emitter_boundaries")
_LOADER = "import os, sys, unittest; sys.path.insert(0, os.getcwd()); unittest.main(module=None)"
_COMMAND = [sys.executable, "-I", "-B", "-c", _LOADER, "-v", *_TEST_MODULES]


def _copy_tree(parent):
    tree = parent / "tree"
    for name in _COPIED:
        shutil.copytree(_ROOT / name, tree / name,
                        ignore=shutil.ignore_patterns("__pycache__"))
    return tree


def _run(tree):
    try:
        result = subprocess.run(_COMMAND, cwd=tree, capture_output=True,
                                text=True, encoding="utf-8", errors="backslashreplace",
                                timeout=300, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return {"completed": False, "passed": False, "failed_labels": []}
    output = result.stdout + result.stderr
    completed = (result.returncode in (0, 1)
                 and re.search(r"^Ran 15 tests in ", output, re.MULTILINE) is not None
                 and re.search(r"^ERROR: ", output, re.MULTILINE) is None
                 and re.search(r"^FAILED \([^\n]*errors=", output, re.MULTILINE) is None)
    labels = set()
    # Read failure sections only: an ERROR section or verbose subtest name is
    # never evidence of an assertion failure.
    for section in re.split(r"^={10,}\n", output, flags=re.MULTILINE):
        if section.startswith("FAIL: "):
            assertion = re.search(r"^AssertionError: ([\s\S]*)", section, re.MULTILINE)
            if assertion is not None:
                labels.update(re.findall(r"\[(E\d+-[a-z-]+)\]", assertion.group(1)))
    return {"completed": completed,
            "passed": completed and result.returncode == 0
                      and re.search(r"^OK$", output, re.MULTILINE) is not None,
            "failed_labels": sorted(labels, key=lambda label: int(label.split("-")[0][1:]))}


def main():
    with tempfile.TemporaryDirectory(prefix="baseline-") as folder:
        baseline = _run(_copy_tree(Path(folder)))
    if not baseline["passed"]:
        print("baseline failed")
        return 1
    print("baseline passed: 15 tests")

    verdicts = []
    mutant_paths = sorted((_ROOT / "mutants").glob("M*.json"),
                          key=lambda path: int(path.stem.split("-")[0][1:]))
    if len(mutant_paths) != 12:
        raise ValueError("expected 12 mutant files")
    for mutant_path in mutant_paths:
        mutant = json.loads(mutant_path.read_text(encoding="utf-8"))
        relative = Path(mutant["file"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("mutant file must be a relative path inside this folder")
        with tempfile.TemporaryDirectory(prefix=mutant["id"] + "-") as folder:
            tree = _copy_tree(Path(folder))
            target = tree / relative
            source = target.read_text(encoding="utf-8")
            if not mutant["old"] or source.count(mutant["old"]) != 1:
                raise ValueError(mutant["id"] + ": old text must occur exactly once")
            target.write_text(source.replace(mutant["old"], mutant["new"], 1),
                              encoding="utf-8", newline="")
            outcome = _run(tree)
        killed = outcome["completed"] and mutant["label"] in outcome["failed_labels"]
        verdicts.append(killed)
        print(mutant["id"] + ": " + ("killed" if killed else "survived") + " ("
              + ", ".join(outcome["failed_labels"]) + ")")
    print(f"killed {sum(verdicts)} of {len(verdicts)}")
    return 0 if all(verdicts) else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Deterministic command tests on fictional inputs; set TMPDIR before running."""
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
TOOL = Path(os.environ.get("PARITY_TOOL", str(HERE / "parity.py")))


class ParityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="parity-test-", dir=os.environ["TMPDIR"])
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.number = 0
        self.run_record = json.loads((FIXTURES / "run-record.json").read_text(encoding="utf-8"))

    def write_json(self, name, value):
        path = self.work / name
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        return path

    def claim(self, cid="C1", blue=None, green=None, status="twin", scope=True, layer="browser"):
        return {"claim_id": cid, "title": "fictional claim", "layer": layer, "in_scope": scope,
                "status": status, "blue_ids": ["demo.blue::opens|page"] if blue is None else blue,
                "green_ids": ["demo.OpenSpec::opens|page"] if green is None else green,
                "finding_id": "F-1" if status == "expected-fail" else None}

    def args(self, claims=None, blue=None, green=None, twin=None, record=None, matrix=None):
        self.number += 1
        prefix = str(self.number)
        if twin is None:
            twin = FIXTURES / "twin-map.json" if claims is None else self.write_json(
                prefix + "-twin-map.json", {"schema": "scala.twin-map/v1", "project": "demo-a", "claims": claims})
        record = FIXTURES / "run-record.json" if record is None else record
        blue = [FIXTURES / "blue"] if blue is None else blue
        green = [FIXTURES / "green"] if green is None else green
        md, js = self.work / (prefix + "-parity.md"), self.work / (prefix + "-parity.json")
        args = []
        for color, paths in (("blue", blue), ("green", green)):
            for path in paths:
                args.extend(["--" + color, str(path)])
        args.extend(["--twin-map", str(twin), "--run-record", str(record), "--out-md", str(md), "--out-json", str(js)])
        if matrix is not None:
            args.extend(["--kill-matrix", str(matrix)])
        return args, md, js

    def invoke(self, args):
        return subprocess.run(["python3", "-I", "-B", str(TOOL), *args], capture_output=True,
                              text=True, encoding="utf-8", timeout=300)

    def report(self, label, **kwargs):
        args, md, js = self.args(**kwargs)
        result = self.invoke(args)
        self.assertEqual(result.returncode, 0, msg=label + " report exits 0: " + result.stderr)
        self.assertEqual(result.stderr, "", msg=label + " successful report has no stderr")
        self.assertEqual(result.stdout, "", msg=label + " successful report has no stdout")
        self.assertTrue(md.is_file() and js.is_file(), msg=label + " both outputs exist")
        return json.loads(js.read_text(encoding="utf-8")), md.read_bytes(), js.read_bytes()

    def refused(self, label, code, **kwargs):
        args, md, js = self.args(**kwargs)
        result = self.invoke(args)
        self.assertEqual(result.returncode, 2, msg=label + " refusal exits 2: " + result.stderr)
        self.assertTrue(result.stderr.startswith("parity: refused " + code + ": "),
                        msg=label + " refusal code is " + code + ": " + result.stderr)
        self.assertEqual(len(result.stderr.splitlines()), 1, msg=label + " refusal has one stderr line")
        self.assertEqual(result.stdout, "", msg=label + " refusal has no stdout")
        self.assertFalse(md.exists() or js.exists(), msg=label + " refusal leaves no new outputs")

    def test_R01_testsuites_verdicts(self):
        label = "[R-01]"
        names = ["opens|page", "rejects", "errors", "paused", "bad-and-skipped"]
        claims = [self.claim(str(i), blue=["demo.blue::" + name]) for i, name in enumerate(names)]
        data, _, _ = self.report(label, claims=claims, blue=[FIXTURES / "blue/pytest-junit.xml"])
        self.assertEqual([r["blue_verdict"] for r in data["rows"]], ["pass", "fail", "fail", "skip", "fail"],
                         msg=label + " failure and error beat skipped; plain case passes")
        case = self.work / "error-skip.xml"
        case.write_text('<testsuite><testcase classname="demo" name="both"><skipped/><error/></testcase></testsuite>', encoding="utf-8")
        data, _, _ = self.report(label, claims=[self.claim(blue=["demo::both"])], blue=[case])
        self.assertEqual(data["rows"][0]["blue_verdict"], "fail", msg=label + " error also beats skip")

    def test_R02_bare_and_nested_suites(self):
        label = "[R-02]"
        claims = [self.claim(str(i), blue=["demo.nested::" + name]) for i, name in enumerate(["root", "middle", "leaf"])]
        data, _, _ = self.report(label, claims=claims, blue=[FIXTURES / "blue/robot-nested-xunit.xml"])
        self.assertEqual([r["blue_verdict"] for r in data["rows"]], ["pass", "fail", "skip"],
                         msg=label + " direct cases at every depth counted once")
        claims = [self.claim(str(i), blue=["demo.robot::" + name]) for i, name in enumerate(["opens", "rejects", "paused"])]
        data, _, _ = self.report(label, claims=claims, blue=[FIXTURES / "blue/robot-xunit.xml"])
        self.assertEqual([r["blue_verdict"] for r in data["rows"]], ["pass", "fail", "skip"], msg=label + " bare suite read")

    def test_R03_folder_files(self):
        label = "[R-03]"
        data, _, _ = self.report(label, claims=[self.claim(green=["demo.MoreSpec::extra"])])
        self.assertEqual(data["rows"][0]["green_verdict"], "pass", msg=label + " second per-suite file read")
        green = [i["name"] for i in data["inputs"] if i["color"] == "green"]
        self.assertEqual(green, ["TEST-A.xml", "TEST-Z.xml"], msg=label + " sorted direct XML files only")
        data2, _, _ = self.report(label, claims=[self.claim(green=["demo.MoreSpec::extra"])],
                                  green=[FIXTURES / "green/TEST-Z.xml", FIXTURES / "green/TEST-A.xml"])
        self.assertEqual(data2["rows"], data["rows"], msg=label + " repeated file options read all files")
        empty = self.work / "empty"
        empty.mkdir()
        self.refused(label, "empty_folder", green=[empty])

    def test_R04_skip_is_not_pass(self):
        label = "[R-04]"
        data, _, _ = self.report(label, claims=[self.claim(blue=["demo.blue::paused"], green=["demo.OpenSpec::paused"])])
        row = data["rows"][0]
        self.assertEqual(row["green_verdict"], "skip", msg=label + " a skip is never a pass")
        self.assertEqual(row["match"], "no", msg=label + " two skips never match")
        data, _, _ = self.report(label, claims=[self.claim(green=["demo.OpenSpec::paused"])])
        self.assertEqual(data["rows"][0]["match"], "no", msg=label + " pass and skip never match")

    def test_R05_missing_is_not_run(self):
        label = "[R-05]"
        data, _, _ = self.report(label, claims=[self.claim(green=["demo.OpenSpec::absent"])])
        row = data["rows"][0]
        self.assertEqual(row["green_verdict"], "not_run", msg=label + " missing id is not_run")
        self.assertEqual(row["match"], "no", msg=label + " missing green id does not match")
        data, _, _ = self.report(label, claims=[self.claim(blue=["absent::blue"], green=["absent::green"])])
        self.assertEqual(data["rows"][0]["match"], "no", msg=label + " two missing ids do not match")

    def test_R06_exact_ids(self):
        label = "[R-06]"
        data, _, _ = self.report(label, claims=[self.claim(blue=["demo.blue::CaseSensitive"], green=["demo.OpenSpec::CaseSensitive"])])
        row = data["rows"][0]
        self.assertEqual(row["green_verdict"], "not_run", msg=label + " id case is exact")
        self.assertEqual(row["match"], "no", msg=label + " case difference cannot match")
        data, _, _ = self.report(label, claims=[self.claim(blue=["demo.blue::casesensitive"])])
        self.assertEqual(data["rows"][0]["blue_verdict"], "not_run", msg=label + " blue ids also compare exactly")

    def test_R07_many_ids_order(self):
        label = "[R-07]"
        ids = ["demo.blue::opens|page", "absent::id", "demo.blue::paused", "demo.blue::rejects"]
        claims = [self.claim(str(i), blue=values) for i, values in enumerate([
            ids, ids[:3], [ids[0], ids[2]], [ids[0], "demo.robot::opens"]])]
        data, _, _ = self.report(label, claims=claims)
        self.assertEqual([r["blue_verdict"] for r in data["rows"]], ["fail", "not_run", "skip", "pass"],
                         msg=label + " order is fail then not_run then skip then pass")

    def test_R08_duplicate_refusal(self):
        label = "[R-08]"
        self.refused(label, "duplicate_test_id", blue=[FIXTURES / "refusal/duplicate.xml"])
        self.refused(label, "duplicate_test_id", blue=[FIXTURES / "blue/robot-xunit.xml", FIXTURES / "blue/robot-xunit.xml"])
        self.refused(label, "duplicate_test_id", green=[FIXTURES / "green", FIXTURES / "green/TEST-Z.xml"])
        data, _, _ = self.report(label, claims=[self.claim(blue=["demo.robot::opens"], green=["demo.robot::opens"])],
                                  blue=[FIXTURES / "blue/robot-xunit.xml"], green=[FIXTURES / "blue/robot-xunit.xml"])
        self.assertEqual(data["rows"][0]["match"], "yes", msg=label + " same id across colors is allowed")

    def test_R09_xml_safety(self):
        label = "[R-09]"
        for name in ("doctype.xml", "entity.xml"):
            with self.subTest(name=name):
                self.refused(label, "xml_declaration_refused", blue=[FIXTURES / "refusal" / name])
        valid = self.work / "declaration.xml"
        valid.write_bytes(b'<!DOCTYPE testsuite [<!ENTITY x "value">]><testsuite/>')
        self.refused(label, "xml_declaration_refused", blue=[valid])
        big = self.work / "big.xml"
        with big.open("wb") as stream:
            stream.seek(20 * 1024 * 1024)
            stream.write(b"!")
        self.refused(label, "file_too_large", blue=[big])
        self.refused(label, "xml_not_well_formed", blue=[FIXTURES / "refusal/malformed.xml"])
        self.refused(label, "bad_test_case", blue=[FIXTURES / "refusal/bad-case.xml"])
        self.refused(label, "bad_test_id", blue=[FIXTURES / "refusal/control-id.xml"])

    def test_R10_unknown_child_refusal(self):
        label = "[R-10]"
        self.refused(label, "unknown_case_child", green=[FIXTURES / "refusal/unknown-child.xml"])
        data, _, _ = self.report(label, claims=[self.claim()])
        self.assertEqual(data["rows"][0]["green_verdict"], "pass", msg=label + " known properties and output children allowed")

    def test_R11_twin_map_rules(self):
        label = "[R-11]"
        self.refused(label, "bad_twin_map", twin=FIXTURES / "refusal/empty-green-map.json")
        base = {"schema": "scala.twin-map/v1", "project": "demo-a", "claims": [self.claim()]}
        invalid = []
        for key, value in [("status", "new"), ("blue_ids", []), ("green_ids", ["x", "x"]),
                           ("blue_ids", [""]), ("green_ids", ["bad\tid"]), ("claim_id", ""),
                           ("claim_id", "bad\x7fid"), ("title", 3), ("layer", "new"),
                           ("in_scope", 1), ("finding_id", "F-1"), ("note", False), ("extra", None)]:
            value_map = copy.deepcopy(base)
            value_map["claims"][0][key] = value
            invalid.append(value_map)
        for status, blue, green, finding in [("blue-only", ["x"], ["y"], None),
                                            ("green-only", ["x"], ["y"], None),
                                            ("expected-fail", [], [], "F-1"),
                                            ("expected-fail", [], ["y"], "")]:
            value_map = copy.deepcopy(base)
            value_map["claims"][0].update(status=status, blue_ids=blue, green_ids=green, finding_id=finding)
            invalid.append(value_map)
        for change in ({"schema": "new"}, {"extra": 1}, {"claims": [self.claim(), self.claim()]}, {"project": ""}):
            invalid.append(dict(base, **change))
        for i, value in enumerate(invalid):
            with self.subTest(invalid=i):
                self.refused(label, "bad_twin_map", twin=self.write_json("bad-map.json", value))
        for layer in ("unit", "integration"):
            self.refused(label, "scope_not_allowed", claims=[self.claim(layer=layer)])
        for expected in (None, True, 3, "text", [1, None], {"v": False}):
            c = self.claim()
            c.update(expected=expected, note="fictional | note")
            data, _, _ = self.report(label, claims=[c])
            self.assertEqual(data["rows"][0]["expected"], expected, msg=label + " expected JSON value carried unchanged")
            self.assertEqual(data["rows"][0]["note"], c["note"], msg=label + " note carried unchanged")

    def test_R12_blue_only_status(self):
        label = "[R-12]"
        data, md, _ = self.report(label, claims=[self.claim("C1", green=[], status="blue-only"),
            self.claim("C2", green=[], status="blue-only", scope=False, layer="unit")])
        self.assertEqual([r["status"] for r in data["rows"]], ["blue-only", "blue-only (stays blue)"],
                         msg=label + " only out-of-scope blue-only stays blue")
        self.assertIn(b"| blue-only |", md, msg=label + " Markdown in-scope status is blue-only")

    def test_R13_parity_and_blockers(self):
        label = "[R-13]"
        data, _, _ = self.report(label, claims=[self.claim("C1", green=[], status="blue-only"), self.claim("C2")])
        self.assertEqual(data["summary"]["blockers"], [{"claim_id": "C1", "code": "blue_only"}],
                         msg=label + " in-scope blue-only blocks parity")
        self.assertFalse(data["summary"]["parity_complete"], msg=label + " blocker makes parity incomplete")
        claims = [self.claim(), self.claim("C2", blue=["demo.blue::rejects"], green=["demo.OpenSpec::rejects"]),
                  self.claim("C3", blue=[], status="green-only"), self.claim("C4", blue=[], status="expected-fail"),
                  self.claim("C5", green=[], status="blue-only", scope=False, layer="unit")]
        data, _, _ = self.report(label, claims=claims)
        self.assertTrue(data["summary"]["parity_complete"], msg=label + " equal pass and fail twins complete criterion 1")
        self.assertEqual(data["summary"]["blockers"], [], msg=label + " excluded statuses do not block")
        data, _, _ = self.report(label, claims=claims[2:])
        self.assertEqual(data["summary"]["blockers"], [{"claim_id": None, "code": "no_in_scope_rows"}],
                         msg=label + " no in-scope twin is a blocker")
        data, _, _ = self.report(label, claims=[self.claim(green=["absent::id"])])
        self.assertEqual(data["summary"]["blockers"], [{"claim_id": "C1", "code": "no_match"}], msg=label + " mismatch blocks")
        data, _, _ = self.report(label, claims=[])
        self.assertFalse(data["summary"]["parity_complete"], msg=label + " empty map is incomplete")

    def test_R14_report_only_exit(self):
        label = "[R-14]"
        data, md, js = self.report(label, claims=[self.claim(green=["absent::id"])])
        self.assertFalse(data["summary"]["parity_complete"], msg=label + " mismatch is reported with exit 0")
        for sentence in (b"criterion 1 for one run only", b"not a cutover decision", b"owner's written approval"):
            self.assertIn(sentence, md, msg=label + " Markdown states the report limit")
            self.assertIn(sentence, js, msg=label + " JSON states the report limit")

    def test_R15_run_record(self):
        label = "[R-15]"
        data, md, _ = self.report(label, claims=[self.claim()])
        self.assertEqual(data["rows"][0]["image"], self.run_record["image"], msg=label + " image is system-under-test image")
        self.assertEqual(data["rows"][0]["tree"], self.run_record["tree"], msg=label + " tree from run record")
        self.assertEqual(data["run"], self.run_record, msg=label + " full run record retained")
        for key in ("blue_runner_image", "green_runner_image"):
            self.assertIn(self.run_record[key].encode(), md, msg=label + " both runner images in run line")
        invalid = [dict(self.run_record, extra=1), dict(self.run_record, schema="new")]
        for key in self.run_record:
            missing = dict(self.run_record)
            del missing[key]
            invalid.append(missing)
        for value in ("", "has space", "bad\tvalue", "bad\x7fvalue", "x" * 201, 3):
            invalid.append(dict(self.run_record, image=value))
        for i, record in enumerate(invalid):
            with self.subTest(record=i):
                self.refused(label, "bad_run_record", record=self.write_json("bad-run-record.json", record))
        self.refused(label, "project_mismatch", record=self.write_json("other-run-record.json", dict(self.run_record, project="demo-b")))

    def test_R16_kill_sets(self):
        label = "[R-16]"
        data, md, _ = self.report(label, claims=[self.claim()], matrix=FIXTURES / "kill-matrix.json")
        row = data["rows"][0]
        self.assertEqual(row["blue_kills"], ["MX-1", "MX-2"], msg=label + " void and survived do not count as killed")
        self.assertEqual(row["green_kills"], ["MX-1", "MX-3"], msg=label + " green-only kills count; void does not")
        self.assertEqual(row["missing_green_kills"], ["MX-2"], msg=label + " twin gap uses shared mutants only")
        self.assertEqual(data["summary"]["kill_gaps"], ["C1"], msg=label + " gap claim listed")
        self.assertTrue(data["summary"]["parity_complete"], msg=label + " kill gap does not judge criterion 1")
        self.assertIn(b"blue: MX-1, MX-2; green: MX-1, MX-3", md, msg=label + " mutants cell lists kills")
        source = json.loads((FIXTURES / "kill-matrix.json").read_text(encoding="utf-8"))
        self.assertEqual(data["kill_matrix"], sorted(source["rows"], key=lambda r: (r["mutant_id"], r["color"], r["test_id"])),
                         msg=label + " kill rows copied and sorted")
        data, md, _ = self.report(label, claims=[self.claim()])
        self.assertEqual(data["rows"][0]["blue_kills"], [], msg=label + " absent matrix has empty kill fields")
        self.assertEqual(data["kill_matrix"], [], msg=label + " absent matrix has no rows")
        self.assertFalse(data["summary"]["kill_matrix_given"], msg=label + " absent matrix recorded")
        self.assertIn(b"| - | twin |", md, msg=label + " absent matrix cell is a dash")
        for change in ({"mutant_id": "unknown"}, {"verdict": "new"}, {"color": "new"}, {"extra": 1},
                       {"mutant_id": "MX-3", "color": "blue"}):
            value = copy.deepcopy(source)
            value["rows"][0].update(change)
            self.refused(label, "bad_kill_matrix", matrix=self.write_json("bad-matrix.json", value))

    def test_R17_kill_matrix_same_run(self):
        label = "[R-17]"
        self.refused(label, "kill_matrix_other_run", matrix=FIXTURES / "refusal/other-run-matrix.json")
        value = json.loads((FIXTURES / "kill-matrix.json").read_text(encoding="utf-8"))
        value["rows"][0]["image"] = "sha256:9999999999999999"
        self.refused(label, "kill_matrix_other_run", matrix=self.write_json("other-image-matrix.json", value))

    def test_R18_markdown_golden(self):
        label = "[R-18]"
        data, md, _ = self.report(label, matrix=FIXTURES / "kill-matrix.json")
        self.assertEqual(md, (FIXTURES / "golden/parity.md").read_bytes(), msg=label + " Markdown bytes match frozen golden")
        ids = [r["claim_id"] for r in data["rows"]]
        self.assertEqual(ids, sorted(ids), msg=label + " rows in code-point order")
        self.assertIn(b"opens\\|page<br>demo.robot::opens", md, msg=label + " pipe escaped; multiple ids joined with br")
        self.assertNotIn(b"\r", md, msg=label + " Markdown has LF line ends")
        claims = [self.claim(cid) for cid in ("é", "a", "Z", "A")]
        data, _, _ = self.report(label, claims=claims)
        self.assertEqual([r["claim_id"] for r in data["rows"]], ["A", "Z", "a", "é"], msg=label + " Unicode code-point order")

    def test_R19_json_golden_and_counts(self):
        label = "[R-19]"
        data, _, js = self.report(label, matrix=FIXTURES / "kill-matrix.json")
        self.assertEqual(data["summary"]["status_counts"]["twin"], 7, msg=label + " twin count excludes expected-fail")
        self.assertEqual(js, (FIXTURES / "golden/parity.json").read_bytes(), msg=label + " JSON bytes match frozen golden")
        summary = data["summary"]
        self.assertEqual(summary["row_count"], 13, msg=label + " row count")
        self.assertEqual(summary["status_counts"], {"twin": 7, "green-only": 2, "blue-only": 2, "expected-fail": 2}, msg=label + " all status counts")
        self.assertEqual(summary["match_yes"], 4, msg=label + " equal pass and fail rows match")
        self.assertEqual(summary["in_scope_rows"], 9, msg=label + " all in-scope statuses counted")
        self.assertEqual(summary["kill_gaps"], ["DA-C1"], msg=label + " kill gaps only twin rows")
        self.assertEqual(list(data), ["schema", "project", "run", "inputs", "rows", "summary", "kill_matrix"], msg=label + " fixed top-level key order")
        self.assertEqual(js, (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode(), msg=label + " fixed JSON encoding")

    def test_R20_no_overwrite_and_cleanup(self):
        label = "[R-20]"
        args, md, js = self.args()
        md.write_bytes(b"existing fictional report\n")
        result = self.invoke(args)
        self.assertEqual(result.returncode, 2, msg=label + " existing output is refused")
        self.assertIn("parity: refused output_exists:", result.stderr, msg=label + " no-overwrite refusal code")
        self.assertEqual(md.read_bytes(), b"existing fictional report\n", msg=label + " existing output preserved")
        self.assertFalse(js.exists(), msg=label + " second output not left")
        args, md, js = self.args()
        js.write_bytes(b"existing JSON\n")
        result = self.invoke(args)
        self.assertEqual(result.returncode, 2, msg=label + " second output existence refused")
        self.assertFalse(md.exists(), msg=label + " first output cleaned after second refusal")
        self.assertEqual(js.read_bytes(), b"existing JSON\n", msg=label + " second output preserved")
        self.refused(label, "bad_test_case", blue=[FIXTURES / "refusal/bad-case.xml"])
        for args_extra in (["--unknown"], []):
            result = self.invoke(args_extra)
            self.assertEqual(result.returncode, 2, msg=label + " bad arguments exit 2")
            self.assertTrue(result.stderr.startswith("parity: refused bad_arguments: "), msg=label + " argparse usage suppressed")
            self.assertEqual(len(result.stderr.splitlines()), 1, msg=label + " argument refusal is one line")
        self.refused(label, "input_missing", blue=[self.work / "missing.xml"])
        for which in ("twin", "record", "matrix"):
            bad = self.work / "invalid.json"
            bad.write_text('{"broken":', encoding="utf-8")
            self.refused(label, "bad_json", **{which: bad})
        args, md, js = self.args()
        args[args.index("--out-json") + 1] = str(md)
        result = self.invoke(args)
        self.assertEqual(result.returncode, 2, msg=label + " same output paths refused")
        self.assertFalse(md.exists() or js.exists(), msg=label + " same output paths leave nothing")
        args, md, js = self.args()
        blocked = self.work / "missing-parent" / "parity.json"
        args[args.index("--out-json") + 1] = str(blocked)
        result = self.invoke(args)
        self.assertEqual(result.returncode, 2, msg=label + " output write failure is refusal")
        self.assertFalse(md.exists() or blocked.exists(), msg=label + " first output cleaned on write failure")

    def test_R21_input_names_no_paths(self):
        label = "[R-21]"
        data, md, js = self.report(label, matrix=FIXTURES / "kill-matrix.json")
        for entry in data["inputs"]:
            self.assertEqual(entry["name"], Path(entry["name"]).name, msg=label + " input name is base name only")
            self.assertRegex(entry["sha256"], r"^sha256:[0-9a-f]{16}$", msg=label + " input digest has 16 hex characters")
        pairs = [(i["color"], i["name"]) for i in data["inputs"]]
        self.assertEqual(pairs, sorted(pairs), msg=label + " inputs sorted by color then name")
        for path in (str(HERE), str(self.work)):
            self.assertNotIn(path.encode(), md + js, msg=label + " no absolute input or output path in reports")
        self.assertEqual(len(data["inputs"]), 8, msg=label + " all XML and JSON input files listed")


if __name__ == "__main__":
    unittest.main(verbosity=2)

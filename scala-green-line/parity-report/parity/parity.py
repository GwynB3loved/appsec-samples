"""Write a deterministic, report-only blue/green JUnit parity table."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys
import unicodedata
import xml.etree.ElementTree as ET

MAX_XML_BYTES = 20 * 1024 * 1024
OUTSIDE_LAYERS = {"black-box", "acceptance", "browser", "generated"}
LAYERS = OUTSIDE_LAYERS | {"unit", "integration"}
STATUSES = ("twin", "green-only", "blue-only", "expected-fail")
CASE_CHILDREN = {"failure", "error", "skipped", "system-out", "system-err", "properties"}
STATEMENT = ("This is criterion 1 for one run only; it is not a cutover decision; "
             "cutover needs the owner's written approval.")
RUN_KEYS = ("schema", "project", "tree", "image", "blue_runner_image", "green_runner_image")
KILL_ROW_KEYS = ("mutant_id", "mutant_digest", "tree", "image", "color", "test_id", "verdict")


class Refusal(Exception):
    def __init__(self, code, detail):
        self.code = code
        self.detail = detail
        super().__init__(code)


def refuse(code, detail):
    raise Refusal(code, detail)


def has_control(value):
    return any(unicodedata.category(char) == "Cc" for char in value)


def valid_id(value):
    return isinstance(value, str) and bool(value) and not has_control(value)


def run_id(value):
    return valid_id(value) and len(value) <= 200 and not any(c.isspace() for c in value)


def keys_are(value, required, optional=()):
    return isinstance(value, dict) and set(required) <= value.keys() <= set(required) | set(optional)


def read_bytes(path, limit=None):
    try:
        with path.open("rb") as stream:
            return stream.read() if limit is None else stream.read(limit + 1)
    except FileNotFoundError:
        refuse("input_missing", "input_path_missing")
    except OSError:
        refuse("bad_arguments", "input_not_readable")


def input_entry(color, path, data):
    return {"color": color, "name": path.name, "sha256": "sha256:" + hashlib.sha256(data).hexdigest()[:16]}


def reject_constant(value):
    raise ValueError("non_json_number")


def read_json(path, role, inputs):
    data = read_bytes(path)
    try:
        value = json.loads(data, parse_constant=reject_constant)
    except (ValueError, UnicodeError, RecursionError):
        refuse("bad_json", "invalid_" + role.replace("-", "_"))
    inputs.append(input_entry(role, path, data))
    return value


def validate_twin_map(value):
    required = ("claim_id", "title", "layer", "in_scope", "status", "blue_ids", "green_ids", "finding_id")
    if not keys_are(value, ("schema", "project", "claims")) or value["schema"] != "scala.twin-map/v1":
        refuse("bad_twin_map", "map_keys_or_schema")
    if not run_id(value["project"]) or not isinstance(value["claims"], list):
        refuse("bad_twin_map", "map_project_or_claims")
    claim_ids = set()
    for claim in value["claims"]:
        if not keys_are(claim, required, ("expected", "note")):
            refuse("bad_twin_map", "claim_keys")
        if not valid_id(claim["claim_id"]) or claim["claim_id"] in claim_ids:
            refuse("bad_twin_map", "claim_id")
        claim_ids.add(claim["claim_id"])
        if not isinstance(claim["title"], str) or not isinstance(claim["layer"], str) or claim["layer"] not in LAYERS:
            refuse("bad_twin_map", "claim_title_or_layer")
        if type(claim["in_scope"]) is not bool:
            refuse("bad_twin_map", "claim_scope_type")
        if claim["in_scope"] and claim["layer"] not in OUTSIDE_LAYERS:
            refuse("scope_not_allowed", "inside_layer_in_scope")
        for key in ("blue_ids", "green_ids"):
            ids = claim[key]
            if not isinstance(ids, list) or not all(valid_id(test_id) for test_id in ids) or len(set(ids)) != len(ids):
                refuse("bad_twin_map", "claim_test_ids")
        if "note" in claim and not isinstance(claim["note"], str):
            refuse("bad_twin_map", "claim_note")
        status = claim["status"]
        if not isinstance(status, str) or status not in STATUSES:
            refuse("bad_twin_map", "claim_status")
        blue, green = claim["blue_ids"], claim["green_ids"]
        if status == "twin" and not (blue and green):
            refuse("bad_twin_map", "twin_needs_both_colors")
        if status == "blue-only" and not (blue and not green):
            refuse("bad_twin_map", "blue_only_ids")
        if status == "green-only" and not (green and not blue):
            refuse("bad_twin_map", "green_only_ids")
        if status == "expected-fail":
            if not green or not isinstance(claim["finding_id"], str) or not claim["finding_id"]:
                refuse("bad_twin_map", "expected_fail_needs_finding_and_green")
        elif claim["finding_id"] is not None:
            refuse("bad_twin_map", "finding_only_for_expected_fail")
    return value


def validate_run(value, project):
    if not keys_are(value, RUN_KEYS) or value["schema"] != "scala.parity-run/v1":
        refuse("bad_run_record", "run_keys_or_schema")
    if not all(run_id(value[key]) for key in RUN_KEYS):
        refuse("bad_run_record", "run_id")
    if value["project"] != project:
        refuse("project_mismatch", "map_and_run_projects_differ")
    return {key: value[key] for key in RUN_KEYS}


def validate_kill_matrix(value, run):
    if not keys_are(value, ("schema", "mutants", "rows")) or value["schema"] != "scala.kill-matrix/v1":
        refuse("bad_kill_matrix", "matrix_keys_or_schema")
    if not isinstance(value["mutants"], list) or not isinstance(value["rows"], list):
        refuse("bad_kill_matrix", "matrix_lists")
    seen_by = {}
    for mutant in value["mutants"]:
        if not keys_are(mutant, ("mutant_id", "seen_by")):
            refuse("bad_kill_matrix", "mutant_keys")
        if not valid_id(mutant["mutant_id"]) or mutant["mutant_id"] in seen_by or mutant["seen_by"] not in ("both", "green"):
            refuse("bad_kill_matrix", "mutant_id_or_seen_by")
        seen_by[mutant["mutant_id"]] = mutant["seen_by"]
    rows = []
    for row in value["rows"]:
        if not keys_are(row, KILL_ROW_KEYS):
            refuse("bad_kill_matrix", "matrix_row_keys")
        if not all(valid_id(row[key]) for key in KILL_ROW_KEYS):
            refuse("bad_kill_matrix", "matrix_row_id")
        if row["mutant_id"] not in seen_by or row["color"] not in ("blue", "green") or row["verdict"] not in ("killed", "survived", "void"):
            refuse("bad_kill_matrix", "matrix_row_values")
        if row["color"] == "blue" and seen_by[row["mutant_id"]] == "green":
            refuse("bad_kill_matrix", "green_only_mutant_has_blue_row")
        if row["tree"] != run["tree"] or row["image"] != run["image"]:
            refuse("kill_matrix_other_run", "matrix_tree_or_image_differs")
        rows.append({key: row[key] for key in KILL_ROW_KEYS})
    return seen_by, sorted(rows, key=lambda row: (row["mutant_id"], row["color"], row["test_id"]))


def xml_paths(arguments):
    paths = []
    for argument in arguments:
        path = Path(argument)
        if not path.exists():
            refuse("input_missing", "xml_path_missing")
        if path.is_dir():
            try:
                files = sorted((p for p in path.glob("*.xml") if p.is_file()), key=lambda p: p.name)
            except OSError:
                refuse("bad_arguments", "folder_not_readable")
            if not files:
                refuse("empty_folder", "no_direct_xml_files")
            paths.extend(files)
        else:
            paths.append(path)
    return paths


def read_results(arguments, color, inputs):
    results = {}
    for path in xml_paths(arguments):
        data = read_bytes(path, MAX_XML_BYTES)
        if len(data) > MAX_XML_BYTES:
            refuse("file_too_large", "xml_over_20_mib")
        if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
            refuse("xml_declaration_refused", "doctype_or_entity")
        try:
            root = ET.fromstring(data)
        except (ET.ParseError, ValueError, LookupError):
            refuse("xml_not_well_formed", "xml_parse_failed")
        if root.tag not in ("testsuites", "testsuite"):
            refuse("xml_not_well_formed", "unsupported_junit_root")
        for suite in root.iter("testsuite"):
            for case in suite.findall("testcase"):
                if "classname" not in case.attrib or "name" not in case.attrib:
                    refuse("bad_test_case", "classname_and_name_required")
                test_id = case.attrib["classname"] + "::" + case.attrib["name"]
                if has_control(test_id):
                    refuse("bad_test_id", "control_character_in_id")
                children = {child.tag for child in case}
                if children - CASE_CHILDREN:
                    refuse("unknown_case_child", "case_child_not_in_allowlist")
                if test_id in results:
                    refuse("duplicate_test_id", "test_id_repeated_in_color")
                if "failure" in children or "error" in children:
                    verdict = "fail"
                elif "skipped" in children:
                    verdict = "skip"
                else:
                    verdict = "pass"
                results[test_id] = verdict
        inputs.append(input_entry(color, path, data))
    return results


def claim_verdict(ids, results):
    if not ids:
        return "not_run"
    values = [results.get(test_id, "not_run") for test_id in ids]
    return next(verdict for verdict in ("fail", "not_run", "skip", "pass") if verdict in values)


def kills_for(ids, color, kill_rows):
    return sorted({row["mutant_id"] for row in kill_rows
                   if row["color"] == color and row["test_id"] in ids and row["verdict"] == "killed"})


def build_report(twin_map, run, blue, green, inputs, seen_by, kill_rows, matrix_given):
    claims = sorted(twin_map["claims"], key=lambda claim: claim["claim_id"])
    rows, blockers = [], []
    for claim in claims:
        blue_verdict = claim_verdict(claim["blue_ids"], blue)
        green_verdict = claim_verdict(claim["green_ids"], green)
        match = "yes" if blue_verdict == green_verdict and blue_verdict not in ("skip", "not_run") else "no"
        blue_kills = kills_for(claim["blue_ids"], "blue", kill_rows)
        green_kills = kills_for(claim["green_ids"], "green", kill_rows)
        missing = sorted(m for m in blue_kills if seen_by[m] == "both" and m not in green_kills) if claim["status"] == "twin" else []
        status = "blue-only (stays blue)" if claim["status"] == "blue-only" and not claim["in_scope"] else claim["status"]
        row = {"claim_id": claim["claim_id"], "title": claim["title"], "layer": claim["layer"],
               "in_scope": claim["in_scope"], "blue_ids": claim["blue_ids"], "green_ids": claim["green_ids"],
               "tree": run["tree"], "image": run["image"], "blue_verdict": blue_verdict,
               "green_verdict": green_verdict, "match": match, "blue_kills": blue_kills,
               "green_kills": green_kills, "missing_green_kills": missing, "status": status,
               "finding_id": claim["finding_id"]}
        for key in ("expected", "note"):
            if key in claim:
                row[key] = claim[key]
        rows.append(row)
        if claim["in_scope"]:
            if claim["status"] == "twin" and match == "no":
                blockers.append({"claim_id": claim["claim_id"], "code": "no_match"})
            if claim["status"] == "blue-only":
                blockers.append({"claim_id": claim["claim_id"], "code": "blue_only"})
    if not any(c["in_scope"] and c["status"] == "twin" for c in claims):
        blockers.append({"claim_id": None, "code": "no_in_scope_rows"})
    status_counts = {status: sum(c["status"] == status for c in claims) for status in STATUSES}
    summary = {"row_count": len(rows), "status_counts": status_counts,
               "match_yes": sum(row["match"] == "yes" for row in rows),
               "in_scope_rows": sum(c["in_scope"] for c in claims), "blockers": blockers,
               "parity_complete": not blockers, "kill_matrix_given": matrix_given,
               "kill_gaps": [row["claim_id"] for row in rows if row["missing_green_kills"]],
               "statement": STATEMENT}
    return {"schema": "scala.parity/v1", "project": twin_map["project"], "run": run,
            "inputs": sorted(inputs, key=lambda item: (item["color"], item["name"], item["sha256"])),
            "rows": rows, "summary": summary, "kill_matrix": kill_rows}


def cell(value):
    return str(value).replace("|", "\\|")


def markdown(report):
    run, summary = report["run"], report["summary"]
    lines = ["# Parity: " + cell(report["project"]), "",
             "Run: " + "; ".join(key + " " + cell(run[key]) for key in ("tree", "image", "blue_runner_image", "green_runner_image")), "",
             "| claim_id | blue_ids | green_ids | tree | image | blue_verdict | green_verdict | match | mutants | status |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for row in report["rows"]:
        mutants = ("blue: " + ", ".join(row["blue_kills"]) + "; green: " + ", ".join(row["green_kills"])) if summary["kill_matrix_given"] else "-"
        values = [cell(row["claim_id"]), "<br>".join(cell(i) for i in row["blue_ids"]),
                  "<br>".join(cell(i) for i in row["green_ids"]), cell(row["tree"]), cell(row["image"]),
                  row["blue_verdict"], row["green_verdict"], row["match"], cell(mutants), row["status"]]
        lines.append("| " + " | ".join(values) + " |")
    lines.extend(["", "Summary: rows " + str(summary["row_count"]) + "; " +
                  "; ".join(status + " " + str(summary["status_counts"][status]) for status in STATUSES) +
                  "; match yes " + str(summary["match_yes"]) + "; in-scope rows " + str(summary["in_scope_rows"]) + ".",
                  "Parity complete: " + str(summary["parity_complete"]).lower() + ".",
                  "Blockers: " + ("; ".join((cell(b["claim_id"]) + ": " if b["claim_id"] is not None else "") + b["code"] for b in summary["blockers"]) or "none") + ".",
                  "Kill matrix given: " + str(summary["kill_matrix_given"]).lower() + "; kill gaps: " +
                  (", ".join(cell(i) for i in summary["kill_gaps"]) or "none") + ".", "", STATEMENT])
    return "\n".join(lines) + "\n"


def write_outputs(md_path, json_path, md_bytes, json_bytes):
    if md_path.resolve() == json_path.resolve():
        refuse("bad_arguments", "outputs_must_differ")
    created = []
    try:
        with ExitStack() as stack:
            streams = []
            for path in (md_path, json_path):
                stream = stack.enter_context(path.open("xb"))
                streams.append(stream)
                created.append(path)
            for stream, data in zip(streams, (md_bytes, json_bytes)):
                stream.write(data)
    except OSError as error:
        for path in created:
            path.unlink()
        if isinstance(error, FileExistsError):
            refuse("output_exists", "output_path_exists")
        refuse("bad_arguments", "outputs_not_writable")


class Arguments(argparse.ArgumentParser):
    def error(self, message):
        refuse("bad_arguments", "missing_or_unknown_option")


def main(argv=None):
    parser = Arguments(add_help=False, allow_abbrev=False)
    parser.add_argument("--blue", action="append", required=True)
    parser.add_argument("--green", action="append", required=True)
    for name in ("twin-map", "run-record", "out-md", "out-json"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--kill-matrix")
    try:
        args = parser.parse_args(argv)
        inputs = []
        twin_map = validate_twin_map(read_json(Path(args.twin_map), "twin-map", inputs))
        run = validate_run(read_json(Path(args.run_record), "run-record", inputs), twin_map["project"])
        seen_by, kill_rows = ({}, []) if args.kill_matrix is None else validate_kill_matrix(
            read_json(Path(args.kill_matrix), "kill-matrix", inputs), run)
        blue = read_results(args.blue, "blue", inputs)
        green = read_results(args.green, "green", inputs)
        report = build_report(twin_map, run, blue, green, inputs, seen_by, kill_rows, args.kill_matrix is not None)
        md_bytes = markdown(report).encode("utf-8")
        json_bytes = (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        write_outputs(Path(args.out_md), Path(args.out_json), md_bytes, json_bytes)
        return 0
    except Refusal as error:
        sys.stderr.write("parity: refused " + error.code + ": " + error.detail + "\n")
        return 2
    except OSError:
        sys.stderr.write("parity: refused bad_arguments: path_not_usable\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())

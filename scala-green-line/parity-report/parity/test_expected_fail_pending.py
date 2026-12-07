"""Independent-review addition: a pending expected-fail row must not block criterion 1."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import tempfile
import unittest


def _no_socket(*args, **kwargs):
    raise RuntimeError("network_disabled_in_tests")


socket.socket = socket.create_connection = _no_socket


def _guard(target, root):
    target=Path(target)
    if ".." in target.parts or os.path.commonpath((os.path.realpath(root),os.path.realpath(target)))!=os.path.realpath(root):
        raise ValueError("outside_scratch_refused")
    return Path(os.path.realpath(target))


class PendingExpectedFailTests(unittest.TestCase):
    def test_expected_fail_pending_does_not_block(self):
        label="[C2-expected-skip] "
        scratch=Path(os.path.realpath(os.environ["TMPDIR"]))
        with tempfile.TemporaryDirectory(prefix="pending-",dir=scratch) as directory:
            work=_guard(directory,scratch)
            def put(name,text):
                path=_guard(work/name,work)
                path.write_text(text,encoding="utf-8")
                return str(path)
            blue=put("blue.xml",'<testsuite><testcase classname="B" name="base"/></testsuite>')
            green=put("green.xml",'<testsuite><testcase classname="G" name="base"/><testcase classname="G" name="pending"><skipped/></testcase></testsuite>')
            rows=[dict(claim_id="C-base",title="fictional base",layer="acceptance",in_scope=True,status="twin",blue_ids=["B::base"],green_ids=["G::base"],finding_id=None),
                  dict(claim_id="C-pending",title="fictional pending",layer="generated",in_scope=True,status="expected-fail",blue_ids=[],green_ids=["G::pending"],finding_id="F-C9")]
            twin=put("map.json",json.dumps(dict(schema="scala.twin-map/v1",project="demo-c",claims=rows)))
            record=put("run-record.json",json.dumps(dict(schema="scala.parity-run/v1",project="demo-c",tree="sha256:0123456789abcdef",image="sha256:123456789abcdef0",blue_runner_image="sha256:23456789abcdef01",green_runner_image="sha256:3456789abcdef012")))
            tool=Path(os.environ.get("PARITY_TOOL",str(Path(__file__).parent/"parity.py")))
            spec=importlib.util.spec_from_file_location("pending_parity",tool)
            parity=importlib.util.module_from_spec(spec);spec.loader.exec_module(parity)
            md=_guard(work/"parity.md",work);js=_guard(work/"parity.json",work)
            stderr=io.StringIO()
            with contextlib.redirect_stderr(stderr):
                rc=parity.main(["--blue",blue,"--green",green,"--twin-map",twin,"--run-record",record,"--out-md",str(md),"--out-json",str(js)])
            self.assertEqual((rc,stderr.getvalue()),(0,""),label+"report exits zero")
            report=json.loads(js.read_text())
            pending=report["rows"][1]
            self.assertEqual((pending["status"],pending["green_verdict"],pending["match"]),("expected-fail","skip","no"),label+"pending cells")
            self.assertEqual(report["summary"]["blockers"],[],label+"expected-fail skip adds no blocker")
            self.assertTrue(report["summary"]["parity_complete"],label+"matching twin remains complete")
            self.assertTrue(md.exists(),label+"both reports written")


if __name__=="__main__":unittest.main(verbosity=2)

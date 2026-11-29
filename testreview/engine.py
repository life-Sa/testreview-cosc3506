"""Runs trusted catalog fixtures in temporary subprocess working directories."""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from importlib.metadata import version
from fixtures.catalog import CATALOG, FIXTURES


@dataclass
class TestRun:
    fixture_id: str
    suite: str
    variant: str
    status: str
    duration_seconds: float
    exit_code: int | None
    stdout: str
    stderr: str
    coverage: dict | None = None


@dataclass
class Report:
    id: str
    created_at: str
    environment: dict
    source_sha256: str
    configuration: dict
    summary: dict
    fixtures: list

    def to_dict(self):
        return asdict(self)


def source_digest():
    payload = [f.to_dict() for f in FIXTURES]
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def classify(exit_code, stdout="", stderr=""):
    if exit_code == 0:
        return "survived"
    # pytest exit 1 also covers fixture/setup errors. Count assertion failures only.
    if exit_code == 1 and "AssertionError" in stdout and "ERROR " not in stdout:
        return "killed"
    return "invalid"


def run_once(fixture, suite, fault=None, timeout=10, measure=True):
    if timeout <= 0:
        raise ValueError("Timeout must be positive")
    code = fixture.code
    if fault:
        if code.count(fault.old) != 1:
            return TestRun(fixture.id,suite,fault.id,"invalid",0,None,"","Mutation target not unique")
        code = code.replace(fault.old, fault.new, 1)
    tests = "import pytest\nfrom subject import subject\n\n"
    for i,(value,expected) in enumerate(fixture.cases(suite)):
        tests += f"def test_case_{i}():\n    assert subject({value!r}) == {expected!r}\n\n"
    start=time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="testreview-") as work:
        root=Path(work)
        (root/"subject.py").write_text(code,encoding="utf-8")
        (root/"test_subject.py").write_text(tests,encoding="utf-8")
        command=[sys.executable,"-m","coverage","run","--branch","--source=subject","-m","pytest","-q","-p","no:cacheprovider","test_subject.py"] if measure else [sys.executable,"-m","pytest","-q","-p","no:cacheprovider","test_subject.py"]
        env=os.environ.copy();env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"]="1";env["PYTHONIOENCODING"]="utf-8"
        # Preserve PYTHONPATH only to support an explicitly configured local environment.
        try:
            proc=subprocess.run(command,cwd=root,env=env,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
        except subprocess.TimeoutExpired as e:
            return TestRun(fixture.id,suite,fault.id if fault else "correct","timeout",round(time.perf_counter()-start,4),None,str(e.stdout or ""),str(e.stderr or ""))
        cov=None
        if measure and proc.returncode==0:
            export=subprocess.run([sys.executable,"-m","coverage","json","-o","coverage.json"],cwd=root,env=env,capture_output=True,text=True,timeout=timeout)
            if export.returncode!=0:
                return TestRun(fixture.id,suite,"correct","invalid",round(time.perf_counter()-start,4),export.returncode,proc.stdout,export.stderr)
            raw=json.loads((root/"coverage.json").read_text())
            item=next(v for k,v in raw["files"].items() if k.endswith("subject.py"))
            stats=item["summary"]
            cov={"covered_lines":stats["covered_lines"],"num_statements":stats["num_statements"],"covered_branches":stats["covered_branches"],"num_branches":stats["num_branches"],"missing_lines":item["missing_lines"],"missing_branches":item.get("missing_branches",[])}
        status=classify(proc.returncode,proc.stdout,proc.stderr)
        if fault is None and status=="survived":status="passed"
        return TestRun(fixture.id,suite,fault.id if fault else "correct",status,round(time.perf_counter()-start,4),proc.returncode,proc.stdout,proc.stderr,cov)


def validate_fault(fixture,fault):
    """Check a published requirement witness independently of either test suite."""
    if fixture.code.count(fault.old)!=1:return False
    try:
        a={};b={};exec(fixture.code,a);exec(fixture.code.replace(fault.old,fault.new,1),b)
        return a["subject"](fault.witness)==fault.expected and b["subject"](fault.witness)!=fault.expected
    except Exception:
        return False


def evaluate(fixture_ids=None,repeats=5,timeout=10):
    ids=list(CATALOG) if fixture_ids is None else list(dict.fromkeys(fixture_ids))
    if not ids or any(i not in CATALOG for i in ids):raise ValueError("Select catalog fixtures")
    if repeats<1 or repeats>10:raise ValueError("Repeats must be 1-10")
    start=time.perf_counter();results=[]
    summary={}
    for fid in ids:
        f=CATALOG[fid];item={"id":fid,"name":f.name,"requirement":f.requirement,"code":f.code,"baseline_cases":list(f.baseline),"boundary_cases":list(f.boundary),"suites":{}}
        for suite in ("baseline","enhanced"):
            correct=[run_once(f,suite,timeout=timeout,measure=i==0) for i in range(repeats)]
            good=all(x.status=="passed" for x in correct)
            faults=[]
            for fault in f.faults:
                validated=validate_fault(f,fault)
                run=run_once(f,suite,fault,timeout,False) if validated and good else TestRun(fid,suite,fault.id,"invalid",0,None,"","Fault witness or correct-code precondition failed")
                faults.append({"fault":asdict(fault),"witness_validated":validated,"run":asdict(run)})
            item["suites"][suite]={"correct_runs":[asdict(x) for x in correct],"repeat_consistent":len({x.status for x in correct})==1,"all_correct_passed":good,"coverage":correct[0].coverage,"faults":faults}
        results.append(item)
    for suite in ("baseline","enhanced"):
        runs=[v["run"] for f in results for v in f["suites"][suite]["faults"]]
        counts={s:sum(r["status"]==s for r in runs) for s in ("killed","survived","timeout","invalid")}
        den=counts["killed"]+counts["survived"]
        covs=[f["suites"][suite]["coverage"] for f in results]
        complete=all(c is not None for c in covs)
        covs=[c for c in covs if c is not None]
        lines=sum(c["num_statements"] for c in covs);branches=sum(c["num_branches"] for c in covs)
        summary[suite]={**counts,"fault_detection_percent":round(100*counts["killed"]/den,2) if den else None,"line_coverage_percent":round(100*sum(c["covered_lines"] for c in covs)/lines,2) if lines and complete else None,"branch_coverage_percent":round(100*sum(c["covered_branches"] for c in covs)/branches,2) if branches and complete else None,"coverage_complete":complete,"correct_runs":sum(len(f["suites"][suite]["correct_runs"]) for f in results),"correct_passed":sum(r["status"]=="passed" for f in results for r in f["suites"][suite]["correct_runs"])}
    summary["duration_seconds"]=round(time.perf_counter()-start,3)
    return Report(uuid.uuid4().hex[:12],datetime.now(timezone.utc).isoformat(),{"python":platform.python_version(),"platform":platform.platform(),"pytest":version("pytest"),"coverage":version("coverage"),"flask":version("Flask")},source_digest(),{"repeats":repeats,"timeout_seconds":timeout,"fixture_ids":ids,"sampling":"authored purposive threshold fixtures"},summary,results)


def csv_report(data):
    out=io.StringIO();w=csv.writer(out);w.writerow(["fixture","suite","fault","kind","status","duration_seconds","witness"])
    for f in data["fixtures"]:
        for suite,s in f["suites"].items():
            for v in s["faults"]:w.writerow([f["id"],suite,v["fault"]["id"],v["fault"]["kind"],v["run"]["status"],v["run"]["duration_seconds"],repr(v["fault"]["witness"])])
    return out.getvalue()

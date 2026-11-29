import json
from dataclasses import replace
import pytest
from fixtures.catalog import FIXTURES,CATALOG
from testreview.engine import classify,validate_fault,evaluate,run_once,csv_report,source_digest


@pytest.mark.parametrize('fixture',FIXTURES,ids=lambda f:f.id)
def test_requirements_and_fault_witnesses(fixture):
    ns={};exec(fixture.code,ns)
    for value,expected in fixture.cases('enhanced'):assert ns['subject'](value)==expected
    for fault in fixture.faults:assert validate_fault(fixture,fault)


def test_classification_excludes_setup_and_collection_errors():
    assert classify(0)=='survived'
    assert classify(1,'AssertionError')=='killed'
    assert classify(1,'AssertionError\nERROR test_fixture')=='invalid'
    assert classify(2,'SyntaxError')=='invalid'
    assert classify(5,'no tests')=='invalid'


def test_catalog_digest_reproducible():
    assert len(source_digest())==64
    assert source_digest()==source_digest()


def test_integration_shipping_evaluation():
    report=evaluate(['shipping'],repeats=1).to_dict()
    assert report['summary']['baseline']['killed']==1
    assert report['summary']['enhanced']['killed']==2
    assert report['summary']['baseline']['branch_coverage_percent']==100
    assert report['summary']['enhanced']['branch_coverage_percent']==100
    assert len(csv_report(report).splitlines())==5


def test_timeout_is_not_counted_as_killed():
    f=replace(CATALOG['shipping'],code='def subject(value):\n    while True:\n        pass\n')
    assert run_once(f,'baseline',timeout=.05,measure=False).status=='timeout'


def test_missing_fault_target_is_invalid():
    f=CATALOG['shipping'];fault=replace(f.faults[0],old='not present')
    assert run_once(f,'baseline',fault,measure=False).status=='invalid'


def test_selection_and_suite_validation():
    with pytest.raises(ValueError):evaluate(['unknown'])
    with pytest.raises(ValueError):evaluate([])
    with pytest.raises(ValueError):CATALOG['shipping'].cases('wrong')


def test_catalog_is_unchanged_after_run():
    before=source_digest()
    run_once(CATALOG['shipping'],'enhanced',CATALOG['shipping'].faults[0],measure=False)
    assert source_digest()==before


def test_report_totals_match_raw_evidence():
    from pathlib import Path
    path=Path(__file__).parents[1]/'evidence'/'full-run.json'
    if not path.exists():pytest.skip('Full study not generated yet')
    report=json.loads(path.read_text())
    for suite in ['baseline','enhanced']:
        outcomes=[v['run']['status'] for f in report['fixtures'] for v in f['suites'][suite]['faults']]
        for status in ['killed','survived','invalid','timeout']:
            assert report['summary'][suite][status]==outcomes.count(status)
    assert report['source_sha256']==source_digest()

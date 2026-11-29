import argparse
import json
from pathlib import Path
from .engine import evaluate,csv_report


def main():
    p=argparse.ArgumentParser(description="Evaluate the trusted TestReview fixture catalog")
    p.add_argument("--fixture",action="append",help="Catalog id, repeatable; omit for all")
    p.add_argument("--repeats",type=int,default=5)
    p.add_argument("--output",default="evidence/full-run.json")
    args=p.parse_args();report=evaluate(args.fixture,args.repeats).to_dict()
    path=Path(args.output);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,indent=2),encoding="utf-8")
    path.with_suffix('.csv').write_text(csv_report(report),encoding="utf-8")
    print(json.dumps(report["summary"],indent=2));print(path.resolve())


if __name__=="__main__":main()

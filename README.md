# TestReview

A local Python test-quality review prototype for COSC 3506. Compare line/branch coverage with **seeded-fault detection**, then inspect requirement-derived boundary cases.

## Who benefits

- **Student developers:** see a concrete example where all original tests pass and branch coverage is 100%, yet a boundary fault survives.
- **Small Python teams:** inspect a single report linking requirements, inputs, coverage, fault outcomes, raw logs and review notes.

The benefit demonstrated here is an integrated review workflow and a controlled example. We have **not measured productivity gains or production effectiveness**.

## Quick start

Use Python **3.12**. The app binds only to `127.0.0.1:5050`.

### Windows PowerShell

```powershell
git clone https://github.com/life-Sa/testreview-cosc3506.git
cd testreview-cosc3506
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m testreview.app
```

Open **http://127.0.0.1:5050**. No activation script, cloud account or API key is needed.

### macOS / Linux

```sh
git clone https://github.com/life-Sa/testreview-cosc3506.git
cd testreview-cosc3506
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m testreview.app
```

Install dependencies before class. The live demo works offline after installation. This repository is private; collaborators and the instructor need repository access to clone it.

## Demo in two minutes

1. Click **Run shipping demo**. This executes fresh tests, rather than loading the recorded study.
2. Point out unchanged coverage and the increase in detected faults.
3. Inspect the boundary variant: `>= 50` becomes `> 50`. The `$20` and `$60` tests miss the error; the `$50` test detects it.
4. Add a boundary review note and save it. Download the CSV or raw JSON.
5. Return home and click **Open recorded results** for the full study. Explain that this is recorded evidence, not another live run.

The full run may take several minutes. Do not run it during the ten-minute talk.

## Reproduce evidence

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m testreview.cli --repeats 5 --output evidence/new-run.json
```

For a fast single-fixture run:

```powershell
.\.venv\Scripts\python.exe -m testreview.cli --fixture shipping --repeats 1 --output evidence/shipping.json
```

On macOS/Linux replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`. To update the app's recorded evidence, explicitly write to `evidence/full-run.json`.

## Project structure

```text
fixtures/catalog.py       12 authored specifications, cases and 24 fault variants
testreview/engine.py      Temporary execution, coverage, classification and reports
testreview/storage.py     SQLite run history and per-fixture review notes
testreview/app.py         Flask routes and local interface
testreview/cli.py         Reproducible batch evaluation and CSV export
testreview/templates/     Escaped HTML views
tests/                   Automated product tests
evidence/                Measured study, raw stdout/stderr and fixture hash
docs/                    UML, evaluation protocol and demo guidance
.github/workflows/        CI test configuration
```

## Experimental protocol

Each of 12 small pure functions has two original cases that exercise both outcomes and one additional equality case derived from its requirement. Two faults are seeded per function: a threshold-boundary change and an output change. A separate requirement witness confirms the fault is non-equivalent before it is evaluated. This automated witness check **does not constitute independent human review**.

The full study performs 5 correct-code repetitions per suite and fixture (120 runs), plus one execution of each fault against each suite (48 runs). The total is **168 test subprocesses**, plus coverage export subprocesses. Original and enhanced coverage are measured on correct implementations. Fault variants run without coverage instrumentation. We use a ten-second timeout per subprocess.

- **Line coverage:** executed statements / executable statements.
- **Branch coverage:** exercised branch destinations / possible branch destinations.
- **Fault detection:** killed / (killed + survived).
- Killed means pytest reports an assertion failure. Collection/setup errors are invalid; timeouts are separate. Invalid or timed-out faults are excluded from the fault-detection denominator.

This is a **purposive teaching dataset**. Boundary faults are selected because the original cases omit equality. A large improvement is expected by construction and must not be generalized to arbitrary repositories or claimed as beating CoverUp. These are our prototype measurements, not the CoverUp paper's results.

## Scope and limits

- Trusted catalog only; no arbitrary uploads, user source code or remote repositories are executed.
- No AI test generator, automatic oracle discovery or claim that coverage proves correctness.
- A temporary directory and timeout are operational controls, not a sandbox for untrusted programs.
- Five passing repetitions do not prove absence of flakiness.
- The local Flask server is a classroom prototype, not an internet-facing production service.
- Functional route tests and an authored dataset do not establish usability for real teams.
- The prototype's fault operators are deliberately limited. It is not a replacement for a general mutation testing tool.

## Design and requirements

See `docs/design.md` for architecture, use case, class and sequence diagrams. See `docs/acceptance.md` for acceptance evidence and limitations. These address the proposal feedback requesting clearer beneficiaries and UML.

## References

1. J. Altmayer Pizzorno and E. D. Berger, “CoverUp: Effective High Coverage Test Generation for Python,” PACMSE, 2025. https://doi.org/10.1145/3729398
2. Coverage.py, branch measurement. https://coverage.readthedocs.io/en/latest/branch.html
3. pytest, assertions. https://docs.pytest.org/en/stable/how-to/assert.html
4. Hypothesis, property-based testing. https://hypothesis.readthedocs.io/en/latest/
5. mutmut, Python mutation testing. https://mutmut.readthedocs.io/en/latest/

## Team and preparation

Kundandeep Kaur, Sajeewan Shanmugasundaram, MD Alamgir Hossain and Prachi Tailor.

Prepared with AI coding assistance. Each member should run the app, review the implementation, explain an assigned component and make genuine contributions before presenting. Do not present suggested responsibilities as a historical contribution record. Student IDs are kept in the submitted report, not in this README.

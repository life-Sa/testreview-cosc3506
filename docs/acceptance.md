# Acceptance and evidence

| Requirement | Implemented behaviour | Evidence / limit |
|---|---|---|
| FR1 Run known pytest tests | Allowlisted fixtures executed in temporary directories | Engine integration test and saved raw logs |
| FR2 Separate metrics and outcomes | Statement/branch counts; killed, survived, invalid, timeout | CSV/JSON, classification and timeout tests |
| FR3 Compare and export | Original/enhanced tables plus HTML, CSV and JSON | Flask route checks and browser demo |
| FR4 Boundary review | Explicit requirement-based equality cases; saved note per fixture/run | Catalog witness checks and note persistence test |
| NFR1 Execution limits | 10-second worker timeout; measured study runtime | Timeout test; local timing only, not a universal SLA |
| NFR2 Original source preserved | Only generated source copies are changed in temporary directories | Source digest and catalog immutability test |
| NFR3 Reproducibility | Versions, fixture SHA-256, configuration, raw outcomes | `evidence/full-run.json` |

The proposal's 30-second coverage-only target applies to the 12-function correct-code pass, not the full repeated mutation experiment. Evaluate measured durations on the recorded environment before claiming this target was met. No multiuser load or production security certification is claimed.

The submitted report distinguishes planned team roles from actual contribution records. The team must verify and document its own contributions before submission.

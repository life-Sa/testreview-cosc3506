# TestReview design

## Architecture

```mermaid
flowchart LR
  U[Student or developer] --> B[Browser interface]
  B --> A[Flask routes]
  A --> E[Evaluation engine]
  C[Trusted fixture catalog] --> E
  E --> W[Temporary worker directories]
  W --> P[pytest and coverage.py]
  P --> E
  E --> R[Report object]
  R --> S[(SQLite RunStore)]
  A --> S
  S --> B
  A --> X[HTML CSV JSON exports]
```

Workers receive trusted source variants and test cases. The engine combines their outcomes; Flask persists the report and renders it. Boundary review notes are stored separately from immutable measured run payloads.

## UML use cases

```mermaid
flowchart LR
  D[Student developer] --- UC1([Run shipping evaluation])
  D --- UC2([Compare suites])
  D --- UC3([Inspect fault evidence])
  D --- UC4([Save boundary review])
  D --- UC5([Export report])
  R[Reviewer or instructor] --- UC2
  R --- UC3
  R --- UC5
  subgraph TestReview system
    UC1
    UC2
    UC3
    UC4
    UC5
    UC6([Reproduce full study])
  end
  D --- UC6
```

No sign-in or cloud actor is needed. Both actors are local users of the prototype.

## UML class diagram

```mermaid
classDiagram
  class Fixture {
    +str id
    +str requirement
    +str code
    +tuple baseline
    +tuple boundary
    +tuple faults
    +cases(suite)
  }
  class FaultVariant {
    +str id
    +str kind
    +str old
    +str new
    +object witness
    +object expected
  }
  class TestRun {
    +str fixture_id
    +str suite
    +str variant
    +str status
    +float duration_seconds
    +dict coverage
  }
  class Report {
    +str id
    +str source_sha256
    +dict environment
    +dict summary
    +list fixtures
    +to_dict()
  }
  class RunStore {
    +save(data)
    +get(id)
    +review(id, fixture, note)
    +reviews(id)
  }
  Fixture "1" *-- "2" FaultVariant : faults
  Fixture "1" --> "many" TestRun : evaluated as
  Report "1" o-- "many" TestRun : serialized results
  RunStore --> Report : stores JSON
```

The report serializes TestRun objects into nested dictionaries; it does not retain live TestRun instances. Evaluation is implemented with module functions (`evaluate` and `run_once`), not a separate service class.

## UML sequence diagram

```mermaid
sequenceDiagram
  actor User
  participant Web as Flask app
  participant Engine as evaluate()
  participant Worker as run_once()
  participant Tools as pytest / coverage
  participant Store as SQLite RunStore
  User->>Web: POST /evaluate + CSRF token
  Web->>Engine: selected fixtures, repeats, timeout
  loop each fixture and suite
    Engine->>Worker: correct implementation + tests
    Worker->>Tools: execute in temporary directory
    Tools-->>Worker: exit code, logs, coverage
    Worker-->>Engine: TestRun
    loop each validated fault
      Engine->>Worker: mutated source + same suite
      Worker->>Tools: run pytest
      Tools-->>Worker: assertion / pass / error
      Worker-->>Engine: classified TestRun
    end
  end
  Engine-->>Web: Report
  Web->>Store: save report JSON
  Web-->>User: redirect to report page
  User->>Web: save boundary review note
  Web->>Store: persist note
```

All work is synchronous in the prototype. A process-level lock prevents simultaneous evaluations in the single local app process. It is not a distributed job queue.

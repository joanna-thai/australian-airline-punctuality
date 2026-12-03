# Architecture

```mermaid
flowchart LR
    subgraph Sources
        B[BITRE On Time Performance<br/>data.gov.au CSV]
        O[OurAirports<br/>airports.csv]
    end
    subgraph Ingest["bench ingest"]
        S[(data/raw/*.csv.gz<br/>+ manifest.json sha256)]
    end
    subgraph Warehouse["bench build (dbt-duckdb, 85 tests)"]
        ST[staging<br/>rename, cast] --> IN[intermediate<br/>canonical airlines,<br/>capped anomalies]
        IN --> MA[marts<br/>facts, dims,<br/>benchmarks]
        SE[seeds<br/>airline_map, airports,<br/>events] --> IN
    end
    subgraph Outputs
        P[(data/marts/*.parquet)]
        F[reports/figures<br/>PNG + SVG]
        D[dashboards/benchmark.html]
        PB[powerbi/GroundTruth.pbip<br/>TMDL + PBIR]
        A[analyses/*.md<br/>with claims]
    end
    V{bench validate<br/>hashes, freshness,<br/>parity, recompute,<br/>claims}
    B --> S
    O --> S
    S --> ST
    MA --> P --> PB
    MA --> F
    MA --> D
    MA --> A
    P --> V
    A --> V
    S --> V
```

## Agentic layer

```mermaid
flowchart TB
    U[User question] --> L[Lead analyst<br/>main session]
    L -->|/refresh-data| DIE[data-ingestion-engineer]
    L -->|/explore-data| DPS[data-profiling-specialist]
    L -->|/write-query| AE[analytics-engineer] --> SPS[sql-performance-specialist]
    L -->|/analyze| DAS[data-analyst-specialist]
    DAS --> SMR[statistical-methods-reviewer]
    DAS --> ADE[aviation-domain-expert]
    L -->|/create-viz /build-dashboard| DVD[data-viz-designer]
    L -->|Power BI| PBD[powerbi-developer]
    DAS & DVD & PBD --> QA[qa-auditor<br/>read-only gate]
    QA -->|PASS| IW[insights-writer] --> OUT[Brief / README]
    QA -->|FAIL| DAS
```

Guard rails enforced by the harness, not by prompts:
- **PreToolUse hook** blocks edits to `data/raw/` (plus a `deny` rule in `.claude/settings.json`).
- **PostToolUse hook** runs ruff / sqlfluff on every edited file and returns errors to the agent.
- **SessionStart hook** reports whether the environment is ready and points to `/onboard`.
- **Claim registry**: every number in `analyses/` is re-executed by `bench validate`.
- **CI** runs the full pipeline on Ubuntu, macOS and Windows from the committed snapshot.

# Architecture

These diagrams describe the demo as it exists in this repository: G2 plus the
G3 cross-file work that is built. Planned G3 pieces are still dashed. They are
text, not screenshots, so they can be reviewed in a diff.

## Level 1, context

Who and what surrounds the system: synthetic feeds go in, Delta tables and a printed report come out, and the data team reads both.

```mermaid
flowchart LR
    team["Retail data team and analysts<br/>read the run report and the tables"]
    feeds["Synthetic feed files<br/>A: two CSV store_pos files<br/>B: one JSON lines ecommerce file"]
    sys["Retail Feed Standardizer<br/>runs in one Docker container"]
    tables["Delta tables on a mounted folder<br/>sales_standard, sales_quarantine, ingest_files"]
    feeds -->|"input files"| sys
    sys -->|"valid, quarantined and control rows"| tables
    sys -->|"printed run report"| team
    team -->|"reads"| tables
```

## Level 2, containers (runnable and storable units)

The runnable unit is one Docker container, and the storable units are the mounted input folder and the Delta tables under the mounted table root.

```mermaid
flowchart TB
    subgraph docker["Docker container, image built from Dockerfile"]
        job["Standardizer job<br/>Python 3.13 and PySpark in local mode, Java 17<br/>python -m retail_feed_standardizer.pipeline"]
        cfg["Feed configs baked into the image<br/>configs/*.json"]
    end
    inp[("Input files<br/>mounted folder /app/data")]
    store[("Delta tables<br/>under the mounted table root")]
    team["Analyst reads the printed report"]
    cfg -->|"mapping and rules"| job
    inp -->|"read on the driver"| job
    job -->|"four appends per accepted file"| store
    job -->|"report"| team
```

## Level 3, components (Python modules, logical not deployable)

The modules and their real imports. The two G3 pieces still to be built are dashed.

```mermaid
flowchart LR
    pipeline["pipeline.py<br/>orchestration and report"]
    fileio["fileio.py<br/>driver read, structure checks"]
    mapping["mapping.py<br/>config, parsing, amounts, dates"]
    validation["validation.py<br/>row rules 1 to 7"]
    identity["identity.py<br/>content hash, in-file and cross-file identity, freeze"]
    control["control.py<br/>STARTED and COMPLETED rows<br/>REJECTED and SKIPPED_REPLAY planned"]
    reconcile["reconcile.py<br/>expected and persisted totals"]
    schemas["schema.py<br/>column definitions"]
    session["spark_session.py<br/>schemas and session"]
    generator["generator.py<br/>fixed fixture text"]
    pyspark["PySpark: Window, functions, types"]
    deltalib["delta-spark: configure_spark_with_delta_pip"]
    pipeline --> control
    pipeline --> fileio
    pipeline --> generator
    pipeline --> identity
    pipeline --> mapping
    pipeline --> reconcile
    pipeline --> session
    pipeline --> validation
    validation --> mapping
    fileio --> mapping
    control --> schemas
    control --> session
    identity --> pyspark
    reconcile --> pyspark
    session --> deltalib
    session --> pyspark
    rejection["structure rejection record<br/>PLANNED G3"]
    replay["replay and partial-state checks<br/>PLANNED G3"]
    rejection -.-> pipeline
    replay -.-> pipeline
    classDef planned stroke-dasharray: 5 5
    class rejection,replay planned
```

## Workflow, one file through the job

The path of one file from the driver read to the printed report, including where it stops and what is written before that point.

```mermaid
flowchart TD
    A["driver reads bytes, computes sha256, decodes UTF-8<br/>fileio.read_source"] --> B{"structure ok?<br/>no BOM or CR byte, CSV header equals config"}
    B -- no --> X["StructureError, job stops<br/>nothing written, no control row today"]
    B -- yes --> E["skip and count blank lines<br/>keep line number and raw text"]
    E --> G["Spark local mode applies the seven row rules<br/>first failure wins, in order:<br/>BAD_RECORD, MISSING_REQUIRED, BAD_TYPE,<br/>NEGATIVE_UNITS, NEGATIVE_VALUE, BAD_CURRENCY, FUTURE_DATE"]
    G --> C["collect validated rows to the driver<br/>as Python dicts"]
    C --> I["in-file identity window over (source_system, record_id)<br/>passing rows only"]
    I --> K["read stored keys for this source<br/>identity.load_standard_keys"]
    K --> L["cross-file identity, reason-null rows only<br/>DUPLICATE_ACROSS_FILES or CONFLICT_ACROSS_FILES"]
    L --> F["freeze the resolved rows in driver memory<br/>identity.freeze"]
    F --> M["resolved rows ready, nothing written yet:<br/>load, or quarantine with its reason<br/>(row-rule, in-file or across-file code)"]
    M --> S1["append STARTED control row"]
    S1 --> S2["append sales_standard"]
    S2 --> S3["append sales_quarantine"]
    S3 --> S4["read both tables back for this run and file"]
    S4 --> R1{"rows_in equals standard plus quarantine?"}
    R1 -- no --> STOP["raise with the check name<br/>STARTED row stays, no COMPLETED row"]
    R1 -- yes --> R2{"per currency: parseable value in equals<br/>loaded plus quarantined parseable?"}
    R2 -- no --> STOP
    R2 -- yes --> S5["append COMPLETED control row"]
    S5 --> REP["print the run report"]
    REP ~~~ ERR
    ERR["Any other error, for example a write or runtime failure,<br/>also stops the job. An error before the COMPLETED append succeeds<br/>can leave partial writes and a STARTED row with no COMPLETED row.<br/>No recovery is claimed."]
```

## Limits shown by the diagrams

- Driver-side read and collect. The resolved rows are collected to the driver a
  second time and frozen, one input file at a time.
- The stored keys of one source are read before each file.
- Four non-atomic appends per accepted file.
- No crash recovery.
- Two runs observed, two-file on 17 Nov and three-file on 18 Nov.

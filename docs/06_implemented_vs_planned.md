# Implemented vs planned

Status is stated as it is on 18 November 2026, after the G3 cross-file work and one three-file run.
Written means the file exists. The status words say whether it was run and tested.

## Written in G1

| Item | File | Status |
| ---- | ---- | ------ |
| Repo folder | the repo folder | Created |
| Ignore rules | .gitignore | Written, not tested |
| Feed A mapping config | configs\feed_a_store_pos.json | Written, not validated |
| Feed B mapping config | configs\feed_b_ecommerce.json | Written, not validated |
| Package marker | src\retail_feed_standardizer\__init__.py | Written, not imported |
| Table column definitions | src\retail_feed_standardizer\schema.py | Written, not imported |
| Fixture generator | src\retail_feed_standardizer\generator.py | Written and executed in the 17 Nov 2026 container run |
| Frozen manifest copy | docs\fixture_manifest.md | Written, copied by hand |
| Business basics | docs\01_business_basics.md | Written |
| Decision log | docs\02_decision_log.md | Written |
| Evidence log | docs\05_evidence_log.md | Written; records the 17 Nov 2026 G2 results |
| This table | docs\06_implemented_vs_planned.md | Written |

## Not created or not run

| Item | Status | Note |
| ---- | ------ | ---- |
| data\ folder | Exists | Holds smoke-001, the G2 run folders g2-001 to g2-003, and the G3 folders g3-001 and g3-002; ignored by Git |
| Feed A fixture file | Exists under data\smoke-001 | Written by the smoke check in the container |
| Feed B fixture file | Exists under data\smoke-001 | Written by the smoke check in the container |
| Any Python execution | Smoke check and G2 containers | The G2 tests and one pipeline run happened in containers on 17 Nov 2026 |
| Any import of the package | Inside containers only | Smoke check and G2 runs; nothing imported on the PC |

## Planned for G2

| Item | Planned file |
| ---- | ------------ |
| Config driven mapping code | src\retail_feed_standardizer\mapping.py |
| Row rules 1 to 7 | src\retail_feed_standardizer\validation.py |
| Control table records and run state | src\retail_feed_standardizer\control.py |
| Reconciliation checks and run report | src\retail_feed_standardizer\reconcile.py |
| Pipeline orchestration | src\retail_feed_standardizer\pipeline.py |
| Spark and Delta writes | Written in spark_session.py and pipeline.py; exercised by the 17 Nov 2026 pipeline run |
| Unit and end to end tests | tests\ |
| Hand computed expected values | tests\expected.py |
| Sample record lineage | docs\03_sample_record_lineage.md |
| Data contracts and failure cases | docs\04_contracts_and_failure_cases.md |

## G3 so far (18 November 2026)

| Item | File | Status |
| ---- | ---- | ------ |
| Cross-file identity, stored-key read, freeze | src\retail_feed_standardizer\identity.py | Written and exercised: 90 tests passed on 18 Nov 2026, one three-file run |
| Three-file default run in file name order | src\retail_feed_standardizer\pipeline.py | Written and exercised: nine report lines on 18 Nov 2026 |
| File 3 fixture | src\retail_feed_standardizer\generator.py, docs\fixture_manifest.md | Written and matched byte for byte in the G3a smoke check |
| Project README with limits | README.md | Updated for G3 |

## Planned for G3, not built

| Item | Planned file |
| ---- | ------------ |
| Replay and SKIPPED_REPLAY | not yet decided |
| Structure rejection, REJECTED row then stop | not yet decided |
| Partial-state detection and recovery | not yet decided |
| Protection for an existing table root | not yet decided |
| Late-arrival order test | tests\ |
| Walkthrough | docs\07_walkthrough.md |
| Interview Q and A | docs\08_interview_qa.md |
| Understanding check notes | docs\09_understanding_checks.md |

## Optional, only after the minimum is green

| Item | Status |
| ---- | ------ |
| Feed C distributor config and tests | Optional |
| Late arrival two order test | Optional |
| GitHub Actions CI | Optional |
| Databricks Free Edition run | Optional, claim only if actually run |

## Not done and not approved

| Item | Status |
| ---- | ------ |
| Git initialisation | Done, 17 Nov 2026 |
| Commit | Done locally, 9277cd9, 17 Nov 2026 |
| Push or publish | Not done |
| Installs | Not done |
| Runtime choice and versions | Open. The local container runtime was used for the 17 Nov 2026 runs. |

## G1 correction pass (17 November 2026)

| Item | Status |
| ---- | ------ |
| generator.py overwrite guard, mode "x", repo path guard | Generator ran in the 17 Nov 2026 container runs and generated both fixtures. The guards themselves were not tested. |
| schema.py non-nullable keys, long units, quarantine mapping_version, reason column, decimal(38,2) sums | Written and imported: pipeline and tests ran on 17 Nov 2026 |
| feed A config key renamed to required_source_fields | Written and loaded: both feed configs loaded in the 17 Nov 2026 runs |
| .gitignore Spark local output entries | Written, not tested |
| Decision log D14 | Written |

The status word on each row says what was observed. A row marked written has no recorded run evidence for that edit.

## 17 Nov 2026, runtime preparation

| Item | Status |
| ---- | ------ |
| requirements-spark.txt | Installed and run on 17 Nov 2026 |
| Dockerfile | Built and run on 17 Nov 2026 |
| .dockerignore | Used in the 17 Nov 2026 build |
| scripts\smoke_runtime.py | Run in the G1 container smoke check, 17 Nov 2026 |
| schema.py decimal(38,2) comment correction | Written; schema imported in the 17 Nov 2026 tests and pipeline run |

Observed on 17 Nov 2026: the image built, Spark and Delta started, and the generated fixtures matched the manifest.

## G2 build (17 November 2026)

All rows below describe the G2 build. The tests and one pipeline run happened on 17 Nov 2026.

| Item | File | Status |
| ---- | ---- | ------ |
| Driver file read and structure checks | src\retail_feed_standardizer\fileio.py | Written and tested: 74 tests passed on 17 Nov 2026, one pipeline run, report matches the manifest |
| Config loading and row parsing | src\retail_feed_standardizer\mapping.py | Written and tested: 74 tests passed on 17 Nov 2026, one pipeline run, report matches the manifest |
| Row rules 1 to 7 | src\retail_feed_standardizer\validation.py | Written and tested: 74 tests passed on 17 Nov 2026, one pipeline run, report matches the manifest |
| Content hash and in-file identity | src\retail_feed_standardizer\identity.py | Written and tested: 74 tests passed on 17 Nov 2026, one pipeline run, report matches the manifest |
| Control history rows | src\retail_feed_standardizer\control.py | Written and tested: 74 tests passed on 17 Nov 2026, one pipeline run, report matches the manifest |
| Reconciliation | src\retail_feed_standardizer\reconcile.py | Written and tested: 74 tests passed on 17 Nov 2026, one pipeline run, report matches the manifest |
| Orchestration and run report | src\retail_feed_standardizer\pipeline.py | Written and tested: 74 tests passed on 17 Nov 2026, one pipeline run, report matches the manifest |
| Spark schemas and session | src\retail_feed_standardizer\spark_session.py | Written and tested: 74 tests passed on 17 Nov 2026, one pipeline run, report matches the manifest |
| Dev pin | requirements-dev.txt | Installed and used in the 17 Nov 2026 test run |
| Quarantine parsed columns and comment fixes | src\retail_feed_standardizer\schema.py | Written; exercised by the 17 Nov 2026 run |
| Dev layer and tests copy | Dockerfile | Built and used on 17 Nov 2026 |
| Test suite | tests\ | 74 passed on 17 Nov 2026 |
| Sample record lineage | docs\03_sample_record_lineage.md | Filled from the 17 Nov 2026 run, see docs\05_evidence_log.md |
| Contracts and failure cases | docs\04_contracts_and_failure_cases.md | Filled from the 17 Nov 2026 run, see docs\05_evidence_log.md |
| Decision log G2 entry | docs\02_decision_log.md | Written |
| Evidence log G2 section | docs\05_evidence_log.md | Updated with the 17 Nov 2026 results |
| This section | docs\06_implemented_vs_planned.md | Written |

Observed on 17 Nov 2026: pytest 74 passed, the pipeline ran on both fixtures
with exit 0 and a report matching the manifest, and every field in the saved
tables reads back as nullable, so NOT NULL is not enforced by the saved tables.

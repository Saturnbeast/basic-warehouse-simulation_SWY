# Task 01: Warehouse Simulation Constraints & Validation Report

## 1. Overview & Tools Used
This report documents Task 01 (Define process constraints) for the simulated warehouse job-processing project using synthetic practice data (`practice-data.csv`, `mock-input.json`, `data-dictionary.csv`, and `validation-template.csv`).

- **Environment & Editor:** Local sandbox workspace in VS Code.
- **Scripting & Data Validation:** Python with `pandas` (`validate.py`) and plain-text execution logs (`logs/t01_normal.txt`, `logs/t02_missing.txt`, `logs/t03_violation.txt`).
- **Tabular & Spreadsheet Deliverables:** CSV files (`outputs/constraints-table.csv` and `outputs/validation-template.csv`) inspected/edited with a spreadsheet tool without silent auto-formatting changes.

## 2. Original-to-Output Workflow Steps
1. **Preserve raw inputs:** Kept all original files inside `inputs/` untouched (`practice-data.csv`, `mock-input.json`, `data-dictionary.csv`, `validation-template.csv`).
2. **Create a working copy:** Copied `practice-data.csv` to `work/working_jobs.csv` so any exploration or edits happen away from the raw baseline.
3. **Define process constraints:** Mapped station routing, single-server capacity, queue ordering, arrival/processing bounds, schema/ID rules, and missing-value handling into `outputs/constraints-table.csv`.
4. **Run validation tests:** Executed `validate.py` against normal (`T01`), missing-value (`T02`), and constraint-violation (`T03`) cases, saving outputs to `logs/`.
5. **Record validation results & report:** Populated `outputs/validation-template.csv` and wrote this `outputs/README.md` report, then checked all deliverables against the submission checklist.

## 3. Key Assumptions & Rules
- **Stations & routing:** Jobs route to their assigned station (`Station 1` through `Station 5`) with no cross-station transfer in Task 01 (24 baseline jobs; 135 total `process_min`).
- **Capacity:** Each station has single-server capacity (`1` concurrent job at a time).
- **Queue discipline:** Waiting jobs are ordered by priority (`high` > `medium` > `low`), then `arrival_min` ascending, then `job_id`, using non-preemptive execution.
- **Bounds & schema:** `arrival_min >= 0`, `process_min > 0`, all five required columns (`job_id`, `station`, `arrival_min`, `process_min`, `priority`) present, and `job_id` preserved as unique text.
- **Missing data policy:** Missing values in required fields are flagged as errors—never silently imputed or replaced.
- **Validation pass/fail meaning:** In `outputs/validation-template.csv`, `pass_fail = Pass` means the validation script behaved as expected—`T01` passed all checks (`Valid: True`), while `T02` and `T03` properly flagged intentionally invalid/missing synthetic test inputs (`Valid: False`) rather than letting bad data slip through.

## 4. Limitations
- **No transfer or setup delays:** Ignores inter-station travel/movement time, changeover/setup time, machine breakdowns, shift schedules, and multi-step routing across stations.
- **Synthetic data only:** Based on a 24-row fictional dataset (`arrival_min` 1–60 min, `process_min` 1–10 min) with no real operational data, PII, or credentials.
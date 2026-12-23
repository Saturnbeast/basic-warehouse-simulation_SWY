# Warehouse Simulation — Task 1 (Constraints & Validation)

This task defines the baseline rules and input checks for a simulated warehouse job-processing model using synthetic data (`practice-data.csv`, `mock-input.json`, `data-dictionary.csv`, and `validation-template.csv`).

## Setup & Tools
I worked in VS Code using Python and `pandas` (`validate.py`), writing run logs to `logs/` and editing the CSV deliverables in a spreadsheet editor without altering formatting or values automatically.

## What I Did
1. Kept the raw files in `inputs/` unchanged.
2. Defined the job routing, capacity, queue, and field rules in `outputs/constraints-table.csv`.
3. Ran `validate.py` across normal (`T01`), missing-value (`T02`), and rule-violation (`T03`) test cases, saving output to `logs/`.
4. Recorded the test outcomes in `outputs/validation-template.csv`.

## Assumptions & Validation Rules
- Jobs belong to `Station 1` through `Station 5` (24 jobs, 135 total `process_min` in the sample data), with no movement between stations in Task 1.
- Each station handles one job at a time (`capacity = 1`) and runs jobs without preemption.
- Queues order waiting jobs by priority (`high` > `medium` > `low`), then `arrival_min` ascending, then `job_id`.
- Required columns are `job_id`, `station`, `arrival_min`, `process_min`, and `priority`, with unique text IDs, `arrival_min >= 0`, and `process_min > 0`.
- Missing values in required fields are flagged as errors rather than filled in automatically.
- In `validation-template.csv`, `Pass` means the validator gave the expected result—`T01` passed (`Valid: True`), while `T02` and `T03` caught bad/missing test data (`Valid: False`).

## Limitations
This is an early constraint and validation pass on 24 synthetic rows (`arrival_min` 1–60, `process_min` 1–10), with no real warehouse data, physical layout/travel times, setup/changeover times, shift schedules, or machine breakdowns yet.

# Warehouse Simulation — Task 2: Design Control Logic

## Overview
This task builds on the Task 1 validation rules (`inputs/practice-data (1).csv`, 24 synthetic jobs) by adding a state-machine controller (`WarehouseController` in `control_sim.py`). Instead of only checking whether the input file is valid, the script runs valid jobs in order and stops safely whenever something is missing or breaks a rule.

## Tools & Inputs
- **Tools:** Python 3, `pandas`, VS Code, PowerShell
- **Inputs (kept untouched in `inputs/`):**
  - `practice-data (1).csv` (24 jobs, 5 fields: `job_id`, `station`, `arrival_min`, `process_min`, `priority`)
  - `data-dictionary (1).csv`
  - `mock-input (1).json`
  - `validation-template (1).csv`

## State Machine & Recovery Rules
- **Normal flow:** `IDLE` -> `QUEUED` -> `RUNNING` -> `COMPLETED` -> `IDLE`
- **Scheduling:** One job per station at a time (`Station 1` to `Station 5`), non-preemptive, ordered by priority (`high` > `medium` > `low`), then `arrival_min`, then `job_id`.
- **Safe stop (`SAFE_STOP`):** Any missing column, empty file, blank/null value, duplicate `job_id`, invalid station/priority, or invalid timing (`arrival_min < 0` or `process_min <= 0`) stops the run immediately. Missing values are never silently filled in.
- **Two-step recovery (fault latch):**
  1. `clear_fault()` acknowledges the fault after the bad input or rule issue is fixed.
  2. `reset()` returns the controller to `IDLE` and clears `station_clock` for the next run (blocked while a fault is still latched).


# Warehouse Simulation — Task 3: Simulate Workflow

## Overview
This task builds on the Task 1–2 validation and control rules by running a discrete-event workflow simulation in `sim_workflow.py`. It loads the 24 synthetic jobs across five stations (`Station 1`–`Station 5`), queues them by priority and arrival time, and logs every arrival, start, and completion event.

## Tools & Inputs
- **Tools:** Python 3, `pandas`, `heapq`, Visual Studio Code, PowerShell
- **Inputs (kept untouched):**
  - `practice-data (2).csv` (24 synthetic jobs across `job_id`, `station`, `arrival_min`, `process_min`, `priority`)
  - `data-dictionary (2).csv`
  - `mock-input (2).json`
  - `validation-template (2).csv`
- **Outputs:**
  - `task3_schedule_output.csv` (per-job `wait_min`, `start_min`, `end_min`, and `turnaround_min`)
  - `task3_event_log.csv` (72 chronological events for `T01`)
  - `validation-template-task3.csv` (validation results for `T01`–`T03`)

## How the Simulation Works
- **Validation first:** Rejects empty files, missing columns, null values, duplicate `job_id`s, invalid stations/priorities, and invalid times (`arrival_min < 0` or `process_min <= 0`). Missing values are never silently filled in.
- **Per-station queues:** Each station processes one job at a time using a priority queue ordered by `priority` (`high` > `medium` > `low`), then `arrival_min`, then `job_id`.
- **Events logged:** For every job, the simulator records `ARRIVAL_QUEUED`, `START_SERVICE`, and `COMPLETE_SERVICE`.
- **Safe stop:** Any invalid or empty input halts immediately with `status=SAFE_STOP` and exit code `1`.


# Warehouse Simulation — Task 4: Measure Throughput

## Overview
This task extends the Task 3 discrete-event workflow simulation (`sim_workflow.py`) to support multi-server capacity per station. Using `sim_throughput.py`, it compares throughput, makespan, waiting time, and turnaround time across 24 synthetic jobs under two staffing scenarios: **Baseline (1 operator/station)** and **Expanded (2 operators/station)**.

## Tools & Inputs
- **Tools:** Python 3, `pandas`, `heapq`, Visual Studio Code, PowerShell
- **Inputs (kept untouched):**
  - `practice-data (3).csv` (24 synthetic jobs across `job_id`, `station`, `arrival_min`, `process_min`, `priority`)
  - `data-dictionary (3).csv`
  - `mock-input (3).json`
  - `validation-template (3).csv`
- **Outputs:**
  - `sim_throughput.py` (multi-server priority-queue simulation script)
  - `task4_throughput_comparison.csv` (summary metrics for both staffing scenarios)
  - `task4_staffing_schedule.csv` (per-job schedule for both scenarios)
  - `validation-template-task4.csv` (validation results for `T01`–`T03`)
  - `task4_staffing_comparison.png` (side-by-side throughput and wait-time chart)

## How It Works
- **Validation first:** Rejects empty files, missing columns, null values, duplicate `job_id`s, invalid stations/priorities, non-numeric timings, and bounds violations (`arrival_min < 0` or `process_min <= 0`). Invalid inputs halt immediately with `status=SAFE_STOP` and exit code `1`.
- **Multi-server priority queues:** Each station processes jobs using `1` or `2` parallel operators ordered by `priority` (`high` > `medium` > `low`), then `arrival_min`, then `job_id`.
- **Throughput formula:** `Throughput (jobs/hr) = (Completed Jobs / Makespan in min) × 60`.

## How to Run
```powershell
python .\sim_throughput.py "practice-data.csv"


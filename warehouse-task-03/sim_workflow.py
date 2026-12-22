import argparse
import heapq
import json
import sys
import pandas as pd

REQUIRED_COLS = ["job_id", "station", "arrival_min", "process_min", "priority"]
VALID_STATIONS = {"Station 1", "Station 2", "Station 3", "Station 4", "Station 5"}
PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}


def validate_jobs_df(df: pd.DataFrame):
    if df.empty:
        return False, "empty_input"
    missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing_cols:
        return False, f"missing_cols:{missing_cols}"
    if df[REQUIRED_COLS].isna().any().any():
        return False, "null_required_field"
    if df["job_id"].astype(str).duplicated().any():
        return False, "duplicate_job_id"
    if not set(df["station"]).issubset(VALID_STATIONS):
        return False, "invalid_station"
    if not set(df["priority"]).issubset(PRIORITY_RANK.keys()):
        return False, "invalid_priority"
    arrival = pd.to_numeric(df["arrival_min"], errors="coerce")
    process = pd.to_numeric(df["process_min"], errors="coerce")
    if arrival.isna().any() or process.isna().any():
        return False, "non_numeric_timing"
    if (arrival < 0).any() or (process <= 0).any():
        return False, "bounds_violation"
    return True, None


def load_jobs(input_path: str):
    if input_path.lower().endswith(".json"):
        with open(input_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list) or len(data) == 0:
            return pd.DataFrame()
        return pd.DataFrame(data)
    return pd.read_csv(input_path, dtype={"job_id": "string"})


def simulate_workflow(input_path: str):
    try:
        df = load_jobs(input_path)
    except Exception as e:
        return False, "SAFE_STOP", f"read_error:{e}", pd.DataFrame(), []

    ok, fault = validate_jobs_df(df)
    if not ok:
        return False, "SAFE_STOP", fault, pd.DataFrame(), []

    # Discrete-event simulation per station using priority queue (arrival -> priority -> job_id)
    events = []
    station_jobs = {st: [] for st in VALID_STATIONS}
    for _, row in df.iterrows():
        job = {
            "job_id": str(row["job_id"]),
            "station": str(row["station"]),
            "arrival_min": int(row["arrival_min"]),
            "process_min": int(row["process_min"]),
            "priority": str(row["priority"]),
        }
        station_jobs[job["station"]].append(job)

    schedule = []
    for st in sorted(VALID_STATIONS):
        jobs = station_jobs[st]
        if not jobs:
            continue
        # Event heap keyed by (arrival_min, priority_rank, job_id, counter)
        pq = []
        for idx, j in enumerate(jobs):
            heapq.heappush(pq, (j["arrival_min"], PRIORITY_RANK[j["priority"]], j["job_id"], idx, j))

        clock = 0
        queue_waiting = []
        # Merge arrivals dynamically as time advances
        pending = sorted(jobs, key=lambda x: (x["arrival_min"], PRIORITY_RANK[x["priority"]], x["job_id"]))
        p_idx = 0
        ready = []

        while p_idx < len(pending) or ready:
            if not ready and clock < pending[p_idx]["arrival_min"]:
                clock = pending[p_idx]["arrival_min"]
            while p_idx < len(pending) and pending[p_idx]["arrival_min"] <= clock:
                j = pending[p_idx]
                heapq.heappush(ready, (PRIORITY_RANK[j["priority"]], j["arrival_min"], j["job_id"], p_idx, j))
                events.append((clock, st, j["job_id"], "ARRIVAL_QUEUED"))
                p_idx += 1

            _, _, _, _, job = heapq.heappop(ready)
            start_min = max(clock, job["arrival_min"])
            wait_min = start_min - job["arrival_min"]
            end_min = start_min + job["process_min"]
            events.append((start_min, st, job["job_id"], "START_SERVICE"))
            events.append((end_min, st, job["job_id"], "COMPLETE_SERVICE"))

            schedule.append({
                "job_id": job["job_id"],
                "station": st,
                "priority": job["priority"],
                "arrival_min": job["arrival_min"],
                "wait_min": wait_min,
                "start_min": start_min,
                "process_min": job["process_min"],
                "end_min": end_min,
                "turnaround_min": end_min - job["arrival_min"],
            })
            clock = end_min

    sched_df = pd.DataFrame(schedule).sort_values(["station", "start_min", "job_id"]).reset_index(drop=True)
    events.sort(key=lambda x: (x[0], x[1], x[2]))
    event_rows = [
        {"time_min": t, "station": st, "job_id": jid, "event": ev}
        for t, st, jid, ev in events
    ]
    return True, "COMPLETED", None, sched_df, event_rows


def main():
    parser = argparse.ArgumentParser(description="Task 3 Warehouse Discrete-Event Workflow Simulator")
    parser.add_argument("input_path", nargs="?", default="practice-data (2).csv")
    args = parser.parse_args()
    ok, status, fault, sched_df, events = simulate_workflow(args.input_path)
    if not ok:
        print(f"valid=False status={status} fault={fault} jobs=0 events=0")
        sys.exit(1)
    makespan = int(sched_df["end_min"].max())
    avg_wait = round(float(sched_df["wait_min"].mean()), 2)
    print(f"valid=True status={status} jobs={len(sched_df)} events={len(events)} makespan_min={makespan} avg_wait_min={avg_wait}")


if __name__ == "__main__":
    main()

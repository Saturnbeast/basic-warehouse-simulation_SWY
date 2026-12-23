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


def run_staffing_scenario(df: pd.DataFrame, servers_per_station: int, scenario_name: str):
    rows = []
    events = []
    for st in sorted(VALID_STATIONS):
        sub = df[df["station"] == st].copy()
        if sub.empty:
            continue
        jobs = [
            {
                "job_id": str(r["job_id"]),
                "station": st,
                "arrival_min": int(r["arrival_min"]),
                "process_min": int(r["process_min"]),
                "priority": str(r["priority"]),
            }
            for _, r in sub.iterrows()
        ]
        pending = sorted(jobs, key=lambda x: (x["arrival_min"], PRIORITY_RANK[x["priority"]], x["job_id"]))
        p_idx = 0
        ready = []
        server_free_at = [0] * servers_per_station

        while p_idx < len(pending) or ready:
            earliest_free = min(server_free_at)
            if not ready and p_idx < len(pending) and earliest_free < pending[p_idx]["arrival_min"]:
                t = pending[p_idx]["arrival_min"]
                while p_idx < len(pending) and pending[p_idx]["arrival_min"] <= t:
                    j = pending[p_idx]
                    heapq.heappush(ready, (PRIORITY_RANK[j["priority"]], j["arrival_min"], j["job_id"], p_idx, j))
                    events.append((t, st, j["job_id"], "ARRIVAL_QUEUED"))
                    p_idx += 1
            else:
                t = earliest_free
                while p_idx < len(pending) and pending[p_idx]["arrival_min"] <= t:
                    j = pending[p_idx]
                    heapq.heappush(ready, (PRIORITY_RANK[j["priority"]], j["arrival_min"], j["job_id"], p_idx, j))
                    events.append((t, st, j["job_id"], "ARRIVAL_QUEUED"))
                    p_idx += 1
                if not ready and p_idx < len(pending):
                    t = pending[p_idx]["arrival_min"]
                    while p_idx < len(pending) and pending[p_idx]["arrival_min"] <= t:
                        j = pending[p_idx]
                        heapq.heappush(ready, (PRIORITY_RANK[j["priority"]], j["arrival_min"], j["job_id"], p_idx, j))
                        events.append((t, st, j["job_id"], "ARRIVAL_QUEUED"))
                        p_idx += 1

            srv_idx = min(range(servers_per_station), key=lambda k: server_free_at[k])
            srv_free = server_free_at[srv_idx]
            _, _, _, _, job = heapq.heappop(ready)
            start_min = max(srv_free, job["arrival_min"])
            wait_min = start_min - job["arrival_min"]
            end_min = start_min + job["process_min"]
            server_free_at[srv_idx] = end_min

            events.append((start_min, st, job["job_id"], "START_SERVICE"))
            events.append((end_min, st, job["job_id"], "COMPLETE_SERVICE"))

            rows.append({
                "scenario": scenario_name,
                "servers_per_station": servers_per_station,
                "job_id": job["job_id"],
                "station": st,
                "server_id": srv_idx + 1,
                "priority": job["priority"],
                "arrival_min": job["arrival_min"],
                "wait_min": wait_min,
                "start_min": start_min,
                "process_min": job["process_min"],
                "end_min": end_min,
                "turnaround_min": end_min - job["arrival_min"],
            })

    res_df = pd.DataFrame(rows).sort_values(["station", "start_min", "job_id"]).reset_index(drop=True)
    makespan = int(res_df["end_min"].max())
    throughput_per_hr = round((len(res_df) / makespan) * 60.0, 2)
    avg_wait = round(float(res_df["wait_min"].mean()), 2)
    max_wait = int(res_df["wait_min"].max())
    avg_turnaround = round(float(res_df["turnaround_min"].mean()), 2)
    metrics = {
        "scenario": scenario_name,
        "servers_per_station": servers_per_station,
        "jobs": len(res_df),
        "makespan_min": makespan,
        "throughput_jobs_per_hr": throughput_per_hr,
        "avg_wait_min": avg_wait,
        "max_wait_min": max_wait,
        "avg_turnaround_min": avg_turnaround,
    }
    return res_df, metrics, events


def main():
    parser = argparse.ArgumentParser(description="Task 4 Warehouse Staffing & Throughput Simulator")
    parser.add_argument("input_path", nargs="?", default="practice-data (3).csv")
    args = parser.parse_args()

    try:
        df = load_jobs(args.input_path)
    except Exception as e:
        print(f"valid=False status=SAFE_STOP fault=read_error:{e}")
        sys.exit(1)

    ok, fault = validate_jobs_df(df)
    if not ok:
        print(f"valid=False status=SAFE_STOP fault={fault}")
        sys.exit(1)

    s1_df, m1, _ = run_staffing_scenario(df, 1, "Baseline (1 operator/station)")
    s2_df, m2, _ = run_staffing_scenario(df, 2, "Expanded (2 operators/station)")

    comp_df = pd.DataFrame([m1, m2])
    pd.concat([s1_df, s2_df], ignore_index=True).to_csv("task4_staffing_schedule.csv", index=False)
    comp_df.to_csv("task4_throughput_comparison.csv", index=False)

    print("valid=True status=COMPLETED")
    print(f"Baseline (1/station): jobs={m1['jobs']} makespan_min={m1['makespan_min']} throughput={m1['throughput_jobs_per_hr']}/hr avg_wait={m1['avg_wait_min']}m max_wait={m1['max_wait_min']}m")
    print(f"Expanded (2/station): jobs={m2['jobs']} makespan_min={m2['makespan_min']} throughput={m2['throughput_jobs_per_hr']}/hr avg_wait={m2['avg_wait_min']}m max_wait={m2['max_wait_min']}m")


if __name__ == "__main__":
    main()

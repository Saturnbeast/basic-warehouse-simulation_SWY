import sys
import pandas as pd

REQUIRED_COLS = ["job_id", "station", "arrival_min", "process_min", "priority"]
VALID_STATIONS = {"Station 1", "Station 2", "Station 3", "Station 4", "Station 5"}
PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}


class WarehouseController:
    def __init__(self):
        self.state = "IDLE"
        self.fault_reason = None
        self.fault_latched = False
        self.station_clock = {}
        self.transitions = [(None, self.state, "init")]

    def clear_fault(self, reason_note="acknowledged_after_fix"):
        if self.state != "SAFE_STOP" and not self.fault_latched:
            return False
        prev_reason = self.fault_reason
        self.fault_latched = False
        self.fault_reason = None
        self.transitions.append(("SAFE_STOP", "SAFE_STOP", f"clear_fault:{prev_reason}:{reason_note}"))
        return True

    def reset(self, batch_mode=False):
        if self.fault_latched:
            raise RuntimeError("Cannot reset while fault is still latched; call clear_fault() first.")
        prev_state = self.state
        self.station_clock = {}
        self.state = "IDLE"
        tag = "batch_reset" if batch_mode else "reset_to_idle"
        self.transitions.append((prev_state, self.state, tag))
        return self.state

    def _trip_safe_stop(self, reason):
        prev_state = self.state
        self.state = "SAFE_STOP"
        self.fault_reason = reason
        self.fault_latched = True
        self.transitions.append((prev_state, self.state, reason))

    def validate_and_control(self, csv_path: str):
        if self.fault_latched:
            self.transitions.append((self.state, "SAFE_STOP", "blocked_by_latched_fault"))
            return False, self.state, list(self.transitions), pd.DataFrame()

        if self.state != "IDLE":
            self.reset(batch_mode=True)

        try:
            df = pd.read_csv(csv_path, dtype={"job_id": "string"})
        except Exception as e:
            self._trip_safe_stop(f"read_error:{e}")
            return False, self.state, list(self.transitions), pd.DataFrame()

        if df.empty:
            self._trip_safe_stop("empty_input")
            return False, self.state, list(self.transitions), pd.DataFrame()

        missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
        if missing_cols:
            self._trip_safe_stop(f"missing_cols:{missing_cols}")
            return False, self.state, list(self.transitions), pd.DataFrame()

        if df[REQUIRED_COLS].isna().any().any():
            self._trip_safe_stop("null_required_field")
            return False, self.state, list(self.transitions), pd.DataFrame()

        if df["job_id"].duplicated().any():
            self._trip_safe_stop("duplicate_job_id")
            return False, self.state, list(self.transitions), pd.DataFrame()

        if not set(df["station"]).issubset(VALID_STATIONS):
            self._trip_safe_stop("invalid_station")
            return False, self.state, list(self.transitions), pd.DataFrame()

        if not set(df["priority"]).issubset(PRIORITY_RANK.keys()):
            self._trip_safe_stop("invalid_priority")
            return False, self.state, list(self.transitions), pd.DataFrame()

        arrival = pd.to_numeric(df["arrival_min"], errors="coerce")
        process = pd.to_numeric(df["process_min"], errors="coerce")
        if arrival.isna().any() or process.isna().any():
            self._trip_safe_stop("non_numeric_timing")
            return False, self.state, list(self.transitions), pd.DataFrame()

        if (arrival < 0).any() or (process <= 0).any():
            self._trip_safe_stop("bounds_violation")
            return False, self.state, list(self.transitions), pd.DataFrame()

        df = df.copy()
        df["_prio"] = df["priority"].map(PRIORITY_RANK)
        df = df.sort_values(["station", "_prio", "arrival_min", "job_id"]).reset_index(drop=True)

        self.transitions.append((self.state, "QUEUED", f"queued:{len(df)}_jobs"))
        self.state = "QUEUED"

        schedule = []
        for _, row in df.iterrows():
            st = row["station"]
            prev_clock = self.station_clock.get(st, 0)
            start_min = max(prev_clock, int(row["arrival_min"]))
            end_min = start_min + int(row["process_min"])
            self.station_clock[st] = end_min

            self.transitions.append((self.state, "RUNNING", f"run:{row['job_id']}@{st}"))
            self.state = "RUNNING"
            self.transitions.append((self.state, "COMPLETED", f"done:{row['job_id']}@{end_min}"))
            self.state = "COMPLETED"
            schedule.append({
                "job_id": row["job_id"],
                "station": st,
                "priority": row["priority"],
                "arrival_min": int(row["arrival_min"]),
                "process_min": int(row["process_min"]),
                "start_min": start_min,
                "end_min": end_min,
                "state": self.state,
            })

        self.transitions.append((self.state, "IDLE", "batch_complete"))
        self.state = "IDLE"
        return True, self.state, list(self.transitions), pd.DataFrame(schedule)


def validate_and_control(csv_path: str):
    ctrl = WarehouseController()
    return ctrl.validate_and_control(csv_path)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "practice-data (1).csv"
    ok, final_state, trans, sched = validate_and_control(path)
    print(f"valid={ok} final_state={final_state} transitions={len(trans)} scheduled={len(sched)}")

from pathlib import Path
import pandas as pd

REQUIRED_COLS = ["job_id", "station", "arrival_min", "process_min", "priority"]
ALLOWED_STATIONS = {"Station 1", "Station 2", "Station 3", "Station 4", "Station 5"}
ALLOWED_PRIORITIES = {"high", "medium", "low"}


def validate_dataframe(df: pd.DataFrame) -> dict:
    errors = []

    if df.empty:
        errors.append("Dataset is empty (0 rows).")
        return {"rows": 0, "valid": False, "errors": errors}

    missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {missing_cols}")
        return {"rows": int(len(df)), "valid": False, "errors": errors}

    null_counts = df[REQUIRED_COLS].isnull().sum()
    for col, cnt in null_counts[null_counts > 0].items():
        errors.append(f"Column '{col}' has {int(cnt)} missing value(s) (not silently replaced).")

    if df["job_id"].duplicated().any():
        dupes = df[df["job_id"].duplicated()]["job_id"].tolist()
        errors.append(f"Duplicate job_id(s) found: {dupes}")

    bad_stations = df[~df["station"].isin(ALLOWED_STATIONS)]["station"].dropna().unique().tolist()
    if bad_stations:
        errors.append(f"Invalid station value(s): {bad_stations}")

    bad_priorities = df[~df["priority"].isin(ALLOWED_PRIORITIES)]["priority"].dropna().unique().tolist()
    if bad_priorities:
        errors.append(f"Invalid priority value(s): {bad_priorities}")

    arr_num = pd.to_numeric(df["arrival_min"], errors="coerce")
    non_null_arr = df["arrival_min"].notnull()
    if (non_null_arr & arr_num.isnull()).any():
        errors.append("Non-numeric 'arrival_min' value(s) detected.")
    if (arr_num.dropna() < 0).any():
        errors.append("Negative 'arrival_min' value(s) detected (constraint: arrival_min >= 0).")

    proc_num = pd.to_numeric(df["process_min"], errors="coerce")
    non_null_proc = df["process_min"].notnull()
    if (non_null_proc & proc_num.isnull()).any():
        errors.append("Non-numeric 'process_min' value(s) detected.")
    if (proc_num.dropna() <= 0).any():
        errors.append("Non-positive 'process_min' value(s) detected (constraint: process_min > 0).")

    return {"rows": int(len(df)), "valid": len(errors) == 0, "errors": errors}


def validate_csv(csv_path: Path) -> dict:
    if not csv_path.exists():
        return {"rows": 0, "valid": False, "errors": [f"File not found: {csv_path}"]}
    df = pd.read_csv(csv_path, dtype={"job_id": str})
    return validate_dataframe(df)


def run_all_tests(base_dir: Path) -> None:
    logs_dir = base_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    normal_path = base_dir / "inputs" / "practice-data.csv"
    base_df = pd.read_csv(normal_path, dtype={"job_id": str})

    # T02: Synthetic missing-field test case (in-memory only; original input untouched)
    missing_df = base_df.copy()
    missing_df.loc[0, "process_min"] = None

    # T03: Synthetic constraint-violation test case (in-memory only)
    violation_df = pd.concat(
        [
            base_df,
            pd.DataFrame(
                [
                    {
                        "job_id": "JOB-9999",
                        "station": "Station 9",
                        "arrival_min": -1,
                        "process_min": 0,
                        "priority": "urgent",
                    }
                ]
            ),
        ],
        ignore_index=True,
    )

    tests = [
        ("T01", "Normal input (practice-data.csv)", validate_csv(normal_path), logs_dir / "t01_normal.txt"),
        ("T02", "Missing input (synthetic null process_min)", validate_dataframe(missing_df), logs_dir / "t02_missing.txt"),
        ("T03", "Constraint violation (synthetic invalid row)", validate_dataframe(violation_df), logs_dir / "t03_violation.txt"),
    ]

    for test_id, label, outcome, log_file in tests:
        report = (
            f"=== {test_id}: {label} ===\n"
            f"Rows checked: {outcome['rows']}\n"
            f"Valid: {outcome['valid']}\n"
            f"Errors: {outcome['errors']}\n"
        )
        log_file.write_text(report, encoding="utf-8")
        print(report.strip())
        print("-" * 45)


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent
    run_all_tests(project_root)
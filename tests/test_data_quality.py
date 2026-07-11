"""
Data-quality tests for the raw extracts produced by generate_raw.py.
These guard the invariants the warehouse and ML model rely on.
Run: pytest -q
"""
import subprocess, sys, os, pandas as pd, pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")

@pytest.fixture(scope="module", autouse=True)
def generate():
    # regenerate raw data once for the test module
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "generate_raw.py")],
                   check=True, cwd=ROOT)

def load(name):
    return pd.read_csv(os.path.join(RAW, name))

def test_files_exist():
    for f in ["stores.csv","employees.csv","shifts.csv","time_punches.csv","calloffs.csv"]:
        assert os.path.exists(os.path.join(RAW, f)), f"missing {f}"

def test_employee_ids_unique():
    emp = load("employees.csv")
    assert emp["employee_id"].is_unique

def test_shift_status_valid():
    sh = load("shifts.csv")
    assert set(sh["status"].unique()) <= {"worked", "called_off"}
    assert (sh["scheduled_hours"] > 0).all()

def test_no_nulls_in_keys():
    sh = load("shifts.csv")
    for col in ["shift_id","employee_id","store_id","shift_date","status"]:
        assert sh[col].notna().all(), f"nulls in {col}"

def test_referential_integrity():
    sh, emp = load("shifts.csv"), load("employees.csv")
    assert set(sh["employee_id"]).issubset(set(emp["employee_id"]))

def test_calloff_rate_plausible():
    sh = load("shifts.csv")
    rate = (sh["status"] == "called_off").mean()
    assert 0.10 <= rate <= 0.50, f"call-off rate {rate:.2f} out of expected range"

def test_calloffs_match_shifts():
    sh, co = load("shifts.csv"), load("calloffs.csv")
    # every call-off row should correspond to a called_off shift
    called = set(sh.loc[sh["status"]=="called_off","shift_id"])
    assert set(co["shift_id"]).issubset(called)

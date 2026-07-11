"""
generate_raw.py
Generates realistic raw workforce operations data (CSV) for the pipeline.
Models a small grocery chain: stores, employees, scheduled shifts, time punches,
and call-off events. Call-offs are driven by latent factors (tenure, day of week,
recent call-off streak, weather proxy) so a downstream ML model has real signal.
"""
import csv, random, os
from datetime import date, timedelta, datetime

random.seed(42)
RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW, exist_ok=True)

STORES = [
    (1, "Modesto Central", "Central Valley"),
    (2, "Turlock North", "Central Valley"),
    (3, "Stockton East", "North Valley"),
    (4, "Merced South", "Central Valley"),
]
DEPARTMENTS = ["Grocery", "Produce", "Front End", "Deli", "Bakery"]
ROLES = ["Clerk", "Lead", "Stocker", "Cashier", "Baker"]
FIRST = ["Alex","Maria","Sam","Priya","Jordan","Lin","Diego","Aisha","Tom","Nia",
         "Omar","Eva","Kai","Rosa","Ben","Yara","Leo","Mira","Cole","Ada"]
LAST = ["Nguyen","Garcia","Patel","Smith","Lopez","Kim","Brown","Ali","Reyes","Cruz",
        "Chen","Diaz","Khan","Moore","Vang","Ortiz","Singh","Park","Flores","Gray"]

DEPT_RISK  = {"Front End":0.045, "Deli":0.030, "Grocery":0.020, "Produce":0.012, "Bakery":0.008}
STORE_RISK = {1:0.010, 2:0.030, 3:0.045, 4:0.018}

def daterange(start, end):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)

# ---- employees ----
employees = []
emp_id = 1000
for store_id, _, _ in STORES:
    n = random.randint(18, 26)
    for _ in range(n):
        hire = date(2026,6,1) - timedelta(days=random.randint(30, 1500))
        employees.append(dict(
            employee_id=emp_id,
            full_name=f"{random.choice(FIRST)} {random.choice(LAST)}",
            home_store_id=store_id,
            department=random.choice(DEPARTMENTS),
            role=random.choice(ROLES),
            employment_type=random.choices(["FT","PT"], weights=[0.45,0.55])[0],
            hire_date=hire.isoformat(),
            base_reliability=round(random.uniform(0.70, 0.99), 3),  # latent, not exported as label
        ))
        emp_id += 1

# ---- shifts + punches + call-offs over a 180-day window ----
START = date(2025,12,15)
END   = date(2026,6,12)
shifts, punches, calloffs = [], [], []
shift_id, punch_id, calloff_id = 5000, 9000, 7000

# track recent call-off streak per employee for autocorrelation
recent = {e["employee_id"]: 0 for e in employees}

for d in daterange(START, END):
    dow = d.weekday()  # 0=Mon
    is_weekend = dow >= 5
    # seasonal/weather proxy: higher call-offs in deep winter & around holidays
    month = d.month
    weather_risk = 0.06 if month in (12,1,2) else 0.03
    for e in employees:
        # scheduling probability
        sched_p = 0.62 if e["employment_type"]=="FT" else 0.42
        if is_weekend: sched_p += 0.08
        if random.random() > sched_p:
            continue
        tenure_days = (d - date.fromisoformat(e["hire_date"])).days
        if tenure_days < 0:
            continue  # employee not yet hired on this date
        start_hr = random.choice([6,7,8,9,12,13,14])
        length = random.choice([4,5,6,8])
        sched_start = datetime(d.year,d.month,d.day,start_hr,0)
        sched_end = sched_start + timedelta(hours=length)

        # ---- latent call-off probability ----
        p = 1 - e["base_reliability"]          # baseline unreliability
        p += weather_risk
        if is_weekend: p += 0.025
        if dow == 0: p += 0.02                  # Mondays
        if tenure_days < 120: p += 0.05         # new hires call off more
        if start_hr <= 7: p += 0.02             # early shifts
        p += DEPT_RISK.get(e["department"], 0.02)     # department effect
        p += STORE_RISK.get(e["home_store_id"], 0.02) # store/location effect
        p += 0.06 * min(recent[e["employee_id"]], 3)  # streak autocorrelation
        p = max(0.01, min(p, 0.6))

        called_off = random.random() < p
        if called_off:
            status = "called_off"
            recent[e["employee_id"]] += 1
            calloffs.append(dict(
                calloff_id=calloff_id, employee_id=e["employee_id"], store_id=e["home_store_id"],
                shift_id=shift_id, calloff_date=d.isoformat(),
                reason=random.choices(["sick","family","no_show","personal","transportation"],
                                      weights=[0.4,0.2,0.15,0.15,0.1])[0],
                hours_lost=length))
            calloff_id += 1
        else:
            status = "worked"
            recent[e["employee_id"]] = max(0, recent[e["employee_id"]] - 1)
            # punches with small clock variance
            ci = sched_start + timedelta(minutes=random.randint(-6, 12))
            co = sched_end + timedelta(minutes=random.randint(-10, 20))
            punches.append(dict(
                punch_id=punch_id, shift_id=shift_id, employee_id=e["employee_id"],
                clock_in=ci.isoformat(sep=" "), clock_out=co.isoformat(sep=" ")))
            punch_id += 1

        shifts.append(dict(
            shift_id=shift_id, employee_id=e["employee_id"], store_id=e["home_store_id"],
            shift_date=d.isoformat(), scheduled_start=sched_start.isoformat(sep=" "),
            scheduled_end=sched_end.isoformat(sep=" "), role=e["role"],
            department=e["department"], status=status, scheduled_hours=length))
        shift_id += 1

def write(name, rows, fields):
    path = os.path.join(RAW, name)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(rows)
    print(f"wrote {len(rows):>6} rows -> {name}")

write("stores.csv", [dict(store_id=s, store_name=n, region=r) for s,n,r in STORES],
      ["store_id","store_name","region"])
# drop latent base_reliability from exported employees (not a real-world column)
emp_export = [{k:v for k,v in e.items() if k!="base_reliability"} for e in employees]
write("employees.csv", emp_export,
      ["employee_id","full_name","home_store_id","department","role","employment_type","hire_date"])
write("shifts.csv", shifts,
      ["shift_id","employee_id","store_id","shift_date","scheduled_start","scheduled_end",
       "role","department","status","scheduled_hours"])
write("time_punches.csv", punches,
      ["punch_id","shift_id","employee_id","clock_in","clock_out"])
write("calloffs.csv", calloffs,
      ["calloff_id","employee_id","store_id","shift_id","calloff_date","reason","hours_lost"])
print("raw generation complete.")

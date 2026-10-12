"""
Generate the synthetic Dean of Students portfolio dataset used by the dashboard.

ALL DATA IS SYNTHETIC. No real UMBC student is represented.

Outputs (written to frontend/data/sample/ and sample_uploads/):
  service_records.csv   one row per student interaction with a unit (bundled, through 2026-09-30)
  students.csv          de-identified attributes for every Student_Key that appears in service records
  enrollment.csv        enrolled headcount per term and demographic group (denominators)
  sample_uploads/...    extra records for 2026-10-01..2026-10-09 plus two invalid test files

Run from the project root:  python tools/generate_synthetic_data.py
The random seed is fixed, so the output is the same every time.
"""
import csv, hashlib, math, random
from datetime import date, timedelta
from pathlib import Path

random.seed(447)
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "frontend" / "data" / "sample"
UPLOADS = ROOT / "sample_uploads"
LAST_BUNDLED = date(2026, 9, 30)
LAST_DATE = date(2026, 10, 9)
# Campus size relative to UMBC (~14,000 students). 0.2 keeps the files small while rates and patterns stay the same.
SCALE = 0.2

# ---------------------------------------------------------------- terms
TERMS = [  # name, first day, last day (every calendar day belongs to exactly one term)
    ("Spring 2025", date(2025, 1, 1), date(2025, 5, 31)),
    ("Summer 2025", date(2025, 6, 1), date(2025, 8, 15)),
    ("Fall 2025", date(2025, 8, 16), date(2025, 12, 31)),
    ("Spring 2026", date(2026, 1, 1), date(2026, 5, 31)),
    ("Summer 2026", date(2026, 6, 1), date(2026, 8, 15)),
    ("Fall 2026", date(2026, 8, 16), date(2026, 12, 31)),
]
REGULAR = [0, 2, 3, 5]

# ---------------------------------------------------------------- units (assumed list; confirm with stakeholders)
UNITS = {
    "Retriever Essentials": dict(area="Basic Needs", base=0.055, mean=4.0,
        types=[("Pantry Visit", 55), ("Meal Swipe", 20), ("Toiletries / Hygiene", 13), ("SNAP Assistance", 7), ("Baby Items", 5)]),
    "Retriever CARE": dict(area="Basic Needs", base=0.028, mean=2.2,
        types=[("Care Referral", 45), ("Care Coordination Meeting", 40), ("Emergency Assistance", 15)]),
    "Off-Campus Student Services": dict(area="Basic Needs", base=0.028, mean=1.5,
        types=[("Commuter Lounge Check-in", 60), ("Housing Consultation", 25), ("Commuter Event", 15)]),
    "Mosaic Center": dict(area="Engagement & Belonging", base=0.032, mean=2.3,
        types=[("Cultural Event", 50), ("Workshop", 25), ("Peer Mentoring", 25)]),
    "Pride Center": dict(area="Engagement & Belonging", base=0.018, mean=2.2,
        types=[("Event", 50), ("Support Group", 30), ("Drop-in Visit", 20)]),
    "Graduate Student Life": dict(area="Engagement & Belonging", base=0.10, mean=1.8,
        types=[("Professional Development", 45), ("Social Event", 40), ("Graduate Student Association Meeting", 15)]),
    "Student Organizations": dict(area="Engagement & Belonging", base=0.12, mean=2.4,
        types=[("Organization Event", 70), ("Involvement Fair", 15), ("Leadership Workshop", 15)]),
}
GROWTH_2026 = {"Retriever Essentials": 1.28, "Retriever CARE": 1.15, "Off-Campus Student Services": 1.05,
               "Mosaic Center": 1.0, "Pride Center": 1.1, "Graduate Student Life": 1.0, "Student Organizations": 0.94}

# ---------------------------------------------------------------- population
def pick(weights):
    r = random.random() * sum(w for _, w in weights)
    for v, w in weights:
        r -= w
        if r <= 0:
            return v
    return weights[-1][0]

def key_for(i):
    return "S" + hashlib.sha256(f"synthetic-salt-{i}".encode()).hexdigest()[:8]

students = []
def new_student(i, first_term):
    level = "Graduate" if random.random() < 0.23 else "Undergraduate"
    ug = level == "Undergraduate"
    intl = random.random() < (0.05 if ug else 0.28)
    race = "Nonresident (International)" if intl else pick([("White", 35), ("Asian", 24), ("Black or African American", 22),
                                                            ("Hispanic or Latino", 11), ("Two or More Races", 6), ("Unknown", 2)])
    s = dict(
        key=key_for(i), level=level,
        college=pick([("COEIT", 34), ("CNMS", 26), ("CAHSS", 30), ("Professional Schools", 10)] if ug else
                     [("COEIT", 30), ("CNMS", 15), ("CAHSS", 20), ("Professional Schools", 35)]),
        first_gen=("Yes" if random.random() < (0.32 if ug else 0.18) else "No"),
        pell=("Yes" if random.random() < 0.34 else "No") if ug else "Not applicable (Graduate)",
        race=race,
        residency=("On-Campus" if random.random() < (0.36 if ug else 0.06) else "Commuter"),
        transfer=("Yes" if random.random() < 0.27 else "No") if ug else "Not applicable (Graduate)",
        need=random.lognormvariate(0, 0.8),      # persistent basic-needs factor
        engage=random.lognormvariate(0, 0.7),    # persistent engagement factor
        terms=set(),
    )
    s["terms"].add(first_term)
    students.append(s)
    return s

# Initial cohort enrolled in Spring 2025, then attrition/graduation and new cohorts.
for i in range(int(13600 * SCALE)):
    new_student(i, 0)
nid = int(13600 * SCALE)
def carry(frm, to, keep):
    for s in students:
        if frm in s["terms"] and random.random() < keep:
            s["terms"].add(to)
carry(0, 2, 0.80)
for _ in range(int(3300 * SCALE)): new_student(nid, 2); nid += 1
carry(2, 3, 0.95)
for _ in range(int(700 * SCALE)): new_student(nid, 3); nid += 1
carry(3, 5, 0.79)
for _ in range(int(3450 * SCALE)): new_student(nid, 5); nid += 1
for summer, spring in ((1, 0), (4, 3)):
    for s in students:
        if spring in s["terms"] and random.random() < 0.26:
            s["terms"].add(summer)

# ---------------------------------------------------------------- propensity
def multiplier(unit, s):
    ug = s["level"] == "Undergraduate"
    m = 1.0
    if unit == "Retriever Essentials":
        m *= s["need"] * (2.3 if s["pell"] == "Yes" else 1.0) * (1.5 if s["first_gen"] == "Yes" else 1.0)
        m *= (1.25 if s["residency"] == "Commuter" else 1.0) * (1.6 if s["race"].startswith("Nonresident") else 1.0)
        m *= (0.55 if not ug else 1.0) * (0.8 if s["transfer"] == "Yes" else 1.0)
    elif unit == "Retriever CARE":
        m *= s["need"] * (1.8 if s["pell"] == "Yes" else 1.0) * (1.3 if s["first_gen"] == "Yes" else 1.0)
    elif unit == "Off-Campus Student Services":
        m *= (2.4 if s["residency"] == "Commuter" else 0.05) * (1.4 if s["transfer"] == "Yes" else 1.0) * (0.4 if not ug else 1.0)
    elif unit == "Mosaic Center":
        m *= s["engage"] * {"Black or African American": 2.0, "Hispanic or Latino": 1.9, "Two or More Races": 1.6,
                            "Asian": 1.1, "Nonresident (International)": 1.2, "White": 0.45, "Unknown": 0.8}[s["race"]]
        m *= (1.3 if s["first_gen"] == "Yes" else 1.0) * (0.4 if not ug else 1.0)
    elif unit == "Pride Center":
        m *= s["engage"] * (0.35 if not ug else 1.0) * (0.8 if s["residency"] == "Commuter" else 1.2)
    elif unit == "Graduate Student Life":
        m *= s["engage"] * (1.0 if not ug else 0.012)
    elif unit == "Student Organizations":
        m *= s["engage"] * (1.6 if s["residency"] == "On-Campus" else 0.6) * (0.35 if s["transfer"] == "Yes" else 1.0)
        m *= (0.3 if not ug else 1.0) * (0.85 if s["race"].startswith("Nonresident") else 1.0)
    # Portfolio-wide patterns: graduate and transfer students engage less outside units built for them.
    if unit != "Graduate Student Life" and not ug:
        m *= 0.7
    if unit in ("Mosaic Center", "Pride Center", "Retriever CARE") and s["transfer"] == "Yes":
        m *= 0.65
    return m

# ---------------------------------------------------------------- calendar
BREAKS = [(date(2025, 3, 16), date(2025, 3, 23)), (date(2026, 3, 15), date(2026, 3, 22)),
          (date(2025, 11, 26), date(2025, 11, 30)), (date(2026, 11, 25), date(2026, 11, 29)),
          (date(2025, 12, 20), date(2026, 1, 25)), (date(2024, 12, 20), date(2025, 1, 25)),
          (date(2025, 5, 22), date(2025, 5, 31)), (date(2026, 5, 22), date(2026, 5, 31))]
CLASS_START = {0: date(2025, 1, 27), 2: date(2025, 8, 27), 3: date(2026, 1, 26), 5: date(2026, 8, 26)}

def day_weight(unit, d, ti):
    w = 1.0
    if d.weekday() >= 5:
        w *= 0.35 if unit in ("Student Organizations", "Graduate Student Life", "Mosaic Center") else 0.08
    for a, b in BREAKS:
        if a <= d <= b:
            w *= 0.12
    if ti in CLASS_START:
        wk = (d - CLASS_START[ti]).days // 7
        if d < CLASS_START[ti]:
            w *= 0.3
        elif wk <= 2:
            w *= 2.4 if unit == "Student Organizations" else 1.3
        midterm = d.month in (3, 10)
        finals = (d.month == 5 and d.day <= 21) or (d.month == 12 and d.day <= 19)
        if unit in ("Retriever Essentials", "Retriever CARE"):
            w *= 1.45 if midterm else 1.0
            w *= 1.8 if finals else 1.0
        if unit == "Student Organizations" and finals:
            w *= 0.35
    else:  # summer
        w *= 0.7
    return w

term_days = {}
for ti, (_, a, b) in enumerate(TERMS):
    days = [a + timedelta(n) for n in range((b - a).days + 1)]
    term_days[ti] = {u: (days, [day_weight(u, d, ti) for d in days]) for u in UNITS}

# ---------------------------------------------------------------- records
rows = set()
for s in students:
    for ti in sorted(s["terms"]):
        summer = ti in (1, 4)
        year26 = TERMS[ti][1].year == 2026
        for unit, cfg in UNITS.items():
            p = cfg["base"] * multiplier(unit, s) * (0.35 if summer else 1.0) * (GROWTH_2026[unit] if year26 else 1.0)
            if random.random() >= min(p, 0.95):
                continue
            n = 1 + min(int(random.expovariate(1 / max(cfg["mean"] - 1, 0.1)) * (0.6 if summer else 1.0)), 25)
            days, weights = term_days[ti][unit]
            for d in random.choices(days, weights=weights, k=n):
                if d > LAST_DATE:
                    continue
                rows.add((s["key"], unit, d.isoformat(), pick(cfg["types"])))

rows = sorted(rows, key=lambda r: (r[2], r[1], r[0]))
bundled = [r for r in rows if r[2] <= LAST_BUNDLED.isoformat()]
october = [r for r in rows if r[2] > LAST_BUNDLED.isoformat()]

HEAD = ["Student_Key", "Unit", "Date", "Activity_Type"]
def write(path, header, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)

write(DATA / "service_records.csv", HEAD, bundled)
write(UPLOADS / "portfolio_2026-10-01_to_2026-10-09.csv", HEAD, october)

served = {r[0] for r in rows}
write(DATA / "students.csv",
      ["Student_Key", "Level", "College", "First_Gen", "Pell_Eligible", "Race_Ethnicity", "Residency", "Transfer"],
      [[s["key"], s["level"], s["college"], s["first_gen"], s["pell"], s["race"], s["residency"], s["transfer"]]
       for s in students if s["key"] in served])

DIMS = [("Level", "level"), ("College", "college"), ("First_Gen", "first_gen"), ("Pell_Eligible", "pell"),
        ("Race_Ethnicity", "race"), ("Residency", "residency"), ("Transfer", "transfer")]
enr = []
for ti, (name, _, _) in enumerate(TERMS):
    pop = [s for s in students if ti in s["terms"]]
    enr.append([name, "All", "All Students", len(pop)])
    for dim, attr in DIMS:
        counts = {}
        for s in pop:
            counts[s[attr]] = counts.get(s[attr], 0) + 1
        for g in sorted(counts):
            enr.append([name, dim, g, counts[g]])
write(DATA / "enrollment.csv", ["Term", "Dimension", "Group", "Enrolled"], enr)

# ---------------------------------------------------------------- invalid test files
sample = october[:6]
write(UPLOADS / "test_invalid_rows.csv", HEAD, [
    sample[0], sample[1],
    ["AB12345", "Retriever Essentials", "2026-10-02", "Pantry Visit"],          # raw campus ID, not a key
    [sample[2][0], "Dining Services", "2026-10-02", "Meal"],                   # unknown unit
    [sample[3][0], "Retriever CARE", "2026-13-40", "Care Referral"],          # bad date
    [sample[4][0], "Pride Center", "2026-10-03", ""],                          # missing activity
    sample[5],
])
write(UPLOADS / "test_contains_pii.csv", ["Student_Key", "Student Name", "Email", "Unit", "Date", "Activity_Type"],
      [[r[0], "Jane Doe", "jdoe@umbc.edu", r[1], r[2], r[3]] for r in sample[:3]])

print(f"students in population: {len(students)}; served: {len(served)}")
print(f"service rows bundled: {len(bundled)}; October upload rows: {len(october)}")
for ti in REGULAR:
    print(TERMS[ti][0], "enrolled", sum(1 for s in students if ti in s["terms"]))

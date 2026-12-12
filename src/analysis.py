"""Shared definitions for the repeat-encounter notebook and deliverables."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MAIN_START, MAIN_END = "2016-01-01", "2021-01-01"  # end exclusive


def load_data():
    patients = pd.read_csv(DATA / "patients.csv", dtype={"Id": str})
    encounters = pd.read_csv(DATA / "encounters.csv", dtype={"Id": str, "PATIENT": str})
    patients["DEATH_DT"] = pd.to_datetime(patients["DEATHDATE"], utc=True, errors="coerce")
    patients["BIRTH_DT"] = pd.to_datetime(patients["BIRTHDATE"], utc=True, errors="coerce")
    encounters["START_DT"] = pd.to_datetime(encounters["START"], utc=True, errors="coerce")
    return patients, encounters


def audit_and_clean(patients, encounters):
    death = patients.set_index("Id")["DEATH_DT"]
    clean = encounters.copy()
    clean["DEATH_DT"] = clean["PATIENT"].map(death)
    post_death = clean["DEATH_DT"].notna() & (
        clean["START_DT"].dt.date > clean["DEATH_DT"].dt.date
    )
    audit = {
        "patients": len(patients),
        "encounters": len(encounters),
        "duplicate_patient_ids": int(patients["Id"].duplicated().sum()),
        "duplicate_encounter_ids": int(encounters["Id"].duplicated().sum()),
        "unmatched_patient_ids": int((~encounters["PATIENT"].isin(patients["Id"])).sum()),
        "missing_or_invalid_start": int(encounters["START_DT"].isna().sum()),
        "post_death_rows": int(post_death.sum()),
        "same_time_extra_rows": int(encounters.duplicated(["PATIENT", "START_DT"]).sum()),
    }
    clean = clean.loc[~post_death & clean["START_DT"].notna() & clean["PATIENT"].isin(patients["Id"])].copy()
    return clean, audit


def full_followup_ids(patients, start=MAIN_START, end=MAIN_END):
    """Patients born before the window and alive throughout it.

    The end is exclusive, so a death on the first day after the window
    still allows full follow-up within the window.
    """
    eligible = patients["BIRTH_DT"].lt(start) & (
        patients["DEATH_DT"].isna() | patients["DEATH_DT"].ge(end)
    )
    return set(patients.loc[eligible, "Id"])


def make_window(clean, start, end):
    rows = clean.loc[clean["START_DT"].ge(start) & clean["START_DT"].lt(end)].copy()
    rows = rows.sort_values(["PATIENT", "START_DT", "Id"])
    rows["row_gap_days"] = rows.groupby("PATIENT")["START_DT"].diff().dt.total_seconds() / 86400
    # One patient and one timestamp define one visit. A visit retains all recorded classes.
    visits = (
        rows.groupby(["PATIENT", "START_DT"], as_index=False)
        .agg(classes=("ENCOUNTERCLASS", lambda s: tuple(sorted(set(s.dropna())))), row_count=("Id", "size"))
        .sort_values(["PATIENT", "START_DT"])
    )
    visits["gap_days"] = visits.groupby("PATIENT")["START_DT"].diff().dt.total_seconds() / 86400
    return rows, visits


def class_gap_table(visits):
    # A combined-label visit contributes to each of its component classes.
    exploded = visits.explode("classes").rename(columns={"classes": "class"}).reset_index(drop=True)
    exploded["same_class_gap_days"] = (
        exploded.groupby(["PATIENT", "class"])["START_DT"].diff().dt.total_seconds() / 86400
    )
    table = exploded.groupby("class").agg(
        visits=("PATIENT", "size"),
        patients=("PATIENT", "nunique"),
        gaps=("same_class_gap_days", "count"),
        q1_days=("same_class_gap_days", lambda s: s.quantile(.25)),
        median_days=("same_class_gap_days", "median"),
        q3_days=("same_class_gap_days", lambda s: s.quantile(.75)),
    )
    repeat_patients = exploded.loc[exploded["same_class_gap_days"].notna()].groupby("class")["PATIENT"].nunique()
    table["repeat_patients"] = repeat_patients.reindex(table.index, fill_value=0).astype(int)
    columns = ["visits", "patients", "repeat_patients", "gaps", "median_days", "q1_days", "q3_days"]
    return table[columns].sort_values("median_days"), exploded


def gap_band_table(visits):
    """Mutually exclusive bands covering every nonmissing consecutive-visit gap."""
    gaps = visits["gap_days"].dropna()
    bands = pd.cut(
        gaps,
        bins=[0, 1, 7, 31, 91, 366, float("inf")],
        labels=["<1 day", "1–<7 days", "7–<31 days", "31–<91 days", "91–<366 days", "366+ days"],
        right=False,
        include_lowest=True,
    )
    counts = bands.value_counts(sort=False)
    return pd.DataFrame({"gaps": counts, "share_pct": counts / len(gaps) * 100})


def summary(rows, visits):
    counts = visits.groupby("PATIENT").size()
    gaps = visits["gap_days"].dropna()
    return {
        "patients": int(len(counts)), "rows": int(len(rows)), "visits": int(len(visits)),
        "same_time_groups": int((visits["row_count"] > 1).sum()),
        "merged_extra_rows": int((visits["row_count"] - 1).sum()),
        "single_visit_patients": int((counts == 1).sum()),
        "median_visits": float(counts.median()),
        "visit_q1": float(counts.quantile(.25)), "visit_q3": float(counts.quantile(.75)),
        "gaps": int(len(gaps)), "median_gap": float(gaps.median()),
        "gap_q1": float(gaps.quantile(.25)), "gap_q3": float(gaps.quantile(.75)),
        "raw_gaps": int(rows["row_gap_days"].notna().sum()),
        "raw_zero_gaps": int((rows["row_gap_days"] == 0).sum()),
        "raw_median_gap": float(rows["row_gap_days"].median()),
    }

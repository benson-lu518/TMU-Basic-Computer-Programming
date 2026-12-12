"""The six figures shown in the notebook, report, and presentation."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BLUE = "#163a5f"
TEAL = "#1f8a8a"
ORANGE = "#d87a32"


def count_distribution(visits):
    counts = visits.groupby("PATIENT").size()
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.hist(counts, bins=35, color=TEAL, edgecolor="white")
    ax.set_xscale("log")
    ax.set(title="Visits per patient, 2016–2020", xlabel="Distinct visits per patient (log scale)", ylabel=f"Patients (n={len(counts):,})")
    fig.tight_layout()
    return fig


def gap_distribution(visits):
    gaps = visits["gap_days"].dropna()
    positive = gaps[gaps > 0]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.hist(positive, bins=np.logspace(np.log10(max(.01, positive.min())), np.log10(positive.max()), 42), color=ORANGE, edgecolor="white")
    ax.set_xscale("log")
    ax.set(title="Time between distinct visits, 2016–2020", xlabel="START-to-START days (log scale)", ylabel=f"Gaps (n={len(gaps):,}; positive shown)")
    fig.tight_layout()
    return fig


def class_gaps(class_table):
    table = class_table.sort_values("median_days")
    fig, ax = plt.subplots(figsize=(8, 4.4))
    bars = ax.barh(table.index, table["median_days"], color=BLUE)
    for bar, n in zip(bars, table["gaps"]):
        ax.text(bar.get_width() + 5, bar.get_y() + bar.get_height()/2, f"n={n:,}", va="center", fontsize=8)
    ax.set_xlim(0, table["median_days"].max()*1.3)
    ax.set(title="Repeat gap within each encounter class", xlabel="Median days between visits of the same class")
    fig.tight_layout()
    return fig


def timelines(visits):
    counts = visits.groupby("PATIENT").size().sort_values()
    # Fixed quantile-based sample, so the plot is reproducible and not only high users.
    ranks = [0.125, .375, .625, .875]
    ids = [counts.index[min(round(q*(len(counts)-1)), len(counts)-1)] for q in ranks]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for i, patient in enumerate(ids):
        dates = visits.loc[visits.PATIENT.eq(patient), "START_DT"]
        ax.scatter(dates, np.full(len(dates), i), s=24, color=[TEAL, BLUE, ORANGE, "#7c60a3"][i])
    ax.set_yticks(range(4), [f"Patient {i+1} ({counts.loc[p]} visits)" for i, p in enumerate(ids)])
    ax.set(title="Example patient visit timelines", xlabel="Visit start date", ylim=(-.5, 3.5))
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig


def same_time_effect(stats):
    fig, ax = plt.subplots(figsize=(8, 4.4))
    bars = ax.bar(["Encounter rows", "Distinct visits"], [stats["raw_median_gap"], stats["median_gap"]], color=[ORANGE, TEAL], width=.5)
    for b in bars:
        ax.text(b.get_x()+b.get_width()/2, b.get_height()+.5, f"{b.get_height():.1f} days", ha="center")
    ax.set_ylim(0, max(stats["raw_median_gap"], stats["median_gap"])*1.25)
    ax.set(title="Effect of merging simultaneous records", ylabel="Median consecutive gap (days)")
    fig.tight_layout()
    return fig


def data_quality(audit, stats):
    fig, ax = plt.subplots(figsize=(8, 4.4))
    names = ["Post-death rows removed", "Extra same-time rows in window", "Unmatched patient IDs", "Missing START"]
    values = [audit["post_death_rows"], stats["merged_extra_rows"], audit["unmatched_patient_ids"], audit["missing_or_invalid_start"]]
    bars = ax.barh(names[::-1], values[::-1], color=[TEAL, TEAL, ORANGE, ORANGE][::-1])
    for b in bars:
        ax.text(b.get_width()+8, b.get_y()+b.get_height()/2, f"{b.get_width():.0f}", va="center")
    ax.set_xlim(0, max(values)*1.25)
    ax.set(title="Data audit and visit merging", xlabel="Encounter rows; same-time count uses main window")
    fig.tight_layout()
    return fig

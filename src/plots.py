"""The six figures shown in the notebook, report, and presentation."""

import matplotlib.pyplot as plt
import numpy as np

from analysis import gap_band_table


BLUE = "#163a5f"
TEAL = "#1f8a8a"
ORANGE = "#d87a32"


def count_distribution(visits):
    counts = visits.groupby("PATIENT").size()
    fig, ax = plt.subplots(figsize=(8, 4.4))
    # Use a linear axis for the common range and label the final overflow bin.
    ax.hist(counts[counts < 100], bins=np.arange(0, 105, 5), color=TEAL, edgecolor="white")
    overflow = int((counts >= 100).sum())
    ax.bar(102.5, overflow, width=5, color=TEAL, edgecolor="white")
    ax.set_xlim(0, 105)
    ax.set_xticks([*range(0, 100, 10), 102.5], [*[str(x) for x in range(0, 100, 10)], "100+"])
    ax.text(.98, .92, f"{overflow} patients with 100+ visits\nMaximum: {counts.max()}",
            transform=ax.transAxes, ha="right", va="top", fontsize=9, color=BLUE)
    ax.set(title="Visits per patient, 2016–2020", xlabel="Distinct visits per patient", ylabel=f"Patients (n={len(counts):,})")
    fig.tight_layout()
    return fig


def gap_distribution(visits):
    bands = gap_band_table(visits)
    fig, ax = plt.subplots(figsize=(8, 4.4))
    bars = ax.bar(bands.index.astype(str), bands["gaps"], color=ORANGE, edgecolor="white")
    for bar, row in zip(bars, bands.itertuples()):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+90,
                f"{row.share_pct:.1f}%", ha="center", va="bottom", fontsize=9, color=BLUE)
    ax.set_ylim(0, bands["gaps"].max()*1.16)
    ax.set(title="Gaps between distinct visits, 2016–2020",
           xlabel="START-to-START gap length", ylabel=f"Consecutive visit pairs (n={bands['gaps'].sum():,})")
    ax.tick_params(axis="x", labelrotation=12)
    ax.grid(axis="y", alpha=.18)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig


def class_gaps(class_table):
    table = class_table.sort_values("median_days")
    fig, ax = plt.subplots(figsize=(8, 4.4))
    bars = ax.barh(table.index, table["median_days"], color=BLUE)
    for bar, row in zip(bars, table.itertuples()):
        ax.text(bar.get_width() + 5, bar.get_y() + bar.get_height()/2,
                f"{row.median_days:.0f} days  ·  {row.gaps:,} gaps", va="center", fontsize=8)
    ax.set_xlim(0, 530)
    ax.set_xticks(np.arange(0, 501, 100))
    ax.set(title="Median repeat gap within each encounter class",
           xlabel="Days between visits of the same class")
    ax.grid(axis="x", alpha=.18)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig


def timelines(visits):
    counts = visits.groupby("PATIENT").size().sort_values()
    # Fixed quantile-based sample, so the plot is reproducible and not only high users.
    ranks = [0.125, .375, .625, .875]
    ids = [counts.index[min(round(q*(len(counts)-1)), len(counts)-1)] for q in ranks]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    group_colors = {"Wellness":TEAL, "Ambulatory / outpatient":BLUE, "Acute care":ORANGE}
    shown = set()
    for i, patient in enumerate(ids):
        patient_visits = visits.loc[visits.PATIENT.eq(patient)]
        for row in patient_visits.itertuples():
            classes = set(row.classes)
            group = ("Acute care" if classes & {"urgentcare", "emergency", "inpatient"}
                     else "Ambulatory / outpatient" if classes & {"ambulatory", "outpatient"}
                     else "Wellness")
            ax.scatter(row.START_DT, i, s=28, color=group_colors[group],
                       label=group if group not in shown else None, zorder=3)
            shown.add(group)
    ax.set_yticks(range(4), [f"Patient {i+1} ({counts.loc[p]} visits)" for i, p in enumerate(ids)])
    ax.set(title="Example patient visit timelines, 2016–2020", xlabel="Visit start date", ylim=(-.5, 3.5))
    ax.grid(axis="x", alpha=.18)
    ax.legend(loc="upper center", bbox_to_anchor=(.5,-.18), ncol=3, frameon=False, fontsize=8)
    fig.autofmt_xdate()
    fig.tight_layout(rect=(0,.05,1,1))
    return fig


def same_time_effect(stats):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8, 4.4))
    labels = ["Rows", "Merged visits"]
    for ax, values, title, unit in [
        (ax1, [stats["raw_median_gap"], stats["median_gap"]], "Median gap", "days"),
        (ax2, [stats["raw_zero_gaps"], 0], "Zero-day gaps", "pairs"),
    ]:
        bars = ax.bar(labels, values, color=[ORANGE, TEAL], width=.55)
        ax.set_ylim(0, max(values)*1.25 if max(values) else 1)
        ax.set_title(title)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+max(values)*.035,
                    f"{value:,.1f} {unit}" if unit=="days" else f"{int(value):,} {unit}",
                    ha="center", va="bottom", fontsize=9)
    fig.suptitle("Effect of merging simultaneous encounter rows")
    fig.text(.5,.02,f"Same 2016–2020 cohort · {stats['raw_gaps']:,} row pairs → {stats['gaps']:,} visit pairs",
             ha="center", fontsize=9, color=BLUE)
    fig.tight_layout(rect=(0,.055,1,.93))
    return fig


def followup_sensitivity(stats, full_stats):
    """Show the cohort restriction without changing the observation window."""
    fig, ax = plt.subplots(figsize=(8, 4.4))
    labels = [f"All in-window patients\n(n={stats['patients']:,})",
              f"Full five-year follow-up\n(n={full_stats['patients']:,})"]
    values = [stats["median_gap"], full_stats["median_gap"]]
    bars = ax.bar(labels, values, color=[BLUE, TEAL], width=.48)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x()+bar.get_width()/2, value+.65, f"{value:.1f} days",
                ha="center", va="bottom", fontsize=12, color=BLUE, weight="bold")
    ax.set_ylim(0, 40)
    ax.set_yticks(np.arange(0, 41, 10))
    ax.set(title="Full-follow-up sensitivity, 2016–2020",
           ylabel="Pooled median gap between distinct visits (days)")
    ax.grid(axis="y", alpha=.18)
    ax.set_axisbelow(True)
    fig.text(.5,.02,
             f"Same window and visit rules · {stats['patients']-full_stats['patients']} partial-follow-up patients excluded",
             ha="center", fontsize=9, color=BLUE)
    fig.tight_layout(rect=(0,.045,1,1))
    return fig

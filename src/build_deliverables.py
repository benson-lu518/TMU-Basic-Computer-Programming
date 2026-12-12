"""Regenerate the notebook, figures, PDF report, and slide deck from one analysis."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat as nbf
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from analysis import ROOT, MAIN_START, MAIN_END, load_data, audit_and_clean, full_followup_ids, make_window, class_gap_table, gap_band_table, summary
from plots import count_distribution, gap_distribution, class_gaps, timelines, same_time_effect, followup_sensitivity


REPORT = ROOT / "report"
FIGURES = REPORT / "figures"
FIGURES.mkdir(exist_ok=True)
p, e = load_data()
clean, audit = audit_and_clean(p, e)
rows, visits = make_window(clean, MAIN_START, MAIN_END)
full_ids = full_followup_ids(p)
sens_rows, sens_visits = make_window(clean.loc[clean["PATIENT"].isin(full_ids)], MAIN_START, MAIN_END)
stats, sens = summary(rows, visits), summary(sens_rows, sens_visits)
classes, exploded = class_gap_table(visits)
bands = gap_band_table(visits)
fig_funcs = [
    (count_distribution, (visits,)), (gap_distribution, (visits,)),
    (class_gaps, (classes,)), (timelines, (visits,)),
    (same_time_effect, (stats,)), (followup_sensitivity, (stats, sens)),
]
for i, (fn, args) in enumerate(fig_funcs, 1):
    fig = fn(*args)
    fig.savefig(FIGURES / f"figure_{i}.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_notebook():
    md = nbf.v4.new_markdown_cell
    code = nbf.v4.new_code_cell
    nb = nbf.v4.new_notebook()
    nb.cells = [
        md("# Repeat encounters in simulated health records\n\nBasic Computer Programming, Final Project 04. This descriptive analysis uses the **November 2021 Synthea 1K CSV** release. Run the notebook from the project root. The two input files are `data/patients.csv` and `data/encounters.csv`. The records are synthetic."),
        code("import sys\nfrom pathlib import Path\nimport matplotlib.pyplot as plt\nimport pandas as pd\nsys.path.insert(0, str(Path.cwd() / 'src') if (Path.cwd() / 'src').exists() else str(Path.cwd()))\nfrom analysis import *\nfrom plots import *"),
        md("## 1. Data audit\nCheck unique IDs, the encounter-to-patient join, timestamps, simultaneous records, and records after death. An encounter is post-death only when its START **date is later** than DEATHDATE; encounters on the death date remain."),
        code("patients, encounters = load_data()\nclean, audit = audit_and_clean(patients, encounters)\ndisplay(pd.DataFrame.from_dict(audit, orient='index', columns=['count']))"),
        md("**Interpretation.** The source has 1,163 patients and 61,459 encounters. IDs and links are valid, and START is present. Excluding 165 post-death rows prevents impossible later visits from entering the analysis. Same-time records may describe multiple classes at one visit."),
        md("## 2. Main cohort and visit variables\nThe main window is **2016-01-01 through 2020-12-31**, inclusive. Patients enter if they have at least one valid encounter in the window. A patient plus exact START timestamp defines one visit. The visit retains all encounter classes. The first visit and single-visit patients have no gap. Gaps use fractional START-to-START days."),
        code("rows, visits = make_window(clean, MAIN_START, MAIN_END)\nstats = summary(rows, visits)\ndisplay(pd.DataFrame.from_dict(stats, orient='index', columns=['value']))"),
        md(f"**Interpretation.** {stats['rows']:,} encounter rows become {stats['visits']:,} distinct visits for {stats['patients']:,} patients. The pooled median of {stats['gaps']:,} consecutive-visit gaps is {stats['median_gap']:.1f} days. The {stats['single_visit_patients']} patients with one visit contribute to visit counts but not gaps."),
        md("## 3. Visit counts and consecutive gaps"),
        code("fig = count_distribution(visits); plt.show()\ngap_bands = gap_band_table(visits)\ndisplay(gap_bands.round(1))\nfig = gap_distribution(visits); plt.show()"),
        md(f"**Interpretation.** Visit counts are skewed across {stats['patients']:,} patients. The most common gap band is 7–<31 days ({bands.loc['7–<31 days', 'share_pct']:.1f}% of {stats['gaps']:,} consecutive visit pairs). The final bar of Figure 1 groups patients with 100 or more visits; Figure 2 covers every nonmissing gap in mutually exclusive bands."),
        md("## 4. Within-class repeat gaps\nA visit with several classes contributes once to each class. For each patient and class, calculate the time since that patient's previous visit containing the **same class**. A class's first visit has no within-class gap."),
        code("class_table, exploded = class_gap_table(visits)\ndisplay(class_table.round(1))\nfig = class_gaps(class_table); plt.show()"),
        md("**Interpretation.** These medians describe recurrence within a class. The table reports the number of visits, patients, patients with repeat visits of the class, gap pairs, and the gap IQR. Class visit counts may sum above the distinct-visit total because combined-class visits contribute to each class."),
        md("## 5. Patient timelines and same-time sensitivity\nThe timelines use one patient near each visit-count octile midpoint. The sensitivity comparison changes the unit from encounter rows to distinct visits."),
        code("fig = timelines(visits); plt.show()\nfig = same_time_effect(stats); plt.show()\ndisplay(pd.DataFrame({'approach':['Rows','Distinct visits'], 'pairs':[stats['raw_gaps'],stats['gaps']], 'zero_day_pairs':[stats['raw_zero_gaps'],int((visits.gap_days==0).sum())], 'median_days':[stats['raw_median_gap'],stats['median_gap']]}).round(1))"),
        md(f"**Interpretation.** Merging {stats['merged_extra_rows']} additional same-time rows removes artificial zero-day pairs. The pooled median gap changes from {stats['raw_median_gap']:.1f} to {stats['median_gap']:.1f} days. Timelines illustrate variation; they are examples, not representative estimates."),
        md("## 6. Full-follow-up sensitivity\nRepeat the **same 2016–2020 window** after restricting the main cohort to patients born before 1 January 2016 and alive through 31 December 2020. This isolates the effect of including patients with partial follow-up; all other processing rules stay the same."),
        code("full_ids = full_followup_ids(patients)\nsens_rows, sens_visits = make_window(clean.loc[clean.PATIENT.isin(full_ids)], MAIN_START, MAIN_END)\nsens_stats = summary(sens_rows, sens_visits)\ndisplay(pd.DataFrame({'all_in_window':stats, 'full_followup':sens_stats}).loc[['patients','rows','visits','median_visits','gaps','median_gap','gap_q1','gap_q3']].round(1))\nfig = followup_sensitivity(stats, sens_stats); plt.show()\nsens_classes, _ = class_gap_table(sens_visits)\ndisplay(pd.DataFrame({'main_median_days':class_table.median_days, 'full_followup_median_days':sens_classes.median_days}).round(1))"),
        md(f"**Interpretation.** Full-follow-up restriction leaves {sens['patients']:,} patients and changes the pooled median gap from {stats['median_gap']:.1f} to {sens['median_gap']:.1f} days; the median visits per patient remains {sens['median_visits']:.0f}. The simulated data and bounded observation histories limit generalization. These descriptive patterns do not indicate clinical need or causation."),
        md("## Source\nSynthea, *1K Sample Synthetic Patient Records, CSV*, November 2021 archive, [download page](https://synthetichealth.github.io/downloads.html). Walonoski J et al., *JAMIA* 2018;25(3):230–238. doi:10.1093/jamia/ocx079."),
    ]
    nb.metadata.kernelspec = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nbf.write(nb, ROOT / "src" / "Repeat_Encounters_EDA.ipynb")


def make_pdf():
    path = REPORT / "Final_Report.pdf"
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TitleCustom", parent=styles["Title"], fontSize=23, leading=29, textColor=colors.HexColor("#163a5f"), alignment=TA_CENTER, spaceAfter=18))
    styles.add(ParagraphStyle(name="BodyCustom", parent=styles["BodyText"], fontSize=10.5, leading=15, spaceAfter=9))
    styles.add(ParagraphStyle(name="HeadCustom", parent=styles["Heading2"], textColor=colors.HexColor("#163a5f"), spaceBefore=13, spaceAfter=7))
    doc = SimpleDocTemplate(str(path), pagesize=(8.27*inch, 11.69*inch), leftMargin=.72*inch, rightMargin=.72*inch, topMargin=.68*inch, bottomMargin=.63*inch)
    story = []
    def para(t, style="BodyCustom"): story.append(Paragraph(t, styles[style]))
    def img(n, width=5.5*inch):
        from PIL import Image as PILImage
        im = PILImage.open(FIGURES / f"figure_{n}.png")
        story.append(Image(str(FIGURES / f"figure_{n}.png"), width=width, height=width*im.height/im.width))
    def table(data, widths=None):
        t=Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#163a5f")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#c5d2db")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f1f6f8")]),("VALIGN",(0,0),(-1,-1),"TOP"),("FONTSIZE",(0,0),(-1,-1),9),("BOTTOMPADDING",(0,0),(-1,-1),6),("TOPPADDING",(0,0),(-1,-1),6)]))
        story.append(t)
    para("Repeat Encounters in Simulated Health Records", "TitleCustom")
    para("Basic Computer Programming · Final Project 04", "BodyCustom")
    story.append(Spacer(1, .7*inch))
    para("Descriptive exploratory analysis of the Synthea 1K sample", "BodyCustom")
    para("2016–2020 main cohort  |  Full five-year follow-up sensitivity", "BodyCustom")
    story.append(PageBreak())
    para("Background and objective", "HeadCustom")
    para("This descriptive exploratory analysis asks how encounter counts and time between visits vary across simulated patients. It uses the November 2021 Synthea 1K CSV archive. The records are synthetic and cannot estimate real-world use of care.")
    para("Data and cleaning", "HeadCustom")
    para(f"The source contains {audit['patients']:,} patient rows and {audit['encounters']:,} encounter rows. Patient and encounter IDs are unique; all encounters link to a patient and have a valid START timestamp. We removed {audit['post_death_rows']} encounters dated after the recorded death date. An encounter on the death date is retained. The main window covers 1 January 2016 to 31 December 2020; patients enter with at least one valid in-window encounter.")
    para("Variable processing", "HeadCustom")
    para(f"A patient plus an identical START timestamp counts as one visit; its label retains every recorded encounter class. This turns {stats['rows']:,} main-window encounter rows into {stats['visits']:,} visits, merging {stats['merged_extra_rows']} additional rows across {stats['same_time_groups']} same-time groups. Visit gaps are fractional START-to-START days. The first visit has no gap. Within-class gaps compare successive visits containing the same class. A visit with multiple classes contributes to each applicable class.")
    para("Main results", "HeadCustom")
    table([["Measure","All in-window patients","Full five-year follow-up"],["Patients",f"{stats['patients']:,}",f"{sens['patients']:,}"],["Encounter rows",f"{stats['rows']:,}",f"{sens['rows']:,}"],["Distinct visits",f"{stats['visits']:,}",f"{sens['visits']:,}"],["Median visits/patient",f"{stats['median_visits']:.0f}",f"{sens['median_visits']:.0f}"],["Consecutive gaps",f"{stats['gaps']:,}",f"{sens['gaps']:,}"],["Median gap (days)",f"{stats['median_gap']:.1f}",f"{sens['median_gap']:.1f}"]],[2.5*inch,2.0*inch,2.0*inch])
    para(f"Both columns use 2016–2020. The sensitivity cohort keeps patients born before 2016 and alive through 2020, excluding {stats['patients']-sens['patients']} main-cohort patients with partial follow-up.")
    para(f"The main cohort has a median of {stats['median_visits']:.0f} visits per patient (IQR {stats['visit_q1']:.0f}–{stats['visit_q3']:.0f}) and a pooled median gap of {stats['median_gap']:.1f} days (IQR {stats['gap_q1']:.0f}–{stats['gap_q3']:.1f}). {stats['single_visit_patients']} patients have one visit and therefore no gap.")
    img(1)
    para("Visit gaps and encounter classes", "HeadCustom")
    img(2)
    para(f"The largest band is 7–&lt;31 days: {int(bands.loc['7–<31 days', 'gaps']):,} of {stats['gaps']:,} gaps ({bands.loc['7–<31 days', 'share_pct']:.1f}%). Bands cover all nonmissing consecutive-visit gaps.")
    table([["Class","Visits","Patients","Repeat patients","Gaps","Median (IQR), days"]]+[[str(idx),f"{int(r.visits):,}",f"{int(r.patients):,}",f"{int(r.repeat_patients):,}",f"{int(r.gaps):,}",f"{r.median_days:.1f} ({r.q1_days:.1f}–{r.q3_days:.1f})"] for idx,r in classes.iterrows()],[1.05*inch,.70*inch,.75*inch,.93*inch,.70*inch,1.63*inch])
    para("Each class median measures time to the next visit of that same class. Multiple-class visits appear in each applicable class, so class visit counts need not sum to the total distinct visits.")
    img(3)
    para("Timelines and sensitivity checks", "HeadCustom")
    img(4)
    para(f"Keeping encounter rows gives {stats['raw_zero_gaps']} same-time zero-day pairs and a median gap of {stats['raw_median_gap']:.1f} days. Merging simultaneous rows gives {stats['gaps']:,} distinct-visit pairs and a median of {stats['median_gap']:.1f} days.")
    img(5)
    img(6)
    para("Three key findings", "HeadCustom")
    para(f"1. Encounter use varies substantially: the median patient has {stats['median_visits']:.0f} visits, while the distribution has a long right tail. 2. The pooled median time between distinct visits is {stats['median_gap']:.1f} days, with a wide interquartile range. 3. Same-time handling changes that median by {stats['median_gap']-stats['raw_median_gap']:.1f} days; repeat gaps also differ considerably by encounter class.")
    para("Full five-year follow-up sensitivity", "HeadCustom")
    para(f"Restricting the 2016–2020 cohort to patients observed for the full period leaves {sens['patients']:,} patients, {sens['visits']:,} visits and a {sens['median_gap']:.1f}-day pooled median gap. The main result is similar after this restriction, although partial-follow-up patients have less time to accumulate visits.")
    para("Discussion and limitations", "HeadCustom")
    para("First, Synthea generates simulated records; the patterns cannot be generalized to real patients or interpreted as clinical need. Second, people have unequal observed histories within the fixed window, so counts and gaps depend on cohort inclusion. Restricting to full follow-up checks this choice but excludes patients born or deceased during the period. These are descriptive associations, not causal findings.")
    para("Conclusion", "HeadCustom")
    para("A consistent visit definition and data release make the results comparable across notebook, report, and slides. The full-follow-up and row-level comparisons show how cohort inclusion and same-time handling affect the five-year results.")
    para("Source", "HeadCustom")
    para("Synthea, 1K Sample Synthetic Patient Records, CSV (November 2021). https://synthetichealth.github.io/downloads.html. Walonoski J et al. JAMIA. 2018;25(3):230–238. doi:10.1093/jamia/ocx079.")
    doc.build(story)


def make_ppt():
    from style_presentation import build_presentation
    return build_presentation(REPORT, audit, stats, sens, bands, classes)


if __name__ == "__main__":
    make_notebook()
    make_pdf()
    make_ppt()
    print("Updated notebook, six figures, PDF report, and 10-slide presentation.")

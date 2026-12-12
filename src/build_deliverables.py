"""Regenerate the notebook, figures, PDF report, and slide deck from one analysis."""

from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat as nbf
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

from analysis import ROOT, MAIN_START, MAIN_END, SENS_START, SENS_END, load_data, audit_and_clean, make_window, class_gap_table, summary
from plots import count_distribution, gap_distribution, class_gaps, timelines, same_time_effect, data_quality


REPORT = ROOT / "report"
FIGURES = REPORT / "figures"
FIGURES.mkdir(exist_ok=True)
p, e = load_data()
clean, audit = audit_and_clean(p, e)
rows, visits = make_window(clean, MAIN_START, MAIN_END)
sens_rows, sens_visits = make_window(clean, SENS_START, SENS_END)
stats, sens = summary(rows, visits), summary(sens_rows, sens_visits)
classes, exploded = class_gap_table(visits)
fig_funcs = [
    (count_distribution, (visits,)), (gap_distribution, (visits,)),
    (class_gaps, (classes,)), (timelines, (visits,)),
    (same_time_effect, (stats,)), (data_quality, (audit, stats)),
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
        md("**Interpretation.** The source has 1,163 patients and 61,459 encounters. IDs and links are valid, and START is present. Excluding 165 post-death rows prevents impossible later visits from entering either window. Same-time records may describe multiple classes at one visit."),
        md("## 2. Main cohort and visit variables\nThe main window is **2016-01-01 through 2020-12-31**, inclusive. Patients enter if they have at least one valid encounter in the window. A patient plus exact START timestamp defines one visit. The visit retains all encounter classes. The first visit and single-visit patients have no gap. Gaps use fractional START-to-START days."),
        code("rows, visits = make_window(clean, MAIN_START, MAIN_END)\nstats = summary(rows, visits)\ndisplay(pd.DataFrame.from_dict(stats, orient='index', columns=['value']))"),
        md(f"**Interpretation.** {stats['rows']:,} encounter rows become {stats['visits']:,} distinct visits for {stats['patients']:,} patients. The pooled median of {stats['gaps']:,} consecutive-visit gaps is {stats['median_gap']:.1f} days. The {stats['single_visit_patients']} patients with one visit contribute to visit counts but not gaps."),
        md("## 3. Visit counts and consecutive gaps"),
        code("fig = count_distribution(visits); plt.show()\nfig = gap_distribution(visits); plt.show()"),
        md("**Interpretation.** Visit counts are skewed across patients. The gap plot shows positive gaps on a log axis; all gaps, including zero-length intervals between distinct timestamps if present, remain in the median. The count denominator is patients and the gap denominator is visit pairs."),
        md("## 4. Within-class repeat gaps\nA visit with several classes contributes once to each class. For each patient and class, calculate the time since that patient's previous visit containing the **same class**. A class's first visit has no within-class gap."),
        code("class_table, exploded = class_gap_table(visits)\ndisplay(class_table.round(1))\nfig = class_gaps(class_table); plt.show()"),
        md("**Interpretation.** These medians describe recurrence within a class. A wellness-to-wellness gap must not be compared with a gap from any earlier class to a later wellness visit."),
        md("## 5. Patient timelines and same-time sensitivity\nThe timelines use one patient near each visit-count octile midpoint. The sensitivity comparison changes the unit from encounter rows to distinct visits."),
        code("fig = timelines(visits); plt.show()\nfig = same_time_effect(stats); plt.show()\ndisplay(pd.DataFrame({'approach':['Rows','Distinct visits'], 'pairs':[stats['raw_gaps'],stats['gaps']], 'zero_day_pairs':[stats['raw_zero_gaps'],int((visits.gap_days==0).sum())], 'median_days':[stats['raw_median_gap'],stats['median_gap']]}).round(1))"),
        md(f"**Interpretation.** Merging {stats['merged_extra_rows']} additional same-time rows removes artificial zero-day pairs. The pooled median gap changes from {stats['raw_median_gap']:.1f} to {stats['median_gap']:.1f} days. Timelines illustrate variation; they are examples, not representative estimates."),
        md("## 6. Data-quality figure and 10-year sensitivity\nThe sensitivity window is **2011-11-20 through 2021-11-19**, inclusive, with the same inclusion and cleaning rules. It includes simulator-related bursts; compare broad patterns, not individual patient trajectories."),
        code("fig = data_quality(audit, stats); plt.show()\nsens_rows, sens_visits = make_window(clean, SENS_START, SENS_END)\nsens_stats = summary(sens_rows, sens_visits)\ndisplay(pd.DataFrame({'2016–2020':stats, '2011–2021':sens_stats}).loc[['patients','rows','visits','median_visits','gaps','median_gap','gap_q1','gap_q3']].round(1))\nsens_classes, _ = class_gap_table(sens_visits)\ndisplay(pd.DataFrame({'main_median_days':class_table.median_days, 'ten_year_median_days':sens_classes.median_days}).round(1))"),
        md("**Interpretation.** The longer window yields more visits per patient and can reveal longer intervals for rare classes. Cohorts differ because inclusion is evaluated in each window. The simulated data and incomplete observation histories limit generalization; these descriptive patterns do not indicate clinical need or causation."),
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
    para("Main period: 2016–2020  |  Sensitivity period: 2011–2021", "BodyCustom")
    story.append(PageBreak())
    para("Background and objective", "HeadCustom")
    para("This descriptive exploratory analysis asks how encounter counts and time between visits vary across simulated patients. It uses the November 2021 Synthea 1K CSV archive. The records are synthetic and cannot estimate real-world use of care.")
    para("Data and cleaning", "HeadCustom")
    para(f"The source contains {audit['patients']:,} patient rows and {audit['encounters']:,} encounter rows. Patient and encounter IDs are unique; all encounters link to a patient and have a valid START timestamp. We removed {audit['post_death_rows']} encounters dated after the recorded death date. An encounter on the death date is retained. The main window covers 1 January 2016 to 31 December 2020; patients enter with at least one valid in-window encounter.")
    para("Variable processing", "HeadCustom")
    para(f"A patient plus an identical START timestamp counts as one visit; its label retains every recorded encounter class. This turns {stats['rows']:,} main-window encounter rows into {stats['visits']:,} visits, merging {stats['merged_extra_rows']} additional rows across {stats['same_time_groups']} same-time groups. Visit gaps are fractional START-to-START days. The first visit has no gap. Within-class gaps compare successive visits containing the same class. A visit with multiple classes contributes to each applicable class.")
    para("Main results", "HeadCustom")
    table([["Measure","2016–2020 main","2011–2021 sensitivity"],["Patients",f"{stats['patients']:,}",f"{sens['patients']:,}"],["Encounter rows",f"{stats['rows']:,}",f"{sens['rows']:,}"],["Distinct visits",f"{stats['visits']:,}",f"{sens['visits']:,}"],["Median visits/patient",f"{stats['median_visits']:.0f}",f"{sens['median_visits']:.0f}"],["Consecutive gaps",f"{stats['gaps']:,}",f"{sens['gaps']:,}"],["Median gap (days)",f"{stats['median_gap']:.1f}",f"{sens['median_gap']:.1f}"]],[2.5*inch,2.0*inch,2.0*inch])
    para(f"The main cohort has a median of {stats['median_visits']:.0f} visits per patient (IQR {stats['visit_q1']:.0f}–{stats['visit_q3']:.0f}) and a pooled median gap of {stats['median_gap']:.1f} days (IQR {stats['gap_q1']:.0f}–{stats['gap_q3']:.1f}). {stats['single_visit_patients']} patients have one visit and therefore no gap.")
    img(1)
    para("Visit gaps and encounter classes", "HeadCustom")
    img(2)
    table([["Class","Visits","Repeat gaps","Median days"]]+[[str(idx),f"{int(r.visits):,}",f"{int(r.gaps):,}",f"{r.median_days:.1f}"] for idx,r in classes.iterrows()],[1.8*inch,1.1*inch,1.4*inch,1.2*inch])
    para("Each class median measures time to the next visit of that same class. Multiple-class visits appear in each applicable class, so class visit counts need not sum to the total distinct visits.")
    img(3)
    para("Timelines, data quality, and sensitivity", "HeadCustom")
    img(4)
    para(f"Keeping encounter rows gives {stats['raw_zero_gaps']} same-time zero-day pairs and a median gap of {stats['raw_median_gap']:.1f} days. Merging simultaneous rows gives {stats['gaps']:,} distinct-visit pairs and a median of {stats['median_gap']:.1f} days.")
    img(5)
    img(6)
    para("Three key findings", "HeadCustom")
    para(f"1. Encounter use varies substantially: the median patient has {stats['median_visits']:.0f} visits, while the distribution has a long right tail. 2. The pooled median time between distinct visits is {stats['median_gap']:.1f} days, with a wide interquartile range. 3. Same-time handling changes that median by {stats['median_gap']-stats['raw_median_gap']:.1f} days; repeat gaps also differ considerably by encounter class.")
    para("Ten-year sensitivity", "HeadCustom")
    para(f"Applying the same rules to 20 November 2011–19 November 2021 gives {sens['patients']:,} patients, {sens['visits']:,} visits and a {sens['median_gap']:.1f}-day pooled median gap. The window includes simulator-related bursts, so differences reflect both duration and when records were generated. Cohorts are evaluated separately in each window.")
    para("Discussion and limitations", "HeadCustom")
    para("First, Synthea generates simulated records; the patterns cannot be generalized to real patients or interpreted as clinical need. Second, people have unequal observed histories within a fixed window, so counts and gaps depend on the selected dates and cohort rule. Long gaps for rare classes are especially sensitive to the window length. These are descriptive associations, not causal findings.")
    para("Conclusion", "HeadCustom")
    para("A consistent visit definition and data release make the results comparable across notebook, report, and slides. The most defensible summary is the five-year main cohort, with the ten-year period and row-level calculation showing how two design choices affect the numbers.")
    para("Source", "HeadCustom")
    para("Synthea, 1K Sample Synthetic Patient Records, CSV (November 2021). https://synthetichealth.github.io/downloads.html. Walonoski J et al. JAMIA. 2018;25(3):230–238. doi:10.1093/jamia/ocx079.")
    doc.build(story)


def make_ppt():
    prs=Presentation()
    prs.slide_width=Inches(13.333); prs.slide_height=Inches(7.5)
    navy=RGBColor(22,58,95); teal=RGBColor(31,138,138); gray=RGBColor(78,91,103)
    def box(slide,text,x,y,w,h,size=23,bold=False,color=navy):
        sh=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
        tf=sh.text_frame; tf.word_wrap=True; tf.text=text
        for paragraph in tf.paragraphs:
            for run in paragraph.runs: run.font.name="Aptos"; run.font.size=Pt(size); run.font.bold=bold; run.font.color.rgb=color
        return sh
    def slide(title,body="",figure=None,notes=""):
        s=prs.slides.add_slide(prs.slide_layouts[6]); box(s,title,.65,.4,12,1,30,True)
        if figure:
            s.shapes.add_picture(str(FIGURES/f"figure_{figure}.png"),Inches(.8),Inches(1.55),width=Inches(7.5))
            if body: box(s,body,8.55,1.85,3.9,4.8,20,False,gray)
        elif body: box(s,body,.85,1.7,11.6,4.6,26,False,gray)
        box(s,f"Basic Computer Programming  ·  Final Project 04                                        {len(prs.slides):02d}",.65,7.12,12,.3,10,False,teal)
        if notes: s.notes_slide.notes_text_frame.text=notes
        return s
    slide("Repeat encounters in simulated health records","How do encounter counts and time between visits vary across synthetic patients?\n\nNovember 2021 Synthea 1K CSV · 2016–2020 main window",notes="Introduce the question and the synthetic sample. About one minute.")
    slide("The source and cohort",f"{audit['patients']:,} patients · {audit['encounters']:,} encounter rows in source\n\n{stats['patients']:,} patients with ≥1 visit in 2016–2020\n\n{audit['post_death_rows']} post-death rows removed",notes="Explain the cohort and data cleaning. About one minute.")
    slide("One timestamp defines one visit",f"{stats['rows']:,} encounter rows → {stats['visits']:,} visits\n\nKeep every recorded class on a merged visit.\n\nGaps use consecutive visit START times.",notes="Explain simultaneous records and class labels. About one minute.")
    slide("Visit counts vary widely",f"Median {stats['median_visits']:.0f} visits per patient\nMiddle 50%: {stats['visit_q1']:.0f}–{stats['visit_q3']:.0f} visits",1,notes="Describe the distribution and patient denominator. About one minute.")
    slide("Typical gap: 33 days",f"{stats['gaps']:,} consecutive visit pairs\nMedian {stats['median_gap']:.0f} days\nMiddle 50%: {stats['gap_q1']:.0f}–{stats['gap_q3']:.0f} days",2,notes="Point out the log scale and broad spread. About one minute.")
    slide("Repeat gaps depend on class","The measure is from one visit containing a class to the next visit containing that same class.\n\nCombined-class visits contribute to each relevant class.",3,notes="Clarify why within-class gaps differ from time since any previous visit. About one and a half minutes.")
    slide("Individual timelines show variation","Four patients selected across the visit-count distribution.\n\nExamples illustrate different rhythms; they are not estimates for the cohort.",4,notes="Show individual variation. About one minute.")
    slide("Merging same-time rows changes a result",f"{stats['raw_zero_gaps']} zero-day row pairs disappear.\n\nMedian gap: {stats['raw_median_gap']:.1f} → {stats['median_gap']:.1f} days.",5,notes="This is the required processing-decision comparison. About one and a half minutes.")
    slide("Ten-year sensitivity",f"2011-11-20 to 2021-11-19\n\n{sens['patients']:,} patients · {sens['visits']:,} visits\n\nMedian gap {sens['median_gap']:.1f} days\n\nLonger observation also includes simulator bursts.",notes="Describe the longer window and its limitations. About one minute.")
    slide("Findings and limits",f"Counts have a long right tail; gaps vary by class and definition.\n\nSynthetic data cannot describe real patient behavior.\n\nUnequal observed histories and window choice affect counts and gaps.\n\nSource: Synthea November 2021 1K CSV; Walonoski et al., JAMIA 2018.",notes="Close with three findings and two limitations. About one minute.")
    prs.save(REPORT/"Repeat_Encounters_Presentation.pptx")


if __name__ == "__main__":
    make_notebook()
    make_pdf()
    make_ppt()
    print("Updated notebook, six figures, PDF report, and 10-slide presentation.")

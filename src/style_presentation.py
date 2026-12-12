"""Build the polished ten-slide presentation from the shared analysis results."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


NAVY = RGBColor(18, 45, 73)
TEAL = RGBColor(27, 132, 137)
ORANGE = RGBColor(226, 126, 57)
INK = RGBColor(33, 50, 65)
MUTED = RGBColor(91, 110, 123)
PAPER = RGBColor(247, 250, 251)
WHITE = RGBColor(255, 255, 255)
PALE = RGBColor(229, 240, 241)


def build_presentation(report_dir: Path, audit: dict, stats: dict, sens: dict):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    figures = report_dir / "figures"

    def rect(slide, x, y, w, h, fill, radius=False):
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                                       Inches(x), Inches(y), Inches(w), Inches(h))
        shape.fill.solid(); shape.fill.fore_color.rgb = fill
        shape.line.fill.background()
        if radius:
            try: shape.adjustments[0] = .12
            except Exception: pass
        return shape

    def text(slide, value, x, y, w, h, size=22, color=INK, bold=False, align=None):
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = shape.text_frame; tf.clear(); tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(.01)
        tf.margin_top = tf.margin_bottom = Inches(.01)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for i, line in enumerate(value.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = line
            p.space_after = Pt(4)
            if align: p.alignment = align
            for run in p.runs:
                run.font.name = "Aptos"
                run.font.size = Pt(size)
                run.font.bold = bold
                run.font.color.rgb = color
        return shape

    def base(title, number, eyebrow="REPEAT ENCOUNTERS"):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.background.fill.solid(); slide.background.fill.fore_color.rgb = PAPER
        rect(slide, 0, 0, .14, 7.5, TEAL)
        text(slide, eyebrow, .58, .34, 6, .25, 10, TEAL, True)
        text(slide, title, .58, .78, 12.05, .68, 31, NAVY, True)
        rect(slide, .58, 6.94, 12.16, .014, RGBColor(210, 224, 229))
        text(slide, "Basic Computer Programming  •  Final Project 04", .58, 7.04, 8, .22, 10, MUTED)
        text(slide, f"{number:02d} / 10", 11.75, 7.03, 1, .23, 10, TEAL, True, PP_ALIGN.RIGHT)
        return slide

    def notes(slide, value):
        slide.notes_slide.notes_text_frame.text = value

    def metric(slide, value, label, x, y, w=3.45):
        rect(slide, x, y, w, 1.62, WHITE, True)
        rect(slide, x, y, .075, 1.62, TEAL)
        text(slide, value, x+.24, y+.22, w-.45, .66, 34, NAVY, True)
        text(slide, label, x+.24, y+1.02, w-.45, .35, 15, MUTED)

    def chart_slide(number, title, figure, takeaway, detail, note):
        slide = base(title, number)
        rect(slide, .58, 1.62, 8.55, 4.99, WHITE, True)
        slide.shapes.add_picture(str(figures / f"figure_{figure}.png"), Inches(.83), Inches(1.89), width=Inches(8.08))
        rect(slide, 9.38, 1.62, 3.36, 4.99, PALE, True)
        rect(slide, 9.68, 1.96, .54, .06, ORANGE)
        text(slide, takeaway, 9.68, 2.25, 2.76, 1.95, 27, NAVY, True)
        text(slide, detail, 9.68, 4.5, 2.74, 1.5, 16, INK)
        notes(slide, note)
        return slide

    # 1. Cover
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = NAVY
    rect(s, .75, .72, .12, 5.96, TEAL)
    text(s, "BASIC COMPUTER PROGRAMMING  /  FINAL PROJECT 04", 1.15, .84, 10.7, .38, 15, RGBColor(147, 215, 217), True)
    text(s, "Repeat encounters\nin simulated health records", 1.15, 1.65, 10.85, 2.5, 48, WHITE, True)
    text(s, "How visit counts and time between visits vary across synthetic patients", 1.2, 4.48, 10.5, .85, 25, RGBColor(220, 234, 238))
    rect(s, 1.2, 6.05, 5.9, .58, TEAL, True)
    text(s, "Synthea 1K CSV  •  November 2021 release", 1.42, 6.15, 5.5, .34, 15, WHITE, True)
    notes(s, "Introduce the descriptive question and explain that all records are synthetic. About one minute.")

    # 2. Source and cohort
    s = base("A consistent source and cohort", 2)
    metric(s, f"{audit['patients']:,}", "patient rows in source", .65, 1.9)
    metric(s, f"{audit['encounters']:,}", "encounter rows in source", 4.94, 1.9)
    metric(s, f"{audit['post_death_rows']:,}", "post-death rows excluded", 9.23, 1.9)
    rect(s, .65, 4.1, 12.0, 1.77, NAVY, True)
    text(s, f"{stats['patients']:,} patients", 1.02, 4.38, 4.0, .65, 32, WHITE, True)
    text(s, "with at least one valid encounter in 2016–2020", 5.03, 4.47, 7.05, .55, 22, WHITE)
    notes(s, "The November 2021 CSV has 1,163 patients and 61,459 encounters. Explain post-death filtering and the at-least-one-encounter cohort rule. About one minute.")

    # 3. Visit definition
    s = base("One timestamp counts as one visit", 3)
    text(s, "Same patient + identical START time", .72, 1.74, 11.9, .5, 21, MUTED)
    metric(s, f"{stats['rows']:,}", "encounter rows", .72, 2.6, 3.45)
    text(s, "→", 5.07, 2.93, 1.0, .8, 42, TEAL, True, PP_ALIGN.CENTER)
    metric(s, f"{stats['visits']:,}", "distinct visits", 6.45, 2.6, 3.45)
    text(s, f"{stats['merged_extra_rows']} additional same-time rows merged", .75, 4.92, 11.8, .55, 22, NAVY, True)
    text(s, "A merged visit retains every recorded encounter class.", .75, 5.62, 11.8, .48, 19, INK)
    notes(s, "Define the unit of analysis. Records at the same time are one visit, and combined classes are retained. About one minute.")

    # 4–8. Evidence slides
    chart_slide(4, "Visit counts have a long right tail", 1,
                f"Median {stats['median_visits']:.0f} visits", f"Middle 50%: {stats['visit_q1']:.0f}–{stats['visit_q3']:.0f}\nPatients: {stats['patients']:,}",
                "Explain the patient-level count distribution and logarithmic x-axis. About one minute.")
    chart_slide(5, "The median gap is 33 days", 2,
                f"{stats['median_gap']:.0f} days", f"Consecutive visit pairs: {stats['gaps']:,}\nMiddle 50%: {stats['gap_q1']:.0f}–{stats['gap_q3']:.0f} days",
                "Explain START-to-START gaps, the pair denominator and the log axis. About one minute.")
    chart_slide(6, "Repeat gaps vary by encounter class", 3,
                "Same class → same class", "A combined-class visit counts in each relevant class.\nThe first class visit has no gap.",
                "Distinguish within-class repeat gaps from time since any previous visit. About one and a half minutes.")
    chart_slide(7, "Patients have different visit rhythms", 4,
                "Four examples", "Patients were selected across the visit-count distribution.\nThese timelines are illustrative.",
                "Explain how the examples were selected and avoid treating them as representative estimates. About one minute.")
    chart_slide(8, "Merging simultaneous rows changes the median", 5,
                f"{stats['raw_median_gap']:.1f} → {stats['median_gap']:.1f} days",
                f"{stats['raw_zero_gaps']} zero-day row pairs disappear when simultaneous records become visits.",
                "This is the required before-and-after processing comparison. About one and a half minutes.")

    # 9. Sensitivity
    s = base("A ten-year window checks sensitivity", 9)
    text(s, "Same cleaning and visit rules in both periods", .72, 1.7, 11.9, .45, 20, MUTED)
    rect(s, .7, 2.38, 5.65, 3.15, WHITE, True)
    rect(s, 6.82, 2.38, 5.65, 3.15, WHITE, True)
    text(s, "MAIN  /  2016–2020", 1.02, 2.69, 5.0, .38, 15, TEAL, True)
    text(s, f"{stats['patients']:,}", 1.02, 3.19, 5.0, .83, 42, NAVY, True)
    text(s, f"patients  •  median gap {stats['median_gap']:.1f} days", 1.02, 4.21, 5.0, .56, 20, INK)
    text(s, "SENSITIVITY  /  2011–2021", 7.15, 2.69, 5.0, .38, 15, TEAL, True)
    text(s, f"{sens['patients']:,}", 7.15, 3.19, 5.0, .83, 42, NAVY, True)
    text(s, f"patients  •  median gap {sens['median_gap']:.1f} days", 7.15, 4.21, 5.0, .56, 20, INK)
    text(s, "The longer period also includes simulator-related bursts.", .75, 5.86, 11.8, .43, 18, MUTED)
    notes(s, "The ten-year cohort is evaluated with the same at-least-one-visit rule; it therefore differs from Nga's full-follow-up cohort. The longer window includes simulator bursts. About one minute.")

    # 10. Close
    s = base("Three findings and two limits", 10)
    for i, (heading, body) in enumerate([
        ("01  Use varies", f"Median {stats['median_visits']:.0f} visits per patient, with a long right tail."),
        ("02  Gaps vary", f"Median {stats['median_gap']:.0f} days between visits; repeat gaps differ by class."),
        ("03  Processing matters", f"Merging simultaneous rows changes the median by {stats['median_gap']-stats['raw_median_gap']:.1f} days."),
    ]):
        y = 1.62 + i*1.3
        rect(s, .68, y, 7.5, 1.08, WHITE, True)
        text(s, heading, .95, y+.13, 2.25, .35, 17, TEAL, True)
        text(s, body, 3.1, y+.13, 4.74, .75, 16, INK)
    rect(s, 8.55, 1.62, 4.08, 3.68, PALE, True)
    text(s, "Limits", 8.9, 1.92, 3.35, .54, 24, NAVY, True)
    text(s, "Synthetic records do not describe real patient behavior.\n\nUnequal observation histories and window choice affect the summaries.", 8.9, 2.7, 3.31, 2.18, 18, INK)
    text(s, "Source: Synthea 1K CSV (Nov 2021); Walonoski et al., JAMIA 2018.", .73, 6.12, 11.8, .38, 12, MUTED)
    notes(s, "Close with the three findings, two limitations and source attribution. About one minute.")

    output = report_dir / "Repeat_Encounters_Presentation.pptx"
    prs.save(output)
    return output

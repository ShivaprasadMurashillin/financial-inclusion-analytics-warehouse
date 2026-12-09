from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

root = Path(__file__).resolve().parents[1]
out = root / 'Project_Summary.docx'
doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(.65); sec.bottom_margin = Inches(.65)
sec.left_margin = Inches(.78); sec.right_margin = Inches(.78)
normal = doc.styles['Normal']; normal.font.name = 'Aptos'; normal.font.size = Pt(9.4)
normal.font.color.rgb = RGBColor(42, 54, 67)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.04
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run('FINANCIAL INCLUSION ANALYTICS WAREHOUSE')
r.bold = True; r.font.name = 'Aptos Display'; r.font.size = Pt(13); r.font.color.rgb = RGBColor(20, 57, 82)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run('Project summary  •  Shivaprasad Murashillin'); r.font.size=Pt(9); r.font.color.rgb=RGBColor(76,104,125)

sections = [
('Data issues and quality results', 'The fixed-seed generator produced 60,000 loans across five states and 20 branches, 935,814 instalments, 882,723 raw payment records and 1,350,882 loan-month snapshots. Profiling and tests detected all six seeded issue classes; none were missed: a duplicate loan, duplicate payment, the BR0101 June 2025 missing feed (1,713 rows), 8,829 paise rows, one orphan transaction and ten stale DPD snapshots. The pipeline keeps one canonical duplicate, converts paise to INR, quarantines the orphan, recalculates DPD and flags the missing feed without fabricating transactions. All 39 final full-scale tests passed. An initial MOB test failure revealed loan dates in DD-MM-YYYY alongside ISO instalment dates; staging now normalises source dates before modelling, and the full-scale rerun passes.'),
('Schema grain and allocation', '`fact_repayment_month` has one row per loan per month-end for portfolio-risk balances and servicing-period performance. `fact_payment` has one row per accepted unique transaction, preserving date, amount and channel for digital collections analysis. These snapshot and event grains serve complementary questions. Each payment designates its contractual `installment_id`; partial amounts accumulate against that instalment. Tests validate ownership, due-date ordering and assigned amounts within one cent of rounding tolerance. Cross-instalment FIFO redistribution is not applied.'),
('Independent KPI hand check', 'At 31 October 2026, PAR30 was 38.840528% and PAR90 was 18.169939%, both balance weighted. Independently using Pandas on raw monthly servicing records: PAR30 = (30+ DPD outstanding principal / total outstanding principal) × 100 = (INR 204,947,560.76 / INR 527,664,195.84) × 100 = 38.840528%. The warehouse difference was 0.000000 percentage points. There were 7,313 loans at 30+ DPD (12.19% of all loans); this is a balance-weighted ratio, not the delinquent-borrower percentage.')]
for heading, body in sections:
    h = doc.add_paragraph(); h.paragraph_format.space_before=Pt(5); h.paragraph_format.space_after=Pt(2)
    rr=h.add_run(heading); rr.bold=True; rr.font.size=Pt(10); rr.font.color.rgb=RGBColor(20,57,82)
    doc.add_paragraph(body)
footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
fr=footer.add_run('Synthetic data only • Full-scale run evidence in the project repository'); fr.font.size=Pt(8); fr.font.color.rgb=RGBColor(103,120,134)
doc.save(out)
print(out)

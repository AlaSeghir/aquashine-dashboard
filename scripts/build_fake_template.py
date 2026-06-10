"""Generate a fake proposal template (assets/template.docx) so we can test
the auto-fill flow before the real Aquashine template arrives.

Run once:  python scripts/build_fake_template.py

The placeholders below use Jinja syntax: {{ name }}. The wordgen module
replaces them with real deal data when the salesperson saves via CRM.

When the real template arrives, just drop it in `assets/template.docx`
(replacing this file) and keep the SAME placeholder names. No code change.
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

PROJECT = Path(__file__).resolve().parent.parent
OUT = PROJECT / "assets" / "template.docx"
OUT.parent.mkdir(parents=True, exist_ok=True)

doc = Document()

# Page margins
for section in doc.sections:
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)

# Header (would normally be the company logo / letterhead)
hdr = doc.add_paragraph()
hdr.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = hdr.add_run("AQUASHINE")
run.font.size = Pt(22)
run.font.bold = True
run.font.color.rgb = RGBColor(0x00, 0x77, 0xB6)

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sub_r = sub.add_run("Water & Wastewater Treatment Systems")
sub_r.font.size = Pt(10)
sub_r.font.color.rgb = RGBColor(0x80, 0x80, 0x80)

doc.add_paragraph()  # spacer

# Title
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
tr = t.add_run("PROPOSAL / TEKLİF")
tr.font.size = Pt(16)
tr.font.bold = True

doc.add_paragraph()  # spacer

# Quotation block — table for clean alignment
table = doc.add_table(rows=3, cols=2)
table.style = "Light Grid Accent 1"
rows = table.rows
rows[0].cells[0].text = "Quotation No / Teklif No"
rows[0].cells[1].text = "{{ quotation_number }}"
rows[1].cells[0].text = "Date / Tarih"
rows[1].cells[1].text = "{{ quote_date }}"
rows[2].cells[0].text = "Salesperson / Satış Temsilcisi"
rows[2].cells[1].text = "{{ salesperson }}"

doc.add_paragraph()

# Client block
doc.add_heading("Client / Müşteri", level=2)
table2 = doc.add_table(rows=4, cols=2)
table2.style = "Light List"
table2.rows[0].cells[0].text = "Company / Firma"
table2.rows[0].cells[1].text = "{{ client_firm }}"
table2.rows[1].cells[0].text = "Contact / Yetkili"
table2.rows[1].cells[1].text = "{{ requester }}"
table2.rows[2].cells[0].text = "Phone / Telefon"
table2.rows[2].cells[1].text = "{{ phone }}"
table2.rows[3].cells[0].text = "Email / E-posta"
table2.rows[3].cells[1].text = "{{ email }}"

doc.add_paragraph()

# Request summary
doc.add_heading("Request Summary / Talep Özeti", level=2)
doc.add_paragraph("{{ request_summary }}")

doc.add_paragraph()

# Pricing
doc.add_heading("Pricing / Fiyatlandırma", level=2)
price = doc.add_paragraph()
price.add_run("Total: ").bold = True
price.add_run("{{ sale_value }} {{ currency }}")
price.add_run("   (EUR equivalent: ").italic = True
price.add_run("€{{ sale_value_eur }}").italic = True
price.add_run(")").italic = True

doc.add_paragraph()

# Status
doc.add_heading("Status / Durum", level=2)
table3 = doc.add_table(rows=3, cols=2)
table3.style = "Light List"
table3.rows[0].cells[0].text = "Job Status / İş Durumu"
table3.rows[0].cells[1].text = "{{ job_status }}"
table3.rows[1].cells[0].text = "Expected Close / Tahmini Kapanış"
table3.rows[1].cells[1].text = "{{ expected_close_date }}"
table3.rows[2].cells[0].text = "Source / Kaynak"
table3.rows[2].cells[1].text = "{{ source }}"

doc.add_paragraph()

# Notes
doc.add_heading("Notes / Notlar", level=2)
doc.add_paragraph("{{ notes }}")

doc.add_paragraph()
doc.add_paragraph()

# Footer
f = doc.add_paragraph()
f.alignment = WD_ALIGN_PARAGRAPH.CENTER
fr = f.add_run("Thank you for your business — Teşekkür ederiz")
fr.italic = True
fr.font.size = Pt(10)
fr.font.color.rgb = RGBColor(0x80, 0x80, 0x80)

doc.save(OUT)
print(f"[OK] Wrote fake template to: {OUT}")
print("\nPlaceholders this template uses:")
print("  {{ quotation_number }}    {{ salesperson }}")
print("  {{ quote_date }}          {{ expected_close_date }}")
print("  {{ client_firm }}         {{ requester }}")
print("  {{ phone }}               {{ email }}")
print("  {{ request_summary }}     {{ job_status }}")
print("  {{ source }}              {{ notes }}")
print("  {{ sale_value }}          {{ currency }}")
print("  {{ sale_value_eur }}")

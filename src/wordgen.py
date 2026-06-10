"""Fill the proposal Word template with deal data and save it inside the
deal's folder.

How it works:
  1. Loads `assets/template.docx` (Jinja-style {{ placeholders }})
  2. Builds a flat dict mapping placeholder names -> deal values
  3. Renders the template
  4. Saves as `<quotation_number>.docx` inside the given folder

When the real Aquashine template arrives, drop it in `assets/template.docx`
keeping the SAME placeholder names. No code change needed.
"""
from datetime import date
from pathlib import Path

from docxtpl import DocxTemplate

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "assets" / "template.docx"


def _fmt(v):
    """Render a value as a clean string for the Word doc."""
    if v is None or v == "":
        return ""
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, float):
        # money-style formatting for floats; integers stay integers
        return f"{v:,.2f}" if v % 1 else f"{int(v):,}"
    return str(v)


def generate_proposal_doc(deal: dict, folder: Path) -> Path:
    """Render the template for a single deal and save it in `folder`.

    `deal` should contain the same keys the CRM form passes to insert_deal
    (quotation_number, salesperson, request_date, quote_date, client_firm,
    requester, phone, email, source, request_summary, job_status,
    expected_close_date, quote_status, result_status, sale_value, currency,
    sale_value_eur, file_location, notes).

    Returns the path of the generated .docx.
    """
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(
            f"Proposal template not found at {TEMPLATE_PATH}. "
            f"Run scripts/build_fake_template.py or drop the real template "
            f"there with the same placeholder names."
        )

    context = {k: _fmt(v) for k, v in deal.items()}

    tpl = DocxTemplate(TEMPLATE_PATH)
    tpl.render(context)

    out_path = folder / f"{deal['quotation_number']}.docx"
    tpl.save(out_path)
    return out_path

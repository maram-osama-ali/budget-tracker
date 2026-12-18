from models.pdf_adapter import PdfDocument, ReportLabPdfAdapter


def test_reportlab_adapter_builds_a_pdf():
    pdf = ReportLabPdfAdapter("test.pdf")
    pdf.add_title("BridgeBudget report")
    pdf.add_text("2026-11-01 to 2026-11-30")
    pdf.add_table([["Section", "Item", "Value"], ["Totals", "Income", "1000.00"]])

    content = pdf.build()

    assert isinstance(pdf, PdfDocument)
    assert content.startswith(b"%PDF")

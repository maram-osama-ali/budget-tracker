import csv
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def report_rows(report):
    summary = report.summary
    rows = [
        ["Section", "Item", "Value"],
        ["Period", "Start", report.period_start],
        ["Period", "End", report.period_end],
        ["Totals", "Income", f"{summary['total_income']:.2f}"],
        ["Totals", "Expenses", f"{summary['total_expenses']:.2f}"],
        ["Totals", "Net savings", f"{summary['net_savings']:.2f}"],
        ["Previous period", "Income", f"{summary['previous']['total_income']:.2f}"],
        ["Previous period", "Expenses", f"{summary['previous']['total_expenses']:.2f}"],
        ["Previous period", "Change in expenses", f"{summary['previous']['expense_change']:.2f}"],
    ]
    for item in summary["categories"]:
        rows.append(["Category", item["name"], f"{item['amount']:.2f}"])
    for item in summary["budgets"]:
        rows.append(["Budget", f"{item['month']} {item['name']}", f"{item['spent']:.2f} of {item['limit']:.2f} ({item['percent']}%)"])
    for item in summary["top_expenses"]:
        rows.append(["Top expense", f"{item['date']} {item['title']}", f"{item['amount']:.2f}"])
    for item in summary.get("group_balances", []):
        rows.append(["Group balance", item["group"], f"{item['balance']:.2f}"])
    return rows


def export_csv(report):
    output = io.StringIO()
    writer = csv.writer(output)
    for row in report_rows(report):
        writer.writerow(row)
    return output.getvalue().encode("utf-8")


def export_pdf(report):
    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, title=report.file_name("pdf"))
    styles = getSampleStyleSheet()

    table = Table(report_rows(report), colWidths=[110, 230, 150])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#115e58")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))

    content = [
        Paragraph("BridgeBudget report", styles["Title"]),
        Paragraph(f"{report.period_start} to {report.period_end}", styles["Normal"]),
        Spacer(1, 12),
        table,
    ]
    document.build(content)
    return buffer.getvalue()

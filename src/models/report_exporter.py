import csv
import io

from models.pdf_adapter import ReportLabPdfAdapter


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
    pdf = ReportLabPdfAdapter(report.file_name("pdf"))
    pdf.add_title("BridgeBudget report")
    pdf.add_text(f"{report.period_start} to {report.period_end}")
    pdf.add_table(report_rows(report))
    return pdf.build()

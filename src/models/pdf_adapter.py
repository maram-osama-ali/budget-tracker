import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


class PdfDocument:
    def add_title(self, text):
        raise NotImplementedError

    def add_text(self, text):
        raise NotImplementedError

    def add_table(self, rows):
        raise NotImplementedError

    def build(self):
        raise NotImplementedError


class ReportLabPdfAdapter(PdfDocument):
    def __init__(self, title):
        self.title = title
        self.styles = getSampleStyleSheet()
        self.content = []

    def add_title(self, text):
        self.content.append(Paragraph(text, self.styles["Title"]))

    def add_text(self, text):
        self.content.append(Paragraph(text, self.styles["Normal"]))
        self.content.append(Spacer(1, 12))

    def add_table(self, rows):
        table = Table(rows, colWidths=[110, 230, 150])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#115e58")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
        ]))
        self.content.append(table)

    def build(self):
        buffer = io.BytesIO()
        document = SimpleDocTemplate(buffer, pagesize=A4, title=self.title)
        document.build(self.content)
        return buffer.getvalue()

"""Document generation — Word and Excel files."""

import json
from pathlib import Path
from typing import Any

import structlog
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

logger = structlog.get_logger()


class DocumentGenerator:
    """Generates Word and Excel documents from structured data."""

    def __init__(self, output_dir: Path | None = None):
        self.output_dir = output_dir or Path.home() / "Documents" / "Jimmy"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def create_word_doc(
        self,
        title: str,
        sections: list[dict[str, Any]],
        filename: str | None = None,
    ) -> Path:
        """Create a Word document.

        sections: list of dicts with keys:
            - heading: str (optional)
            - content: str
            - level: int (heading level, default 1)
            - style: str ('normal', 'bullet', 'numbered')
        """
        doc = Document()

        # Title
        title_para = doc.add_heading(title, level=0)
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        for section in sections:
            if section.get("heading"):
                level = section.get("level", 1)
                doc.add_heading(section["heading"], level=level)

            content = section.get("content", "")
            style = section.get("style", "normal")

            if style == "bullet":
                for line in content.split("\n"):
                    if line.strip():
                        doc.add_paragraph(line.strip(), style="List Bullet")
            elif style == "numbered":
                for line in content.split("\n"):
                    if line.strip():
                        doc.add_paragraph(line.strip(), style="List Number")
            elif style == "table" and section.get("table_data"):
                self._add_table(doc, section["table_data"])
            else:
                if content:
                    doc.add_paragraph(content)

        fname = filename or f"{title.replace(' ', '_').lower()}.docx"
        path = self.output_dir / fname
        doc.save(str(path))
        logger.info("docgen.word_created", path=str(path))
        return path

    def create_excel(
        self,
        title: str,
        sheets: list[dict[str, Any]],
        filename: str | None = None,
    ) -> Path:
        """Create an Excel workbook.

        sheets: list of dicts with keys:
            - name: str (sheet name)
            - headers: list[str]
            - rows: list[list[Any]]
            - column_widths: list[int] (optional)
        """
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet

        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
        header_align = Alignment(horizontal="center", vertical="center")
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        for sheet_data in sheets:
            ws = wb.create_sheet(title=sheet_data["name"])

            # Headers
            headers = sheet_data.get("headers", [])
            for col_idx, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_align
                cell.border = thin_border

            # Data rows
            for row_idx, row in enumerate(sheet_data.get("rows", []), 2):
                for col_idx, value in enumerate(row, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.border = thin_border

            # Column widths
            widths = sheet_data.get("column_widths", [])
            for col_idx, width in enumerate(widths, 1):
                ws.column_dimensions[chr(64 + col_idx)].width = width

            # Auto-fit if no widths specified
            if not widths:
                for col in ws.columns:
                    max_length = max(len(str(cell.value or "")) for cell in col) + 2
                    ws.column_dimensions[col[0].column_letter].width = min(max_length, 50)

        fname = filename or f"{title.replace(' ', '_').lower()}.xlsx"
        path = self.output_dir / fname
        wb.save(str(path))
        logger.info("docgen.excel_created", path=str(path))
        return path

    def _add_table(self, doc: Document, table_data: dict[str, Any]):
        """Add a table to a Word document."""
        headers = table_data.get("headers", [])
        rows = table_data.get("rows", [])

        if not headers:
            return

        table = doc.add_table(rows=1 + len(rows), cols=len(headers))
        table.style = "Light Grid Accent 1"

        # Headers
        for i, header in enumerate(headers):
            table.rows[0].cells[i].text = header

        # Data
        for row_idx, row in enumerate(rows):
            for col_idx, value in enumerate(row):
                table.rows[row_idx + 1].cells[col_idx].text = str(value)

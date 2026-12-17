"""A small PDF builder for the exported packs (O8, O92). It can write English, Hindi and Marathi text.

The fonts are Noto Sans and Noto Sans Devanagari (SIL Open Font License, see assets/fonts/OFL.txt).
Text shaping is on, because Devanagari letters join. Without it, the words are not correct.
"""

from collections.abc import Iterable, Sequence
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import TableCellFillMode, XPos, YPos
from fpdf.fonts import FontFace

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
EMPTY = "—"
_HEAD = FontFace(emphasis="BOLD", color=(31, 41, 55), fill_color=(229, 231, 235))


class Pdf(FPDF):
    def __init__(self, title: str, label: str):
        super().__init__(orientation="landscape", format="A4")
        self.label = label
        for family, name in (("sans", "NotoSans"), ("deva", "NotoSansDevanagari")):
            self.add_font(family, "", FONTS / f"{name}-Regular.ttf")
            self.add_font(family, "B", FONTS / f"{name}-Bold.ttf")
        self.set_fallback_fonts(["deva"], exact_match=False)
        self.set_text_shaping(True)
        self.set_title(title)
        self.set_auto_page_break(True, margin=15)
        self.alias_nb_pages()
        self.add_page()
        self.set_font("sans", "B", 16)
        self._block(title, 9)

    def header(self):
        self.set_font("sans", "B", 8)
        self.set_text_color(153, 27, 27)
        self.cell(0, 5, self.label, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0)

    def footer(self):
        self.set_y(-12)
        self.set_font("sans", "", 8)
        self.cell(0, 5, f"Page {self.page_no()} of {{nb}}", align="C")

    def _block(self, text: str, height: float) -> None:
        self.multi_cell(0, height, text, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def heading(self, text: str) -> None:
        if self.get_y() > self.h - 45:  # keep a heading with the text that follows it
            self.add_page()
        self.ln(3)
        self.set_font("sans", "B", 12)
        self._block(text, 7)

    def paragraph(self, text: str, *, bold: bool = False) -> None:
        self.set_font("sans", "B" if bold else "", 9)
        self._block(text, 5)

    def facts(self, rows: Iterable[tuple[str, object]]) -> None:
        self.rows(("", ""), rows, widths=(1, 3))

    def rows(self, head: Sequence[str], rows: Iterable[Sequence], *, widths: Sequence[float] | None = None,
             size: float = 8) -> None:
        """One table. It writes "No records" when there are no rows, so a reader does not think that a part is lost."""
        with_head = any(head)
        rows = [[EMPTY if c is None or c == "" else str(c) for c in r] for r in rows]
        if not rows:
            self.paragraph("No records.")
            return
        self.set_font("sans", "", size)
        with self.table(col_widths=widths, text_align="LEFT", line_height=size * 0.55, padding=0.8,
                        headings_style=_HEAD, first_row_as_headings=with_head,
                        cell_fill_color=(249, 250, 251), cell_fill_mode=TableCellFillMode.NONE) as table:
            if with_head:
                table.row(head)
            for r in rows:
                table.row(r)
        self.ln(1)

    def to_bytes(self) -> bytes:
        return bytes(self.output())

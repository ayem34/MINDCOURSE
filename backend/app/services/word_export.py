"""Conversion des notes (Markdown + LaTeX) en document Word.

Les formules sont dessinées en images (moteur de formules de matplotlib) ;
celles qu'il ne sait pas dessiner restent en texte LaTeX, lisible.
Les références [[12:34]], [[photo:2]], [[doc:5:12]] deviennent de petites
mentions grises « (12:34) », « (photo 2) », « (doc. p. 12) ».
"""

import io
import re
from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Inches, Pt, RGBColor  # noqa: E402
from markdown_it import MarkdownIt  # noqa: E402
from markdown_it.token import Token  # noqa: E402
from mdit_py_plugins.dollarmath import dollarmath_plugin  # noqa: E402
from PIL import Image  # noqa: E402

_md = MarkdownIt("commonmark").use(dollarmath_plugin).enable("table")
GREY = RGBColor(0x64, 0x74, 0x8B)
MAX_FORMULA_WIDTH = Inches(6)
BOX_COLORS = {
    "Complément de l'IA": "FEF3C7",
    "Définition": "E0E7FF",
    "Théorème": "EDE9FE",
    "Exemple": "D1FAE5",
    "Remarque": "F1F5F9",
}
REFERENCE = re.compile(r"\[\[([^\]]+)\]\]")


def _reference_label(inner: str) -> str:
    inner = inner.strip()
    if photo := re.fullmatch(r"photo:(\d+)", inner):
        return f"(photo {photo.group(1)})"
    if doc := re.fullmatch(r"doc:\d+:(\d+)", inner):
        return f"(doc. p. {doc.group(1)})"
    if re.fullmatch(r"S\d+", inner):
        return ""
    return f"({inner})"


def _formula_png(latex: str, display: bool) -> bytes | None:
    """Dessine une formule. Renvoie None si matplotlib ne la comprend pas."""
    figure = plt.figure()
    try:
        figure.text(0, 0, f"${latex}$", fontsize=13 if display else 11)
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", dpi=200, bbox_inches="tight", pad_inches=0.02, transparent=True)
        return buffer.getvalue()
    except Exception:  # noqa: BLE001 — commande LaTeX non prise en charge
        return None
    finally:
        plt.close(figure)


def _add_formula(paragraph, latex: str, display: bool) -> None:
    image = _formula_png(latex.strip(), display)
    if image is None:
        run = paragraph.add_run(f" {latex.strip()} ")
        run.font.name = "Cambria Math"
        run.italic = True
        return
    # Taille calée sur le texte ; une formule très longue est réduite à la largeur de la page.
    with Image.open(io.BytesIO(image)) as picture:
        ratio = picture.width / picture.height
    height = Pt(18 if display else 12)
    if height * ratio > MAX_FORMULA_WIDTH:
        paragraph.add_run().add_picture(io.BytesIO(image), width=MAX_FORMULA_WIDTH)
    else:
        paragraph.add_run().add_picture(io.BytesIO(image), height=height)
    if display:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER


def _add_text(paragraph, text: str, bold: bool, italic: bool) -> None:
    position = 0
    for match in REFERENCE.finditer(text):
        if match.start() > position:
            run = paragraph.add_run(text[position : match.start()])
            run.bold, run.italic = bold, italic
        label = _reference_label(match.group(1))
        if label:
            run = paragraph.add_run(label)
            run.font.size = Pt(8)
            run.font.color.rgb = GREY
        position = match.end()
    if position < len(text):
        run = paragraph.add_run(text[position:])
        run.bold, run.italic = bold, italic


def _add_inline(paragraph, token: Token) -> None:
    bold = italic = False
    for child in token.children or []:
        if child.type == "strong_open":
            bold = True
        elif child.type == "strong_close":
            bold = False
        elif child.type == "em_open":
            italic = True
        elif child.type == "em_close":
            italic = False
        elif child.type == "math_inline":
            _add_formula(paragraph, child.content, display=False)
        elif child.type == "code_inline":
            run = paragraph.add_run(child.content)
            run.font.name = "Consolas"
        elif child.type in ("softbreak", "hardbreak"):
            paragraph.add_run(" " if child.type == "softbreak" else "\n")
        elif child.type == "text":
            _add_text(paragraph, child.content, bold, italic)


def _shade(paragraph, color: str) -> None:
    properties = paragraph._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:fill"), color)
    properties.append(shading)


def add_markdown(document, markdown: str) -> None:
    tokens = _md.parse(markdown)
    list_styles: list[str] = []
    quote_color: str | None = None
    table_rows: list[list[str]] | None = None
    i = 0
    while i < len(tokens):
        token = tokens[i]
        kind = token.type
        if kind == "heading_open":
            level = min(int(token.tag[1]), 3)
            heading = document.add_heading("", level=level)
            _add_inline(heading, tokens[i + 1])
            i += 3
            continue
        if kind == "bullet_list_open":
            list_styles.append("List Bullet")
        elif kind == "ordered_list_open":
            list_styles.append("List Number")
        elif kind in ("bullet_list_close", "ordered_list_close"):
            list_styles.pop()
        elif kind == "blockquote_open":
            text = "".join(t.content for t in tokens[i : i + 4] if t.type == "inline")
            quote_color = next((c for key, c in BOX_COLORS.items() if key in text), "F1F5F9")
        elif kind == "blockquote_close":
            quote_color = None
        elif kind == "table_open":
            table_rows = []
        elif kind == "tr_open" and table_rows is not None:
            table_rows.append([])
        elif kind == "inline" and table_rows is not None:
            table_rows[-1].append(REFERENCE.sub(lambda m: _reference_label(m.group(1)), token.content))
        elif kind == "table_close" and table_rows:
            table = document.add_table(rows=len(table_rows), cols=max(len(r) for r in table_rows))
            table.style = "Table Grid"
            for r, row in enumerate(table_rows):
                for c, value in enumerate(row):
                    table.cell(r, c).text = value
            table_rows = None
        elif kind == "paragraph_open" and table_rows is None:
            style = list_styles[-1] if list_styles else None
            paragraph = document.add_paragraph(style=style)
            if quote_color:
                _shade(paragraph, quote_color)
            _add_inline(paragraph, tokens[i + 1])
            i += 3
            continue
        elif kind == "math_block":
            paragraph = document.add_paragraph()
            _add_formula(paragraph, token.content, display=True)
        elif kind in ("fence", "code_block"):
            paragraph = document.add_paragraph(token.content.rstrip())
            for run in paragraph.runs:
                run.font.name = "Consolas"
        i += 1


def new_document(title: str, subtitle: str):
    document = Document()
    style = document.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    document.add_heading(title, level=0)
    info = document.add_paragraph(subtitle)
    info.runs[0].font.color.rgb = GREY
    return document


def to_bytes(document) -> bytes:
    footer = document.sections[0].footer.paragraphs[0]
    footer.text = f"Généré avec MindCourse le {date.today():%d/%m/%Y} — les encadrés « Complément de l'IA » ne viennent pas du cours."
    footer.runs[0].font.size = Pt(8)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()

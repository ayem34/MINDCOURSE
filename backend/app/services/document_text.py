"""Extraction du texte des documents, page par page.

PDF → une entrée par page ; PowerPoint → une par diapo ;
Word et texte → découpés en sections d'environ 3 000 caractères.
Les images n'ont pas de texte ici : il est lu plus tard par l'IA (vision).
"""

import io

from docx import Document as DocxDocument
from pptx import Presentation
from pypdf import PdfReader

SECTION_CHARS = 3000

KIND_BY_EXTENSION = {
    "pdf": "pdf",
    "docx": "docx",
    "pptx": "pptx",
    "txt": "txt",
    "md": "txt",
    "png": "image",
    "jpg": "image",
    "jpeg": "image",
    "webp": "image",
}


def detect_kind(extension: str) -> str | None:
    return KIND_BY_EXTENSION.get(extension.lower())


def _split_sections(paragraphs: list[str]) -> list[str]:
    sections: list[str] = []
    current: list[str] = []
    size = 0
    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if size + len(paragraph) > SECTION_CHARS and current:
            sections.append("\n".join(current))
            current, size = [], 0
        current.append(paragraph)
        size += len(paragraph)
    if current:
        sections.append("\n".join(current))
    return sections


def extract_pages(kind: str, data: bytes) -> list[str]:
    """Renvoie le texte de chaque page. Lève une exception si le fichier est illisible."""
    if kind == "pdf":
        reader = PdfReader(io.BytesIO(data))
        return [(page.extract_text() or "").strip() for page in reader.pages]
    if kind == "pptx":
        slides = []
        for slide in Presentation(io.BytesIO(data)).slides:
            texts = [
                shape.text_frame.text
                for shape in slide.shapes
                if shape.has_text_frame and shape.text_frame.text.strip()
            ]
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip():
                texts.append("Notes : " + slide.notes_slide.notes_text_frame.text)
            slides.append("\n".join(texts).strip())
        return slides
    if kind == "docx":
        document = DocxDocument(io.BytesIO(data))
        return _split_sections([p.text for p in document.paragraphs])
    if kind == "txt":
        return _split_sections(data.decode("utf-8", errors="replace").split("\n"))
    return []

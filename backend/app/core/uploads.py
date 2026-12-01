"""Lecture sûre des fichiers envoyés : taille limitée, type vérifié."""

from fastapi import UploadFile

from app.core.errors import PayloadTooLarge, ValidationFailed

_READ_BLOCK = 1024 * 1024


def read_limited(upload: UploadFile, max_mb: int) -> bytes:
    """Lit le fichier par blocs et s'arrête dès que la limite est dépassée."""
    limit = max_mb * 1024 * 1024
    data = bytearray()
    while block := upload.file.read(_READ_BLOCK):
        data.extend(block)
        if len(data) > limit:
            raise PayloadTooLarge(f"Fichier trop lourd (maximum {max_mb} Mo).")
    if not data:
        raise ValidationFailed("Le fichier est vide.")
    return bytes(data)


def extension_of(filename: str | None) -> str:
    if not filename or "." not in filename:
        return ""
    return filename.rsplit(".", 1)[-1].lower()


def require_mime_prefix(upload: UploadFile, prefix: str, label: str) -> str:
    mime = (upload.content_type or "").split(";")[0].strip().lower()
    if not mime.startswith(prefix):
        raise ValidationFailed(f"Le fichier doit être {label}.")
    return mime

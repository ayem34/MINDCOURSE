"""Stockage des fichiers des utilisateurs (audio, photos, documents).

Version locale (un dossier sur le disque). Les services n'utilisent que
save / read / path / delete : passer plus tard à un stockage objet S3
ne changera que ce fichier.
"""

import shutil
import uuid
from pathlib import Path

from app.core.config import get_settings


def _root() -> Path:
    root = Path(get_settings().storage_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _safe(relative: str) -> Path:
    path = (_root() / relative).resolve()
    if _root() not in path.parents:
        raise ValueError("Chemin de fichier invalide.")
    return path


def lecture_folder(lecture_id: int) -> str:
    return f"lectures/{lecture_id}"


def subject_folder(subject_id: int) -> str:
    return f"subjects/{subject_id}"


def new_key(folder: str, extension: str) -> str:
    """Nom de fichier unique, jamais dérivé du nom envoyé par l'utilisateur."""
    extension = extension.lower().lstrip(".")[:8] or "bin"
    return f"{folder}/{uuid.uuid4().hex}.{extension}"


def save(key: str, data: bytes) -> None:
    path = _safe(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def read(key: str) -> bytes:
    return _safe(key).read_bytes()


def path(key: str) -> Path:
    return _safe(key)


def delete(key: str) -> None:
    _safe(key).unlink(missing_ok=True)


def delete_folder(folder: str) -> None:
    shutil.rmtree(_safe(folder), ignore_errors=True)

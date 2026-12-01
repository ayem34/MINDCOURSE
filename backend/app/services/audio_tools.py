"""Découpage d'un fichier audio importé en tranches d'1 minute (avec ffmpeg).

Ainsi un audio importé suit exactement le même chemin qu'un enregistrement
fait dans l'application.
"""

import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from app.core.errors import ServiceUnavailable, ValidationFailed

SEGMENT_SECONDS = 60


@dataclass
class AudioPiece:
    data: bytes
    duration_ms: int


def _duration_ms(path: Path) -> int:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return int(float(result.stdout.strip()) * 1000)


def split_audio(data: bytes, extension: str) -> list[AudioPiece]:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise ServiceUnavailable("L'import audio nécessite ffmpeg sur le serveur.")
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / f"source.{extension or 'bin'}"
        source.write_bytes(data)
        try:
            subprocess.run(
                [
                    "ffmpeg", "-loglevel", "error", "-i", str(source), "-vn",
                    "-ac", "1", "-c:a", "libopus", "-b:a", "24k",
                    "-f", "segment", "-segment_time", str(SEGMENT_SECONDS),
                    "-reset_timestamps", "1", str(Path(tmp) / "piece%04d.ogg"),
                ],
                capture_output=True,
                check=True,
                timeout=900,
            )
        except subprocess.CalledProcessError as exc:
            raise ValidationFailed("Ce fichier audio n'a pas pu être lu.") from exc
        pieces = sorted(Path(tmp).glob("piece*.ogg"))
        return [AudioPiece(data=p.read_bytes(), duration_ms=_duration_ms(p)) for p in pieces]

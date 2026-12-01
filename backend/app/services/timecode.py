def format_timecode(ms: int) -> str:
    """125 000 ms → "2:05" ; 3 725 000 ms → "1:02:05" (format utilisé dans les références [[...]])."""
    total = max(0, ms // 1000)
    hours, rest = divmod(total, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes}:{seconds:02d}"

import re
from pathlib import Path

from music_manager.models.metadata_query import MetadataQuery
from music_manager.models.track import Track


def parse_track_filename(name_or_path: str | Path) -> tuple[str | None, str | None]:
    """Extract (title, artist) from a track's filename or stem."""
    if isinstance(name_or_path, Path):
        raw = name_or_path.stem
    else:
        raw = Path(str(name_or_path)).stem

    # If filename uses underscores and no spaces, convert underscores to spaces
    if " " not in raw and "_" in raw:
        raw = raw.replace("_", " ")

    # Remove typical noisy metadata/download tags
    noise_patterns = [
        r"[\(\[]\s*(?:official\s+)?(?:music\s+)?(?:video|audio|lyrics?|lyrical(?:\s+video)?)\s*[\)\]]",
        r"[\(\[]\s*(?:mp3[_\s]?\d*k?|flac|m4a|wav|\d+kbps|\d+k|hq|hd)[^\)\]]*[\)\]]",
        r"[\(\[]\s*\d+\s*[\)\]]$",
        r"#\w+",
        r"\s*\|\s*.*$",
    ]
    cleaned = raw
    for pat in noise_patterns:
        cleaned = re.sub(pat, "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip()

    # Strip leading track numbers like '01 - ', '01. ', '01 '
    track_match = re.match(r"^\d{1,3}[\s\.\-_]+(.+)$", cleaned)
    if track_match:
        cleaned = track_match.group(1).strip()

    # Split by standard hyphens or dashes
    parts = re.split(r"\s+[-–—]\s+", cleaned)
    if len(parts) >= 2:
        artist = parts[0].strip() or None
        title = parts[-1].strip() or None
    else:
        artist = None
        title = cleaned.strip() or None

    return title, artist


def build_metadata_query(
    track: Track,
    fallback_filename: bool = False,
) -> MetadataQuery:
    """Build a metadata search query from an existing track."""
    metadata = track.metadata

    title = metadata.title if metadata else None
    artist = metadata.artist if metadata else None
    album = metadata.album if metadata else None

    if fallback_filename and not (title and title.strip()):
        stem = Path(track.file.filename).stem
        inferred_title, inferred_artist = parse_track_filename(stem)
        title = inferred_title or title
        artist = artist or inferred_artist

    return MetadataQuery(
        title=title,
        artist=artist,
        album=album,
    )

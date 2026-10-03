import logging
from pathlib import Path

from mutagen import File

from music_manager.models.metadata import TrackMetadata


def read_metadata(path: Path) -> TrackMetadata:
    """Read embedded metadata from an MP3 file."""

    try:
        audio = File(path)

        if audio is None or audio.tags is None:
            return TrackMetadata()

        if path.suffix.lower() == ".mp3":
            return _read_id3_metadata(audio.tags)

        if path.suffix.lower() == ".flac":
            return _read_flac_metadata(audio.tags)

        return TrackMetadata()

    except Exception as e:
        logging.error(f"Error reading metadata from {path}: {e}")
        return TrackMetadata()


def _read_id3_metadata(tags) -> TrackMetadata:
    return TrackMetadata(
        title=_get_tag(tags, "TIT2"),
        artist=_get_tag(tags, "TPE1"),
        album=_get_tag(tags, "TALB"),
        genre=_get_tag(tags, "TCON"),
        year=_get_year(tags, "TDRC"),
        track_number=_get_track_number(tags, "TRCK"),
    )


def _read_flac_metadata(tags) -> TrackMetadata:
    """Read metadata from FLAC/Vorbis comments."""

    return TrackMetadata(
        title=_get_tag(tags, "TITLE"),
        artist=_get_tag(tags, "ARTIST"),
        album=_get_tag(tags, "ALBUM"),
        genre=_get_tag(tags, "GENRE"),
        year=_get_year(tags, "DATE"),
        track_number=_get_track_number(tags, "TRACKNUMBER"),
    )


def _read_common_metadata(tags) -> TrackMetadata:
    return TrackMetadata(
        title=_get_tag(tags, "title"),
        artist=_get_tag(tags, "artist"),
        album=_get_tag(tags, "album"),
        genre=_get_tag(tags, "genre"),
        year=_get_year(tags, "date"),
        track_number=_get_track_number(tags, "track_number"),
    )


def _get_tag(tags, key: str) -> str | None:
    """Return a text value from a metadata tag."""

    value = tags.get(key)

    if not value:
        return None

    if isinstance(value, list):
        value = value[0]

    return str(value).lstrip("\ufeff")


def _get_year(tags, key: str) -> int | None:
    """Return the year from a metadata tag."""

    value = tags.get(key)

    if value is None:
        return None

    if isinstance(value, list):
        value = value[0]

    try:
        return int(str(value)[:4])
    except ValueError:
        return None


def _get_track_number(tags, key: str) -> int | None:
    """Return the track number from a metadata tag."""

    value = tags.get(key)

    if value is None:
        return None

    if isinstance(value, list):
        value = value[0]

    try:
        return int(str(value).split("/")[0])
    except ValueError:
        return None

from pathlib import Path

from mutagen.mp3 import MP3

from music_manager.models.metadata import TrackMetadata


def read_metadata(path: Path) -> TrackMetadata:
    """Read embedded metadata from an MP3 file."""

    audio = MP3(path)

    if audio.tags is None:
        return TrackMetadata()

    return TrackMetadata(
        title=_get_tag(audio.tags, "TIT2"),
        artist=_get_tag(audio.tags, "TPE1"),
        album=_get_tag(audio.tags, "TALB"),
        genre=_get_tag(audio.tags, "TCON"),
    )


def _get_tag(tags, key: str) -> str | None:
    """Return a text value from an ID3 tag."""

    value = tags.get(key)

    if value is None:
        return None

    return str(value).lstrip("\ufeff")


metadata = read_metadata(Path(r"test_music\Taare(MP3_320K).mp3"))
print(metadata)

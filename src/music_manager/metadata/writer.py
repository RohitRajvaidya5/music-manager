from pathlib import Path

from mutagen.flac import FLAC
from mutagen.id3 import ID3, TALB, TCON, TDRC, TIT2, TPE1, TRCK

from music_manager.models.metadata import TrackMetadata


def write_metadata(path: Path, metadata: TrackMetadata) -> None:
    """Write metadata to an audio file."""

    if path.suffix.lower() == ".mp3":
        _write_mp3_metadata(path, metadata)
        return

    if path.suffix.lower() == ".flac":
        _write_flac_metadata(path, metadata)
        return

    raise ValueError(f"Unsupported audio format: {path.suffix}")


def _write_mp3_metadata(path: Path, metadata: TrackMetadata) -> None:
    """Write ID3 metadata to an MP3 file."""

    audio = ID3(path)

    if metadata.title is not None:
        audio["TIT2"] = TIT2(encoding=3, text=metadata.title)

    if metadata.artist is not None:
        audio["TPE1"] = TPE1(encoding=3, text=metadata.artist)

    if metadata.album is not None:
        audio["TALB"] = TALB(encoding=3, text=metadata.album)

    if metadata.genre is not None:
        audio["TCON"] = TCON(encoding=3, text=metadata.genre)

    if metadata.year is not None:
        audio["TDRC"] = TDRC(encoding=3, text=str(metadata.year))

    if metadata.track_number is not None:
        audio["TRCK"] = TRCK(
            encoding=3,
            text=str(metadata.track_number),
        )

    audio.save(path)


def _write_flac_metadata(path: Path, metadata: TrackMetadata) -> None:
    """Write metadata to FLAC Vorbis comments."""

    audio = FLAC(path)

    if metadata.title is not None:
        audio["TITLE"] = metadata.title

    if metadata.artist is not None:
        audio["ARTIST"] = metadata.artist

    if metadata.album is not None:
        audio["ALBUM"] = metadata.album

    if metadata.genre is not None:
        audio["GENRE"] = metadata.genre

    if metadata.year is not None:
        audio["DATE"] = str(metadata.year)

    if metadata.track_number is not None:
        audio["TRACKNUMBER"] = str(metadata.track_number)

    audio.save()

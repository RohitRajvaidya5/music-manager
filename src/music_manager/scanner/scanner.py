from pathlib import Path

from music_manager.metadata.reader import read_metadata
from music_manager.models.track import Track, TrackFile


def build_tracks(tracks: list[TrackFile]) -> list[Track]:
    """Attach metadata to discovered music files."""

    result = []

    for track_file in tracks:
        metadata = read_metadata(track_file.path)

        result.append(
            Track(
                file=track_file,
                metadata=metadata,
            )
        )

    return result


SUPPORTED_EXTENSIONS = {
    ".mp3",
    ".flac",
    ".m4a",
    ".ogg",
    ".wav",
}


def count_extensions(tracks: list[TrackFile]) -> dict[str, int]:
    """Count tracks by file extension."""

    extension_counts = {}

    for track in tracks:
        extension_counts[track.extension] = extension_counts.get(track.extension, 0) + 1

    return extension_counts


def scan_directory(directory: Path) -> list[TrackFile]:
    """Recursively find supported audio files in a directory."""

    if not directory.exists():
        raise FileNotFoundError(f"Directory does not exist: {directory}")

    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    tracks = []

    for path in directory.rglob("*"):
        if not path.is_file():
            continue

        extension = path.suffix.lower()

        if extension not in SUPPORTED_EXTENSIONS:
            continue

        track = TrackFile(
            path=path,
            filename=path.name,
            extension=extension,
            size=path.stat().st_size,
        )

        tracks.append(track)

    tracks.sort(key=lambda track: track.path.name.lower())

    return tracks

from pathlib import Path

from music_manager.metadata.reader import read_artwork, read_lyrics, read_metadata
from music_manager.models.track import Track, TrackFile


def build_tracks(tracks: list[TrackFile]) -> list[Track]:
    """Attach metadata to discovered music files."""

    result = []

    for track_file in tracks:
        metadata = read_metadata(track_file.path)
        artwork = read_artwork(track_file.path)
        lyrics = read_lyrics(track_file.path)

        result.append(
            Track(
                file=track_file,
                metadata=metadata,
                artwork=artwork,
                lyrics=lyrics,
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

    extension_counts: dict[str, int] = {}

    for track in tracks:
        extension_counts[track.extension] = extension_counts.get(track.extension, 0) + 1

    return extension_counts


def scan_directory(directory: Path) -> list[TrackFile]:
    """Recursively find supported audio files in a directory."""

    if not directory.exists():
        raise FileNotFoundError(f"Directory does not exist: {directory}")

    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    tracks: list[TrackFile] = []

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


def scan_file(file_path: Path) -> TrackFile:
    """Validate and return a TrackFile for a single audio file."""

    if not file_path.exists():
        raise FileNotFoundError(f"File does not exist: {file_path}")

    if not file_path.is_file():
        raise ValueError(f"Not a file: {file_path}")

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(
            f"Unsupported audio format '{extension}'. Supported extensions: {supported}"
        )

    return TrackFile(
        path=file_path,
        filename=file_path.name,
        extension=extension,
        size=file_path.stat().st_size,
    )


def scan_path(path: Path) -> list[TrackFile]:
    """Find supported audio file(s) from either a directory or a single file."""

    if not path.exists():
        raise FileNotFoundError(f"Path does not exist: {path}")

    if path.is_file():
        return [scan_file(path)]

    if path.is_dir():
        return scan_directory(path)

    raise ValueError(f"Path is neither a regular file nor a directory: {path}")

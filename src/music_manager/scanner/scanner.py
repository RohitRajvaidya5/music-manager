from pathlib import Path

from music_manager.models import TrackFile

SUPPORTED_EXTENSIONS = {
    ".mp3",
    ".flac",
    ".m4a",
    ".ogg",
    ".wav",
}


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
            filename=path.stem,
            extension=extension,
            size=path.stat().st_size,
        )

        tracks.append(track)

    return sorted(tracks, key=lambda track: track.path.name.lower())

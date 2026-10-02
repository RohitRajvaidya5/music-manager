from pathlib import Path

from music_manager.models.metadata import TrackMetadata


def read_metadata(path: Path) -> TrackMetadata:
    """Read embedded metadata from an audio file."""

    raise NotImplementedError

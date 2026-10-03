from dataclasses import dataclass
from pathlib import Path

from music_manager.models.metadata import TrackMetadata


@dataclass(frozen=True)
class TrackFile:
    """Represents a discovered audio file."""

    path: Path
    filename: str
    extension: str
    size: int


@dataclass(frozen=True)
class Track:
    file: TrackFile
    metadata: TrackMetadata | None = None

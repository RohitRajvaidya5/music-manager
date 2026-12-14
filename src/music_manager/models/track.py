from dataclasses import dataclass
from pathlib import Path

from music_manager.models.artwork import AlbumArtwork
from music_manager.models.lyrics import Lyrics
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
    artwork: AlbumArtwork | None = None
    lyrics: Lyrics | None = None

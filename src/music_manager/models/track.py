from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TrackFile:
    """Represents a discovered audio file."""

    path: Path
    filename: str
    extension: str
    size: int

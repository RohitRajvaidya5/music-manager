from dataclasses import dataclass
from pathlib import Path

from music_manager.models.track import Track


@dataclass(frozen=True)
class RenameItem:
    """Represents a proposed or applied file rename."""

    track: Track
    old_path: Path
    new_path: Path
    old_filename: str
    new_filename: str
    changed: bool


@dataclass
class RenameResult:
    """Summary of a file renaming operation."""

    files_scanned: int = 0
    files_with_changes: int = 0
    files_renamed: int = 0
    files_skipped: int = 0

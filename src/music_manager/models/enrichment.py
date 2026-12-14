from dataclasses import dataclass

from music_manager.models.artwork import AlbumArtwork
from music_manager.models.lyrics import Lyrics
from music_manager.models.track import Track


@dataclass(frozen=True)
class EnrichmentItem:
    original: Track
    enriched: Track
    changes: dict[str, tuple[object, object]]
    artwork: AlbumArtwork | None = None
    lyrics: Lyrics | None = None


@dataclass
class EnrichmentResult:
    files_scanned: int = 0
    files_with_changes: int = 0
    files_updated: int = 0
    files_skipped: int = 0
    total_changes: int = 0

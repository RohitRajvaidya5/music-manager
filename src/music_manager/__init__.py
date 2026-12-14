"""Music Metadata Manager - Audio metadata management and organization library."""

__version__ = "0.1.0"

from music_manager.metadata.artwork_service import (
    apply_artwork_to_file,
    fetch_and_apply_artwork,
    fetch_artwork_for_track,
)
from music_manager.metadata.cover_art_archive import CoverArtArchiveProvider
from music_manager.metadata.fallback_lyrics import FallbackLyricsProvider
from music_manager.metadata.itunes import ITunesProvider
from music_manager.metadata.language import is_english_or_hindi
from music_manager.metadata.lrclib import LrcLibProvider
from music_manager.metadata.lyricsify import LyricsifyProvider
from music_manager.metadata.musicbrainz import MusicBrainzProvider
from music_manager.metadata.reader import (
    read_artwork,
    read_lyrics,
    read_metadata,
)
from music_manager.metadata.service import (
    apply_metadata_changes,
    enrich_tracks,
)
from music_manager.metadata.writer import (
    write_artwork,
    write_lyrics,
    write_metadata,
)
from music_manager.models.artwork import AlbumArtwork
from music_manager.models.enrichment import EnrichmentItem, EnrichmentResult
from music_manager.models.lyrics import Lyrics
from music_manager.models.metadata import TrackMetadata
from music_manager.models.metadata_query import MetadataQuery
from music_manager.models.rename import RenameItem, RenameResult
from music_manager.models.track import Track, TrackFile
from music_manager.renamer import (
    apply_rename,
    generate_filename,
    plan_renames,
    rename_track_file,
    sanitize_filename,
)
from music_manager.scanner import (
    SUPPORTED_EXTENSIONS,
    count_extensions,
    scan_directory,
    scan_file,
    scan_path,
)

__all__ = [
    "__version__",
    "AlbumArtwork",
    "CoverArtArchiveProvider",
    "EnrichmentItem",
    "EnrichmentResult",
    "FallbackLyricsProvider",
    "ITunesProvider",
    "LrcLibProvider",
    "Lyrics",
    "LyricsifyProvider",
    "MetadataQuery",
    "MusicBrainzProvider",
    "RenameItem",
    "RenameResult",
    "SUPPORTED_EXTENSIONS",
    "Track",
    "TrackFile",
    "TrackMetadata",
    "apply_artwork_to_file",
    "apply_metadata_changes",
    "apply_rename",
    "count_extensions",
    "fetch_and_apply_artwork",
    "fetch_artwork_for_track",
    "generate_filename",
    "enrich_tracks",
    "is_english_or_hindi",
    "plan_renames",
    "read_artwork",
    "read_lyrics",
    "read_metadata",
    "rename_track_file",
    "sanitize_filename",
    "scan_directory",
    "scan_file",
    "scan_path",
    "write_artwork",
    "write_lyrics",
    "write_metadata",
]

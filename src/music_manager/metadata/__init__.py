"""Metadata extraction, enrichment, and writing services."""

from music_manager.metadata.artwork_service import (
    apply_artwork_to_file,
    fetch_and_apply_artwork,
    fetch_artwork_for_track,
)
from music_manager.metadata.cover_art_archive import CoverArtArchiveProvider
from music_manager.metadata.fallback_lyrics import FallbackLyricsProvider
from music_manager.metadata.itunes import ITunesProvider
from music_manager.metadata.language import (
    detect_lyrics_language,
    is_english_or_hindi,
)
from music_manager.metadata.lrclib import LrcLibProvider
from music_manager.metadata.lyricsify import LyricsifyProvider
from music_manager.metadata.musicbrainz import MusicBrainzProvider
from music_manager.metadata.reader import read_artwork, read_lyrics, read_metadata
from music_manager.metadata.writer import (
    write_artwork,
    write_lyrics,
    write_metadata,
)

__all__ = [
    "CoverArtArchiveProvider",
    "FallbackLyricsProvider",
    "ITunesProvider",
    "LrcLibProvider",
    "LyricsifyProvider",
    "MusicBrainzProvider",
    "apply_artwork_to_file",
    "detect_lyrics_language",
    "fetch_and_apply_artwork",
    "fetch_artwork_for_track",
    "is_english_or_hindi",
    "read_artwork",
    "read_lyrics",
    "read_metadata",
    "write_artwork",
    "write_lyrics",
    "write_metadata",
]


from typing import Any

from music_manager.metadata.artwork_service import find_artwork
from music_manager.metadata.cover_art_archive import CoverArtArchiveProvider
from music_manager.metadata.fallback_lyrics import FallbackLyricsProvider
from music_manager.metadata.itunes import ITunesProvider
from music_manager.metadata.lrclib import LrcLibProvider
from music_manager.metadata.provider import MetadataProvider
from music_manager.metadata.query import build_metadata_query, parse_track_filename
from music_manager.models.metadata import TrackMetadata
from music_manager.models.metadata_query import MetadataQuery
from music_manager.models.track import Track


def merge_metadata(
    existing: TrackMetadata,
    enriched: TrackMetadata,
) -> TrackMetadata:
    """Fill missing metadata without overwriting existing values."""

    return TrackMetadata(
        title=existing.title or enriched.title,
        artist=existing.artist or enriched.artist,
        album=existing.album or enriched.album,
        genre=existing.genre or enriched.genre,
        year=existing.year or enriched.year,
        track_number=existing.track_number or enriched.track_number,
    )


def enrich_tracks(
    track: Track,
    provider: MetadataProvider,
    artwork_provider: CoverArtArchiveProvider | None = None,
    force_artwork: bool = False,
    itunes_provider: ITunesProvider | None = None,
    lyrics_provider: LrcLibProvider | FallbackLyricsProvider | Any = None,
    force_lyrics: bool = False,
) -> Track:
    """Enrich missing metadata, artwork, and lyrics using configured providers.

    If metadata or title is not present in the track, the filename of the music
    file is referenced to infer the song name/artist and search for metadata.
    """

    has_title = (
        track.metadata is not None
        and track.metadata.title is not None
        and bool(track.metadata.title.strip())
    )

    inferred_title: str | None = None
    inferred_artist: str | None = None

    if has_title and track.metadata is not None:
        query = build_metadata_query(track)
        base_metadata = track.metadata
    else:
        # Fall back to music file name if metadata or title is missing
        inferred_title, inferred_artist = parse_track_filename(track.file.filename)
        existing_artist = (
            track.metadata.artist
            if (track.metadata and track.metadata.artist)
            else inferred_artist
        )
        existing_album = track.metadata.album if track.metadata else None

        query = MetadataQuery(
            title=inferred_title,
            artist=existing_artist,
            album=existing_album,
        )
        base_metadata = (
            track.metadata
            if track.metadata is not None
            else TrackMetadata(title=inferred_title, artist=inferred_artist)
        )

    if not query.title:
        return track

    artwork = None
    enriched_metadata = None

    if hasattr(provider, "lookup_result"):
        mb_result = provider.lookup_result(query)
        if mb_result is not None:
            enriched_metadata = mb_result.metadata
            should_fetch_art = track.artwork is None or force_artwork
            if should_fetch_art and artwork_provider is not None:
                artwork = find_artwork(mb_result, artwork_provider)
    else:
        enriched_metadata = provider.lookup(query)

    # Fallback to iTunes if metadata is missing or artwork is missing
    if itunes_provider is not None:
        needs_meta = enriched_metadata is None
        needs_art = (track.artwork is None or force_artwork) and artwork is None
        if needs_meta or needs_art:
            itunes_meta, itunes_art = itunes_provider.lookup_track_and_art(query)
            if needs_meta and itunes_meta is not None:
                enriched_metadata = itunes_meta
            if needs_art and itunes_art is not None:
                artwork = itunes_art

    if enriched_metadata is not None:
        orig_title = track.metadata.title if track.metadata else None
        orig_artist = track.metadata.artist if track.metadata else None
        orig_album = track.metadata.album if track.metadata else None
        orig_genre = track.metadata.genre if track.metadata else None
        orig_year = track.metadata.year if track.metadata else None
        orig_track_number = track.metadata.track_number if track.metadata else None

        metadata = TrackMetadata(
            title=orig_title or enriched_metadata.title or inferred_title,
            artist=orig_artist or enriched_metadata.artist or inferred_artist,
            album=orig_album or enriched_metadata.album,
            genre=orig_genre or enriched_metadata.genre,
            year=orig_year or enriched_metadata.year,
            track_number=orig_track_number or enriched_metadata.track_number,
        )
    elif inferred_title:
        orig_title = track.metadata.title if track.metadata else None
        orig_artist = track.metadata.artist if track.metadata else None
        orig_album = track.metadata.album if track.metadata else None
        orig_genre = track.metadata.genre if track.metadata else None
        orig_year = track.metadata.year if track.metadata else None
        orig_track_number = track.metadata.track_number if track.metadata else None

        metadata = TrackMetadata(
            title=orig_title or inferred_title,
            artist=orig_artist or inferred_artist,
            album=orig_album,
            genre=orig_genre,
            year=orig_year,
            track_number=orig_track_number,
        )
    else:
        metadata = base_metadata

    lyrics = None
    if lyrics_provider is not None and (track.lyrics is None or force_lyrics):
        effective_track = Track(file=track.file, metadata=metadata)
        lyrics_query = build_metadata_query(effective_track, fallback_filename=True)
        lyrics = lyrics_provider.lookup(lyrics_query)

    if (
        enriched_metadata is None
        and artwork is None
        and lyrics is None
        and track.metadata is not None
        and track.metadata == metadata
    ):
        return track

    return Track(
        file=track.file,
        metadata=metadata,
        artwork=artwork if artwork is not None else track.artwork,
        lyrics=lyrics if lyrics is not None else track.lyrics,
    )

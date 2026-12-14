from typing import Any

from music_manager.metadata.cover_art_archive import CoverArtArchiveProvider
from music_manager.metadata.diff import compare_metadata
from music_manager.metadata.enricher import enrich_tracks as enrich_track
from music_manager.metadata.fallback_lyrics import FallbackLyricsProvider
from music_manager.metadata.itunes import ITunesProvider
from music_manager.metadata.lrclib import LrcLibProvider
from music_manager.metadata.provider import MetadataProvider
from music_manager.metadata.writer import write_metadata
from music_manager.models.enrichment import EnrichmentItem, EnrichmentResult
from music_manager.models.metadata import TrackMetadata
from music_manager.models.track import Track


def enrich_tracks(
    tracks: list[Track],
    provider: MetadataProvider,
    artwork_provider: CoverArtArchiveProvider | None = None,
    force_artwork: bool = False,
    itunes_provider: ITunesProvider | None = None,
    lyrics_provider: LrcLibProvider | FallbackLyricsProvider | Any = None,
    force_lyrics: bool = False,
) -> tuple[list[EnrichmentItem], EnrichmentResult]:
    """Enrich tracks and return enrichment items with a summary."""

    result = EnrichmentResult(files_scanned=len(tracks))
    items = []

    for track in tracks:
        enriched_track = enrich_track(
            track,
            provider,
            artwork_provider=artwork_provider,
            force_artwork=force_artwork,
            itunes_provider=itunes_provider,
            lyrics_provider=lyrics_provider,
            force_lyrics=force_lyrics,
        )

        original_metadata = (
            track.metadata if track.metadata is not None else TrackMetadata()
        )
        changes: dict[str, tuple[object, object]] = (
            {
                change.field: (change.old_value, change.new_value)
                for change in compare_metadata(
                    original_metadata, enriched_track.metadata
                )
            }
            if enriched_track.metadata is not None
            else {}
        )

        if enriched_track.artwork is not None and (
            track.artwork != enriched_track.artwork
        ):
            changes["artwork"] = (None, enriched_track.artwork.url)

        if enriched_track.lyrics is not None and (
            track.lyrics != enriched_track.lyrics
        ):
            lyrics_desc = (
                "[Synced LRC]" if enriched_track.lyrics.is_synced else "[Plain Text]"
            )
            changes["lyrics"] = (None, lyrics_desc)

        if changes:
            result.files_with_changes += 1
            result.total_changes += len(changes)

        items.append(
            EnrichmentItem(
                original=track,
                enriched=enriched_track,
                changes=changes,
                artwork=enriched_track.artwork,
                lyrics=enriched_track.lyrics,
            )
        )

    return items, result


def apply_metadata_changes(
    item: EnrichmentItem,
    save_lrc_file: bool = False,
) -> None:
    """Write the enriched metadata to the track file."""

    if not item.changes or item.enriched.metadata is None:
        return

    kwargs: dict[str, Any] = {}
    if item.artwork is not None:
        kwargs["artwork"] = item.artwork
    if item.lyrics is not None:
        kwargs["lyrics"] = item.lyrics
    if save_lrc_file:
        kwargs["save_lrc_file"] = save_lrc_file

    write_metadata(
        item.enriched.file.path,
        item.enriched.metadata,
        **kwargs,
    )

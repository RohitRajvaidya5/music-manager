from music_manager.metadata.diff import compare_metadata
from music_manager.metadata.enricher import enrich_tracks as enrich_track
from music_manager.metadata.provider import MetadataProvider
from music_manager.metadata.writer import write_metadata
from music_manager.models.enrichment import EnrichmentItem, EnrichmentResult
from music_manager.models.track import Track


def enrich_tracks(
    tracks: list[Track],
    provider: MetadataProvider,
) -> tuple[list[EnrichmentItem], EnrichmentResult]:
    """Enrich tracks and return enrichment items with a summary."""

    result = EnrichmentResult(files_scanned=len(tracks))
    items = []

    for track in tracks:
        enriched_track = enrich_track(track, provider)

        changes: dict[str, tuple[object, object]] = (
            {
                change.field: (change.old_value, change.new_value)
                for change in compare_metadata(track.metadata, enriched_track.metadata)
            }
            if track.metadata is not None and enriched_track.metadata is not None
            else {}
        )

        if changes:
            result.files_with_changes += 1
            result.total_changes += len(changes)

        items.append(
            EnrichmentItem(
                original=track,
                enriched=enriched_track,
                changes=changes,
            )
        )

    return items, result


def apply_metadata_changes(item: EnrichmentItem) -> None:
    """Write the enriched metadata to the track file."""

    if not item.changes or item.enriched.metadata is None:
        return

    write_metadata(
        item.enriched.file.path,
        item.enriched.metadata,
    )

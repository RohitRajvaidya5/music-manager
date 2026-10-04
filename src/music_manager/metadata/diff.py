from music_manager.models.metadata import TrackMetadata
from music_manager.models.metadata_change import MetadataChange


def compare_metadata(
    current: TrackMetadata,
    enriched: TrackMetadata,
) -> list[MetadataChange]:
    """Return the metadata fields that would change."""

    changes = []

    fields = (
        "title",
        "artist",
        "album",
        "genre",
        "year",
        "track_number",
    )

    for field in fields:
        old_value = getattr(current, field)
        new_value = getattr(enriched, field)

        if old_value != new_value:
            changes.append(
                MetadataChange(
                    field=field,
                    old_value=old_value,
                    new_value=new_value,
                )
            )

    return changes

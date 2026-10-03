from music_manager.metadata.provider import MetadataProvider
from music_manager.models.metadata import TrackMetadata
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


def enrich_track(
    track: Track,
    provider: MetadataProvider,
) -> Track:
    """Enrich missing metadata using a metadata provider."""

    if track.metadata is None:
        return track

    enriched_metadata = provider.lookup(track)

    metadata = merge_metadata(
        track.metadata,
        enriched_metadata,
    )

    return Track(
        file=track.file,
        metadata=metadata,
    )

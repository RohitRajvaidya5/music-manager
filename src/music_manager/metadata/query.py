from music_manager.models.metadata_query import MetadataQuery
from music_manager.models.track import Track


def build_metadata_query(track: Track) -> MetadataQuery:
    """Build a metadata search query from an existing track."""

    metadata = track.metadata

    if metadata is None:
        return MetadataQuery()

    return MetadataQuery(
        title=metadata.title,
        artist=metadata.artist,
        album=metadata.album,
    )

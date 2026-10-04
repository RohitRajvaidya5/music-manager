from dataclasses import dataclass


@dataclass(frozen=True)
class MetadataQuery:
    """Information used to search for track metadata."""

    title: str | None = None
    artist: str | None = None
    album: str | None = None

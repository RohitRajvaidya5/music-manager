from abc import ABC, abstractmethod

from music_manager.models.metadata import TrackMetadata
from music_manager.models.metadata_query import MetadataQuery


class MetadataProvider(ABC):
    """Base interface for external metadata providers."""

    @abstractmethod
    def lookup(self, query: MetadataQuery) -> TrackMetadata | None:
        """Look up metadata for a track."""
        raise NotImplementedError


class FakeMetadataProvider(MetadataProvider):
    """Metadata provider used for testing."""

    def lookup(self, query: MetadataQuery) -> TrackMetadata | None:
        return TrackMetadata(
            title="External Title",
            artist="External Artist",
            album="External Album",
            genre="Rock",
            year=2026,
            track_number=5,
        )


class EmptyMetadataProvider(MetadataProvider):
    """Provider that returns no additional metadata."""

    def lookup(self, query: MetadataQuery) -> TrackMetadata | None:
        return None

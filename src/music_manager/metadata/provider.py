from abc import ABC, abstractmethod

from music_manager.models.metadata import TrackMetadata
from music_manager.models.track import Track


class MetadataProvider(ABC):
    """Base interface for external metadata providers."""

    @abstractmethod
    def lookup(self, track: Track) -> TrackMetadata:
        """Look up metadata for a track."""
        raise NotImplementedError


class EmptyMetadataProvider(MetadataProvider):
    """Provider that returns no additional metadata."""

    def lookup(self, track: Track) -> TrackMetadata:
        return TrackMetadata()

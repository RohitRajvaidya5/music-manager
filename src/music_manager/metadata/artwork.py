from abc import ABC, abstractmethod

from music_manager.models.artwork import AlbumArtwork
from music_manager.models.track import Track


class ArtworkProvider(ABC):
    @abstractmethod
    def lookup(self, track: Track) -> AlbumArtwork | None:
        """Find album artwork for a track."""
        raise NotImplementedError

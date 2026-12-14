from pathlib import Path

from music_manager.metadata.artwork import ArtworkProvider
from music_manager.models.track import Track, TrackFile


class EmptyArtworkProvider(ArtworkProvider):
    def lookup(self, track: Track):
        return None


def test_artwork_provider_can_return_no_artwork():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(file=track_file)

    provider = EmptyArtworkProvider()

    result = provider.lookup(track)

    assert result is None

from pathlib import Path

from music_manager.metadata.provider import EmptyMetadataProvider
from music_manager.models.track import Track, TrackFile


def test_empty_metadata_provider():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(file=track_file)

    provider = EmptyMetadataProvider()

    result = provider.lookup(track)

    assert result.title is None
    assert result.artist is None
    assert result.album is None

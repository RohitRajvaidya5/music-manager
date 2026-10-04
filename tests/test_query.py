from pathlib import Path

from music_manager.metadata.query import build_metadata_query
from music_manager.models.metadata import TrackMetadata
from music_manager.models.track import Track, TrackFile


def test_build_metadata_query():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="Test Song",
            artist="Test Artist",
            album="Test Album",
        ),
    )

    result = build_metadata_query(track)

    assert result.title == "Test Song"
    assert result.artist == "Test Artist"
    assert result.album == "Test Album"


def test_build_metadata_query_without_metadata():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(file=track_file)

    result = build_metadata_query(track)

    assert result.title is None
    assert result.artist is None
    assert result.album is None

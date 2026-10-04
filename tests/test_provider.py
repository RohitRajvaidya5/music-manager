from pathlib import Path

from music_manager.metadata.enricher import enrich_tracks
from music_manager.metadata.provider import EmptyMetadataProvider, FakeMetadataProvider
from music_manager.metadata.query import MetadataQuery
from music_manager.models.track import Track, TrackFile, TrackMetadata


def test_empty_metadata_provider():
    query = MetadataQuery(
        title="Test Song",
        artist="Test Artist",
        album="Test Album",
    )

    provider = EmptyMetadataProvider()

    result = provider.lookup(query)

    assert result is None


def test_enrich_track_fills_missing_metadata():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="Existing Title",
            artist=None,
            album=None,
            genre=None,
            year=None,
            track_number=None,
        ),
    )

    provider = FakeMetadataProvider()

    result = enrich_tracks(track, provider)

    assert result.metadata is not None
    assert result.metadata.title == "Existing Title"
    assert result.metadata.artist == "External Artist"
    assert result.metadata.album == "External Album"
    assert result.metadata.genre == "Rock"
    assert result.metadata.year == 2026
    assert result.metadata.track_number == 5

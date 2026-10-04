from pathlib import Path

from music_manager.metadata.enricher import enrich_tracks, merge_metadata
from music_manager.metadata.provider import EmptyMetadataProvider, FakeMetadataProvider
from music_manager.models.metadata import TrackMetadata
from music_manager.models.track import Track, TrackFile


def test_enrich_track_preserves_existing_metadata():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    metadata = TrackMetadata(
        title="Test Song",
        artist="Test Artist",
    )

    track = Track(
        file=track_file,
        metadata=metadata,
    )

    provider = EmptyMetadataProvider()

    result = enrich_tracks(track, provider)

    assert result.metadata == metadata


def test_enrich_track_returns_track():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    metadata = TrackMetadata(
        title="Test Song",
        artist="Test Artist",
    )

    track = Track(
        file=track_file,
        metadata=metadata,
    )

    provider = EmptyMetadataProvider()
    result = enrich_tracks(track, provider)

    assert result == track


def test_merge_metadata_fills_missing_fields():
    existing = TrackMetadata(
        title="Existing Title",
        artist=None,
        album="Existing Album",
    )

    enriched = TrackMetadata(
        title="Enriched Title",
        artist="Test Artist",
        album="Enriched Album",
        genre="Rock",
        year=2026,
        track_number=3,
    )

    result = merge_metadata(existing, enriched)

    assert result.title == "Existing Title"
    assert result.artist == "Test Artist"
    assert result.album == "Existing Album"
    assert result.genre == "Rock"
    assert result.year == 2026
    assert result.track_number == 3


def test_merge_metadata_preserves_existing_fields():
    existing = TrackMetadata(
        title="Existing Title",
        artist="Existing Artist",
        album="Existing Album",
        genre="Rock",
        year=2025,
        track_number=2,
    )

    enriched = TrackMetadata(
        title="Different Title",
        artist="Different Artist",
        album="Different Album",
        genre="Pop",
        year=2026,
        track_number=5,
    )

    result = merge_metadata(existing, enriched)

    assert result == existing


# def test_enrich_track_preserves_existing_metadata():
#     track_file = TrackFile(
#         path=Path("song.mp3"),
#         filename="song.mp3",
#         extension=".mp3",
#         size=1000,
#     )

#     metadata = TrackMetadata(
#         title="Test Song",
#         artist="Test Artist",
#     )

#     track = Track(
#         file=track_file,
#         metadata=metadata,
#     )

#     provider = EmptyMetadataProvider()
#     result = enrich_track(track, provider)

#     assert result.metadata == metadata


def test_enrich_track_handles_missing_metadata():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="Local Title",
            artist=None,
            album=None,
        ),
    )

    provider = FakeMetadataProvider()

    result = enrich_tracks(track, provider)

    assert result.metadata is not None
    assert result.metadata.title == "Local Title"
    assert result.metadata.artist == "External Artist"
    assert result.metadata.album == "External Album"
    assert result.metadata.genre == "Rock"
    assert result.metadata.year == 2026
    assert result.metadata.track_number == 5

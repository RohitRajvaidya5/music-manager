from pathlib import Path
from unittest.mock import MagicMock

from music_manager.metadata.enricher import enrich_tracks, merge_metadata
from music_manager.metadata.provider import EmptyMetadataProvider, FakeMetadataProvider
from music_manager.models.artwork import AlbumArtwork
from music_manager.models.metadata import TrackMetadata
from music_manager.models.musicbrainz import MusicBrainzResult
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


def test_enrich_track_fetches_artwork_when_available():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="Local Song",
            artist="Local Artist",
        ),
    )

    provider = MagicMock()
    provider.lookup_result.return_value = MusicBrainzResult(
        metadata=TrackMetadata(
            title="Local Song",
            artist="Local Artist",
            album="Discovered Album",
        ),
        release_id="rel-999",
    )

    artwork_provider = MagicMock()
    artwork_provider.lookup.return_value = AlbumArtwork(
        url="https://example.com/front.jpg",
    )

    result = enrich_tracks(track, provider, artwork_provider=artwork_provider)

    assert result.artwork is not None
    assert result.artwork.url == "https://example.com/front.jpg"
    assert result.metadata.album == "Discovered Album"


def test_enrich_track_infers_from_filename_when_metadata_is_none():
    track_file = TrackFile(
        path=Path("Engelbert Humperdinck - A Man Without Love.mp3"),
        filename="Engelbert Humperdinck - A Man Without Love.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(file=track_file, metadata=None)

    provider = MagicMock()
    provider.lookup_result.return_value = MusicBrainzResult(
        metadata=TrackMetadata(
            title="A Man Without Love",
            artist="Engelbert Humperdinck",
            album="A Man Without Love",
            year=1968,
            track_number=1,
        ),
        release_id="rel-123",
    )

    result = enrich_tracks(track, provider)

    # Verify query made to provider used the filename-inferred title & artist
    query = provider.lookup_result.call_args[0][0]
    assert query.title == "A Man Without Love"
    assert query.artist == "Engelbert Humperdinck"

    # Verify enriched metadata
    assert result.metadata is not None
    assert result.metadata.title == "A Man Without Love"
    assert result.metadata.artist == "Engelbert Humperdinck"
    assert result.metadata.album == "A Man Without Love"
    assert result.metadata.year == 1968
    assert result.metadata.track_number == 1


def test_enrich_track_infers_from_filename_when_title_is_none():
    track_file = TrackFile(
        path=Path("Queen - Bohemian Rhapsody.flac"),
        filename="Queen - Bohemian Rhapsody.flac",
        extension=".flac",
        size=1000,
    )
    track = Track(file=track_file, metadata=TrackMetadata(title=None, artist=None))

    provider = MagicMock()
    provider.lookup_result.return_value = MusicBrainzResult(
        metadata=TrackMetadata(
            title="Bohemian Rhapsody",
            artist="Queen",
            album="A Night at the Opera",
            year=1975,
            track_number=11,
        ),
        release_id="rel-456",
    )

    result = enrich_tracks(track, provider)

    query = provider.lookup_result.call_args[0][0]
    assert query.title == "Bohemian Rhapsody"
    assert query.artist == "Queen"
    assert result.metadata is not None
    assert result.metadata.album == "A Night at the Opera"

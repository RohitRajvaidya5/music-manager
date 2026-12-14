from pathlib import Path
from unittest.mock import MagicMock, patch

from music_manager.metadata.provider import EmptyMetadataProvider
from music_manager.metadata.service import (
    EnrichmentItem,
    apply_metadata_changes,
    enrich_tracks,
)
from music_manager.models.artwork import AlbumArtwork
from music_manager.models.metadata import TrackMetadata
from music_manager.models.musicbrainz import MusicBrainzResult
from music_manager.models.track import Track, TrackFile


def test_enrich_tracks_returns_summary():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="Song",
            artist="Artist",
        ),
    )

    enriched_tracks, result = enrich_tracks(
        [track],
        EmptyMetadataProvider(),
    )

    assert len(enriched_tracks) == 1
    assert result.files_scanned == 1
    assert result.files_with_changes == 0
    assert result.total_changes == 0


def test_enrich_tracks_with_artwork_adds_to_changes():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="Song",
            artist="Artist",
        ),
    )

    provider = MagicMock()
    provider.lookup_result.return_value = MusicBrainzResult(
        metadata=TrackMetadata(
            title="Song",
            artist="Artist",
            album="New Album",
        ),
        release_id="rel-123",
    )

    artwork_provider = MagicMock()
    artwork_provider.lookup.return_value = AlbumArtwork(
        url="https://example.com/cover.jpg",
    )

    items, result = enrich_tracks(
        [track],
        provider,
        artwork_provider=artwork_provider,
    )

    assert len(items) == 1
    assert result.files_with_changes == 1
    assert "album" in items[0].changes
    assert "artwork" in items[0].changes
    assert items[0].changes["artwork"] == (None, "https://example.com/cover.jpg")
    assert items[0].artwork is not None
    assert items[0].artwork.url == "https://example.com/cover.jpg"


def test_apply_metadata_changes_writes_metadata():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    original = Track(
        file=track_file,
        metadata=TrackMetadata(title="Old Title"),
    )

    enriched = Track(
        file=track_file,
        metadata=TrackMetadata(title="New Title"),
    )

    item = EnrichmentItem(
        original=original,
        enriched=enriched,
        changes={
            "title": ("Old Title", "New Title"),
        },
    )

    with patch("music_manager.metadata.service.write_metadata") as mock_write:
        apply_metadata_changes(item)

    mock_write.assert_called_once_with(
        track_file.path,
        enriched.metadata,
    )


def test_apply_metadata_changes_with_artwork_passes_artwork_to_writer():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    original = Track(
        file=track_file,
        metadata=TrackMetadata(title="Old Title"),
    )

    artwork = AlbumArtwork(url="https://example.com/art.jpg")

    enriched = Track(
        file=track_file,
        metadata=TrackMetadata(title="New Title"),
        artwork=artwork,
    )

    item = EnrichmentItem(
        original=original,
        enriched=enriched,
        changes={
            "title": ("Old Title", "New Title"),
            "artwork": (None, artwork.url),
        },
        artwork=artwork,
    )

    with patch("music_manager.metadata.service.write_metadata") as mock_write:
        apply_metadata_changes(item)

    mock_write.assert_called_once_with(
        track_file.path,
        enriched.metadata,
        artwork=artwork,
    )


def test_enrich_tracks_without_metadata_tracks_all_changes():
    track_file = TrackFile(
        path=Path("A Man Without Love.mp3"),
        filename="A Man Without Love.mp3",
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

    items, result = enrich_tracks([track], provider)

    assert len(items) == 1
    assert result.files_with_changes == 1
    assert "title" in items[0].changes
    assert "artist" in items[0].changes
    assert "album" in items[0].changes
    assert items[0].changes["title"] == (None, "A Man Without Love")
    assert items[0].changes["artist"] == (None, "Engelbert Humperdinck")

from pathlib import Path
from unittest.mock import patch

from music_manager.metadata.provider import EmptyMetadataProvider
from music_manager.metadata.service import (
    EnrichmentItem,
    apply_metadata_changes,
    enrich_tracks,
)
from music_manager.models.metadata import TrackMetadata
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

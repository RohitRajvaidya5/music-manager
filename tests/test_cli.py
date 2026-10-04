from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from music_manager.main import app
from music_manager.models.enrichment import EnrichmentItem, EnrichmentResult
from music_manager.models.metadata import TrackMetadata
from music_manager.models.track import Track, TrackFile


runner = CliRunner()


def create_enrichment_item() -> EnrichmentItem:
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    original = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="Old Title",
            artist="Test Artist",
        ),
    )

    enriched = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="Old Title",
            artist="Test Artist",
            year=2026,
        ),
    )

    return EnrichmentItem(
        original=original,
        enriched=enriched,
        changes={
            "year": (None, 2026),
        },
    )


def test_enrich_dry_run_does_not_write():
    item = create_enrichment_item()
    result_data = EnrichmentResult(
        files_scanned=1,
        files_with_changes=1,
        total_changes=1,
    )

    with (
        patch("music_manager.main.scan_directory", return_value=[]),
        patch(
            "music_manager.main.enrich_tracks",
            return_value=([item], result_data),
        ),
        patch("music_manager.main.apply_metadata_changes") as mock_write,
    ):
        result = runner.invoke(
            app,
            ["enrich", "test_music", "--dry-run"],
        )

    assert result.exit_code == 0
    assert "Dry run: no changes written." in result.stdout
    mock_write.assert_not_called()


def test_enrich_yes_writes_metadata():
    item = create_enrichment_item()
    result_data = EnrichmentResult(
        files_scanned=1,
        files_with_changes=1,
        total_changes=1,
    )

    with (
        patch("music_manager.main.scan_directory", return_value=[]),
        patch(
            "music_manager.main.enrich_tracks",
            return_value=([item], result_data),
        ),
        patch("music_manager.main.apply_metadata_changes") as mock_write,
    ):
        result = runner.invoke(
            app,
            ["enrich", "test_music", "--yes"],
        )

    assert result.exit_code == 0
    assert "Updated successfully." in result.stdout
    mock_write.assert_called_once_with(item)


def test_enrich_decline_skips_metadata():
    item = create_enrichment_item()
    result_data = EnrichmentResult(
        files_scanned=1,
        files_with_changes=1,
        total_changes=1,
    )

    with (
        patch("music_manager.main.scan_directory", return_value=[]),
        patch(
            "music_manager.main.enrich_tracks",
            return_value=([item], result_data),
        ),
        patch("music_manager.main.apply_metadata_changes") as mock_write,
    ):
        result = runner.invoke(
            app,
            ["enrich", "test_music"],
            input="n\n",
        )

    assert result.exit_code == 0
    assert "Skipped." in result.stdout
    mock_write.assert_not_called()

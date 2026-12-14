from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from music_manager.main import app
from music_manager.models.artwork import AlbumArtwork
from music_manager.models.enrichment import EnrichmentItem, EnrichmentResult
from music_manager.models.metadata import TrackMetadata
from music_manager.models.track import Track, TrackFile

runner = CliRunner()


def create_enrichment_item(with_artwork: bool = False) -> EnrichmentItem:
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

    artwork = (
        AlbumArtwork(url="https://example.com/cover.jpg") if with_artwork else None
    )

    enriched = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="Old Title",
            artist="Test Artist",
            year=2026,
        ),
        artwork=artwork,
    )

    changes: dict[str, tuple[object, object]] = {
        "year": (None, 2026),
    }
    if with_artwork and artwork:
        changes["artwork"] = (None, artwork.url)

    return EnrichmentItem(
        original=original,
        enriched=enriched,
        changes=changes,
        artwork=artwork,
    )


def test_version_command():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "Music Metadata Manager" in result.stdout


def test_scan_command_empty_dir(tmp_path):
    result = runner.invoke(app, ["scan", str(tmp_path)])
    assert result.exit_code == 0
    assert "Found 0 music files." in result.stdout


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


def test_enrich_shows_artwork_differences():
    item = create_enrichment_item(with_artwork=True)
    result_data = EnrichmentResult(
        files_scanned=1,
        files_with_changes=1,
        total_changes=2,
    )

    with (
        patch("music_manager.main.scan_directory", return_value=[]),
        patch(
            "music_manager.main.enrich_tracks",
            return_value=([item], result_data),
        ),
        patch("music_manager.main.apply_metadata_changes"),
    ):
        result = runner.invoke(
            app,
            ["enrich", "test_music", "--dry-run"],
        )

    assert result.exit_code == 0
    assert "artwork:" in result.stdout
    assert "https://example.com/cover.jpg" in result.stdout


def test_artwork_command_dry_run():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(file=track_file, metadata=TrackMetadata(title="Song"))
    artwork = AlbumArtwork(url="https://example.com/art.jpg")

    with (
        patch("music_manager.main.scan_directory", return_value=[track_file]),
        patch("music_manager.main.build_tracks", return_value=[track]),
        patch(
            "music_manager.main.fetch_artwork_for_track",
            return_value=artwork,
        ),
        patch("music_manager.main.apply_artwork_to_file") as mock_apply,
    ):
        result = runner.invoke(app, ["artwork", "test_music", "--dry-run"])

    assert result.exit_code == 0
    assert "Artwork found: https://example.com/art.jpg" in result.stdout
    assert "Dry run: no changes written." in result.stdout
    mock_apply.assert_not_called()


def test_artwork_command_yes():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(file=track_file, metadata=TrackMetadata(title="Song"))
    artwork = AlbumArtwork(url="https://example.com/art.jpg")

    with (
        patch("music_manager.main.scan_directory", return_value=[track_file]),
        patch("music_manager.main.build_tracks", return_value=[track]),
        patch(
            "music_manager.main.fetch_artwork_for_track",
            return_value=artwork,
        ),
        patch(
            "music_manager.main.apply_artwork_to_file",
            return_value=True,
        ) as mock_apply,
    ):
        result = runner.invoke(app, ["artwork", "test_music", "--yes"])

    assert result.exit_code == 0
    assert "Updated artwork successfully." in result.stdout
    assert "Files updated:       1" in result.stdout
    mock_apply.assert_called_once_with(track_file.path, artwork)


def test_all_command_runs_each_command_sequentially_with_yes():
    with (
        patch("music_manager.main.enrich") as mock_enrich,
        patch("music_manager.main.artwork") as mock_artwork,
        patch("music_manager.main.lyrics") as mock_lyrics,
        patch("music_manager.main.rename") as mock_rename,
    ):
        result = runner.invoke(app, ["all-command", "test_music"])

    assert result.exit_code == 0
    assert "ALL-COMMAND: Running each command one by one" in result.stdout
    assert "ALL-COMMAND: All commands completed." in result.stdout

    mock_enrich.assert_called_once_with(
        path=Path("test_music"),
        yes=True,
        dry_run=False,
        rename=False,
        force_artwork=False,
        lyrics=False,
        force_lyrics=False,
        save_lrc=False,
        all_command=False,
    )
    mock_artwork.assert_called_once_with(
        path=Path("test_music"),
        force=False,
        yes=True,
        dry_run=False,
    )
    mock_lyrics.assert_called_once_with(
        path=Path("test_music"),
        force=False,
        save_lrc=False,
        yes=True,
        dry_run=False,
    )
    mock_rename.assert_called_once_with(
        path=Path("test_music"),
        format="{title}",
        yes=True,
        dry_run=False,
    )


def test_all_command_dry_run():
    with (
        patch("music_manager.main.enrich") as mock_enrich,
        patch("music_manager.main.artwork") as mock_artwork,
        patch("music_manager.main.lyrics") as mock_lyrics,
        patch("music_manager.main.rename") as mock_rename,
    ):
        result = runner.invoke(app, ["all-command", "test_music", "--dry-run"])

    assert result.exit_code == 0
    assert "ALL-COMMAND: Running each command one by one (--dry-run)" in result.stdout

    mock_enrich.assert_called_once_with(
        path=Path("test_music"),
        yes=False,
        dry_run=True,
        rename=False,
        force_artwork=False,
        lyrics=False,
        force_lyrics=False,
        save_lrc=False,
        all_command=False,
    )
    mock_artwork.assert_called_once_with(
        path=Path("test_music"),
        force=False,
        yes=False,
        dry_run=True,
    )
    mock_lyrics.assert_called_once_with(
        path=Path("test_music"),
        force=False,
        save_lrc=False,
        yes=False,
        dry_run=True,
    )
    mock_rename.assert_called_once_with(
        path=Path("test_music"),
        format="{title}",
        yes=False,
        dry_run=True,
    )


def test_enrich_with_all_command_option():
    with patch("music_manager.main.run_all_commands") as mock_run_all:
        result = runner.invoke(app, ["enrich", "test_music", "--all-command"])

    assert result.exit_code == 0
    mock_run_all.assert_called_once_with(
        path=Path("test_music"),
        yes=True,
        dry_run=False,
        force_artwork=False,
        force_lyrics=False,
        save_lrc=False,
    )


def test_all_command_alias():
    with patch("music_manager.main.run_all_commands") as mock_run_all:
        result = runner.invoke(app, ["all_command", "test_music"])

    assert result.exit_code == 0
    mock_run_all.assert_called_once()


def test_scan_single_file_success(tmp_path):
    song = tmp_path / "track.mp3"
    song.write_bytes(b"dummy mp3 data")

    result = runner.invoke(app, ["scan", str(song)])
    assert result.exit_code == 0
    assert "Found 1 music files." in result.stdout
    assert "File: track.mp3" in result.stdout


def test_scan_single_file_unsupported_error(tmp_path):
    txt_file = tmp_path / "notes.txt"
    txt_file.write_text("not music")

    result = runner.invoke(app, ["scan", str(txt_file)])
    assert result.exit_code == 1
    assert "Error: Unsupported audio format '.txt'" in result.output


def test_scan_single_file_nonexistent_error():
    result = runner.invoke(app, ["scan", "missing_song.mp3"])
    assert result.exit_code == 1
    assert "Error: File does not exist: missing_song.mp3" in result.output


def test_enrich_single_file_dry_run(tmp_path):
    song = tmp_path / "track.flac"
    song.write_bytes(b"flac data")

    item = create_enrichment_item()
    result_data = EnrichmentResult(
        files_scanned=1,
        files_with_changes=1,
        total_changes=1,
    )

    with (
        patch("music_manager.main.enrich_tracks", return_value=([item], result_data)),
        patch("music_manager.main.apply_metadata_changes") as mock_apply,
    ):
        result = runner.invoke(app, ["enrich", str(song), "--dry-run"])

    assert result.exit_code == 0
    assert "Dry run: no changes written." in result.stdout
    mock_apply.assert_not_called()


def test_artwork_single_file_dry_run(tmp_path):
    song = tmp_path / "track.mp3"
    song.write_bytes(b"mp3 data")
    artwork = AlbumArtwork(url="https://example.com/art.jpg")

    with (
        patch("music_manager.main.fetch_artwork_for_track", return_value=artwork),
        patch("music_manager.main.apply_artwork_to_file") as mock_apply,
    ):
        result = runner.invoke(app, ["artwork", str(song), "--dry-run"])

    assert result.exit_code == 0
    assert "Artwork found: https://example.com/art.jpg" in result.stdout
    assert "Dry run: no changes written." in result.stdout
    mock_apply.assert_not_called()


def test_rename_single_file_dry_run(tmp_path):
    song = tmp_path / "track.mp3"
    song.write_bytes(b"mp3 data")

    with patch(
        "music_manager.renamer.renamer.generate_filename",
        return_value="Renamed Track.mp3",
    ):
        result = runner.invoke(app, ["rename", str(song), "--dry-run"])

    assert result.exit_code == 0
    assert "Dry run: no changes written." in result.stdout


def test_lyrics_single_file_dry_run(tmp_path):
    song = tmp_path / "track.mp3"
    song.write_bytes(b"mp3 data")

    with (
        patch("music_manager.main.build_metadata_query") as mock_query,
        patch("music_manager.metadata.lrclib.LrcLibProvider.lookup") as mock_lookup,
        patch("music_manager.main.write_lyrics") as mock_write,
    ):
        from music_manager.models.lyrics import Lyrics
        from music_manager.models.metadata_query import MetadataQuery

        mock_query.return_value = MetadataQuery(title="Song", artist="Artist")
        mock_lookup.return_value = Lyrics(synced="[00:01.00] Test")
        result = runner.invoke(app, ["lyrics", str(song), "--dry-run"])

    assert result.exit_code == 0
    assert "Lyrics found: Synced (LRC)" in result.stdout
    assert "Dry run: no changes written." in result.stdout
    mock_write.assert_not_called()


def test_all_command_single_file(tmp_path):
    song = tmp_path / "track.mp3"
    song.write_bytes(b"mp3 data")

    with (
        patch("music_manager.main.enrich") as mock_enrich,
        patch("music_manager.main.artwork") as mock_artwork,
        patch("music_manager.main.lyrics") as mock_lyrics,
        patch("music_manager.main.rename") as mock_rename,
    ):
        result = runner.invoke(app, ["all-command", str(song)])

    assert result.exit_code == 0
    assert "Target File:" in result.stdout
    mock_enrich.assert_called_once_with(
        path=song,
        yes=True,
        dry_run=False,
        rename=False,
        force_artwork=False,
        lyrics=False,
        force_lyrics=False,
        save_lrc=False,
        all_command=False,
    )
    mock_artwork.assert_called_once_with(
        path=song,
        force=False,
        yes=True,
        dry_run=False,
    )
    mock_lyrics.assert_called_once_with(
        path=song,
        force=False,
        save_lrc=False,
        yes=True,
        dry_run=False,
    )
    mock_rename.assert_called_once_with(
        path=song,
        format="{title}",
        yes=True,
        dry_run=False,
    )

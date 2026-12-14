from pathlib import Path

from typer.testing import CliRunner

import music_manager
from music_manager import (
    AlbumArtwork,
    EnrichmentItem,
    EnrichmentResult,
    Lyrics,
    MetadataQuery,
    MusicBrainzProvider,
    RenameItem,
    Track,
    TrackFile,
    TrackMetadata,
    apply_rename,
    enrich_tracks,
    plan_renames,
    read_metadata,
    scan_directory,
    scan_file,
    scan_path,
    write_metadata,
)
from music_manager.main import app

runner = CliRunner()


def test_top_level_exports() -> None:
    """Verify core library features and models are exported at package root."""
    assert hasattr(music_manager, "__version__")
    assert callable(scan_directory)
    assert callable(scan_file)
    assert callable(scan_path)
    assert callable(read_metadata)
    assert callable(write_metadata)
    assert callable(enrich_tracks)
    assert callable(plan_renames)
    assert callable(apply_rename)
    assert Track is not None
    assert TrackMetadata is not None
    assert TrackFile is not None
    assert AlbumArtwork is not None
    assert Lyrics is not None
    assert MetadataQuery is not None
    assert EnrichmentItem is not None
    assert EnrichmentResult is not None
    assert RenameItem is not None
    assert MusicBrainzProvider is not None


def test_companion_lrc_file_renamed_alongside_audio(tmp_path: Path) -> None:
    """Verify companion .lrc file is renamed when audio file is renamed."""
    audio_file = tmp_path / "old_song.mp3"
    audio_file.write_bytes(b"dummy audio data")
    lrc_file = tmp_path / "old_song.lrc"
    lrc_file.write_text("[00:10.00] Line 1\n[00:20.00] Line 2", encoding="utf-8")

    track_file = TrackFile(
        path=audio_file,
        filename=audio_file.name,
        extension=".mp3",
        size=len(audio_file.read_bytes()),
    )
    metadata = TrackMetadata(title="New Song Title")
    track = Track(file=track_file, metadata=metadata)

    new_path = tmp_path / "New Song Title.mp3"
    item = RenameItem(
        track=track,
        old_path=audio_file,
        new_path=new_path,
        old_filename="old_song.mp3",
        new_filename="New Song Title.mp3",
        changed=True,
    )

    result_path = apply_rename(item)
    assert result_path.exists()
    assert result_path.name == "New Song Title.mp3"
    assert not audio_file.exists()

    # Verify companion .lrc is also renamed
    expected_lrc = tmp_path / "New Song Title.lrc"
    assert expected_lrc.exists()
    assert not lrc_file.exists()
    assert "[00:10.00] Line 1" in expected_lrc.read_text(encoding="utf-8")


def test_cli_handles_missing_directory_gracefully() -> None:
    """Verify CLI produces a clean error when directory is missing."""
    result = runner.invoke(app, ["scan", "nonexistent_dir_xyz_123"])
    assert result.exit_code == 1
    assert "Error: Directory does not exist" in result.output
    # Ensure raw Python traceback is NOT displayed
    assert "Traceback (most recent call last)" not in result.output


def test_cli_version_outputs_dynamic_version() -> None:
    """Verify CLI version command matches package __version__."""
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert f"Music Metadata Manager v{music_manager.__version__}" in result.output

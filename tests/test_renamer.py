import shutil
from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from music_manager.main import app
from music_manager.models.enrichment import EnrichmentItem, EnrichmentResult
from music_manager.models.metadata import TrackMetadata
from music_manager.models.track import Track, TrackFile
from music_manager.renamer.renamer import (
    apply_rename,
    generate_filename,
    plan_renames,
    rename_track_file,
)
from music_manager.renamer.sanitizer import sanitize_filename


def get_sample_mp3() -> Path:
    candidates = [
        Path(r"test_music\Engelbert Humperdinck - A Man Without Love.mp3"),
        Path(r"test_music\A Man Without Love(MP3_320K).mp3"),
    ]
    for c in candidates:
        if c.exists():
            return c
    mp3s = list(Path("test_music").glob("*.mp3"))
    if mp3s:
        return mp3s[0]
    raise FileNotFoundError("No sample MP3 file found in test_music")


SAMPLE_MP3 = get_sample_mp3()
runner = CliRunner()


def test_sanitize_filename_removes_illegal_characters():
    assert sanitize_filename("AC/DC") == "AC - DC"
    assert sanitize_filename("Who: Are You?") == "Who - Are You"
    assert sanitize_filename('Song "Special" Mix') == "Song Special Mix"
    assert sanitize_filename("Track <One> | Part *") == "Track One Part"
    assert sanitize_filename("  Leading and trailing.  ") == "Leading and trailing"
    assert sanitize_filename("") == ""


def test_generate_filename_default_title():
    track_file = TrackFile(
        path=Path("raw_track.mp3"),
        filename="raw_track.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="A Man Without Love",
            artist="Engelbert Humperdinck",
        ),
    )

    new_name = generate_filename(track)
    assert new_name == "A Man Without Love.mp3"


def test_generate_filename_with_artist_and_title():
    track_file = TrackFile(
        path=Path("raw_track.mp3"),
        filename="raw_track.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="A Man Without Love",
            artist="Engelbert Humperdinck",
        ),
    )

    new_name = generate_filename(track, template="{artist} - {title}")
    assert new_name == "Engelbert Humperdinck - A Man Without Love.mp3"


def test_generate_filename_falls_back_when_no_artist():
    track_file = TrackFile(
        path=Path("raw_track.mp3"),
        filename="raw_track.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="A Man Without Love",
            artist=None,
        ),
    )

    new_name = generate_filename(track)
    assert new_name == "A Man Without Love.mp3"


def test_generate_filename_returns_none_without_title():
    track_file = TrackFile(
        path=Path("unknown.mp3"),
        filename="unknown.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(
        file=track_file,
        metadata=TrackMetadata(artist="Unknown Artist"),
    )

    assert generate_filename(track) is None


def test_generate_filename_custom_template():
    track_file = TrackFile(
        path=Path("track01.flac"),
        filename="track01.flac",
        extension=".flac",
        size=2000,
    )
    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="My Song",
            artist="Artist",
            album="Greatest Hits",
            track_number=4,
        ),
    )

    new_name = generate_filename(track, template="{track:02d} - {title}")
    assert new_name == "04 - My Song.flac"


def test_plan_renames_detects_changes_and_handles_collisions(tmp_path):
    p1 = tmp_path / "ugly_name_1.mp3"
    p2 = tmp_path / "ugly_name_2.mp3"
    p1.write_bytes(b"data1")
    p2.write_bytes(b"data2")

    t1 = Track(
        file=TrackFile(path=p1, filename=p1.name, extension=".mp3", size=5),
        metadata=TrackMetadata(title="Song", artist="Artist"),
    )
    t2 = Track(
        file=TrackFile(path=p2, filename=p2.name, extension=".mp3", size=5),
        metadata=TrackMetadata(title="Song", artist="Artist"),
    )

    items, result = plan_renames([t1, t2])

    assert result.files_scanned == 2
    assert result.files_with_changes == 2
    assert items[0].new_filename == "Song.mp3"
    assert items[1].new_filename == "Song (1).mp3"


def test_plan_renames_unchanged_file(tmp_path):
    p = tmp_path / "Song.mp3"
    p.write_bytes(b"data")

    t = Track(
        file=TrackFile(path=p, filename=p.name, extension=".mp3", size=4),
        metadata=TrackMetadata(title="Song", artist="Artist"),
    )

    items, result = plan_renames([t])

    assert result.files_scanned == 1
    assert result.files_with_changes == 0
    assert items[0].changed is False


def test_apply_rename_renames_file_on_disk(tmp_path):
    p = tmp_path / "old_name.mp3"
    p.write_bytes(b"test audio content")

    t = Track(
        file=TrackFile(path=p, filename=p.name, extension=".mp3", size=18),
        metadata=TrackMetadata(title="New Name", artist="Artist"),
    )

    items, _ = plan_renames([t])
    assert items[0].changed is True

    new_path = apply_rename(items[0])
    assert new_path.name == "New Name.mp3"
    assert not p.exists()
    assert new_path.exists()
    assert new_path.read_bytes() == b"test audio content"


def test_rename_track_file_direct(tmp_path):
    p = tmp_path / "original.mp3"
    p.write_bytes(b"mp3 data")

    t = Track(
        file=TrackFile(path=p, filename=p.name, extension=".mp3", size=8),
        metadata=TrackMetadata(title="Direct", artist="Rename"),
    )

    new_p = rename_track_file(t, "Proper - Name.mp3")
    assert new_p.name == "Proper - Name.mp3"
    assert new_p.exists()
    assert not p.exists()


def test_rename_cli_dry_run(tmp_path):
    music_dir = tmp_path / "music"
    music_dir.mkdir()
    song_path = music_dir / "A Man Without Love(MP3_320K).mp3"
    shutil.copy2(SAMPLE_MP3, song_path)

    result = runner.invoke(app, ["rename", str(music_dir), "--dry-run"])

    assert result.exit_code == 0
    assert "Proposed rename:" in result.stdout
    assert "A Man Without Love.mp3" in result.stdout
    assert "Dry run: no changes written." in result.stdout

    # File remains with old name
    assert song_path.exists()


def test_rename_cli_yes(tmp_path):
    music_dir = tmp_path / "music"
    music_dir.mkdir()
    song_path = music_dir / "A Man Without Love(MP3_320K).mp3"
    shutil.copy2(SAMPLE_MP3, song_path)

    result = runner.invoke(app, ["rename", str(music_dir), "--yes"])

    assert result.exit_code == 0
    assert "Renamed successfully." in result.stdout
    assert "Files renamed:       1" in result.stdout

    expected_path = music_dir / "A Man Without Love.mp3"
    assert expected_path.exists()
    assert not song_path.exists()


def test_rename_cli_interactive_decline(tmp_path):
    music_dir = tmp_path / "music"
    music_dir.mkdir()
    song_path = music_dir / "A Man Without Love(MP3_320K).mp3"
    shutil.copy2(SAMPLE_MP3, song_path)

    result = runner.invoke(
        app,
        ["rename", str(music_dir)],
        input="n\n",
    )

    assert result.exit_code == 0
    assert "Skipped." in result.stdout
    assert "Files renamed:       0" in result.stdout
    assert "Files skipped:       1" in result.stdout
    assert song_path.exists()


def test_enrich_cli_with_rename_flag(tmp_path):
    music_dir = tmp_path / "music"
    music_dir.mkdir()
    song_path = music_dir / "A Man Without Love(MP3_320K).mp3"
    shutil.copy2(SAMPLE_MP3, song_path)

    track_file = TrackFile(
        path=song_path,
        filename=song_path.name,
        extension=".mp3",
        size=1000,
    )

    enriched_track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="A Man Without Love",
            artist="Engelbert Humperdinck",
            album="Enriched Album",
        ),
    )

    item = EnrichmentItem(
        original=Track(file=track_file, metadata=TrackMetadata()),
        enriched=enriched_track,
        changes={"album": (None, "Enriched Album")},
    )

    result_data = EnrichmentResult(
        files_scanned=1,
        files_with_changes=1,
        total_changes=1,
    )

    with (
        patch("music_manager.main.scan_directory", return_value=[track_file]),
        patch(
            "music_manager.main.enrich_tracks",
            return_value=([item], result_data),
        ),
        patch("music_manager.main.apply_metadata_changes"),
    ):
        res = runner.invoke(
            app,
            ["enrich", str(music_dir), "--yes", "--rename"],
        )

    assert res.exit_code == 0
    assert "filename:" in res.stdout
    assert "Files renamed:       1" in res.stdout
    expected_path = music_dir / "A Man Without Love.mp3"
    assert expected_path.exists()


def test_rename_cli_with_custom_format(tmp_path):
    music_dir = tmp_path / "music"
    music_dir.mkdir()
    song_path = music_dir / "A Man Without Love(MP3_320K).mp3"
    shutil.copy2(SAMPLE_MP3, song_path)

    result = runner.invoke(
        app,
        ["rename", str(music_dir), "--yes", "--format", "{artist} - {title}"],
    )

    assert result.exit_code == 0
    expected_path = music_dir / "Engelbert Humperdinck - A Man Without Love.mp3"
    assert expected_path.exists()

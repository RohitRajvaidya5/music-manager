import pytest

from music_manager.scanner import scan_directory
from music_manager.scanner.scanner import count_extensions


def test_scan_directory_finds_supported_files(tmp_path):
    music_dir = tmp_path / "Music"
    music_dir.mkdir()

    song = music_dir / "song.mp3"
    song.write_bytes(b"fake mp3 content")

    tracks = scan_directory(music_dir)

    assert len(tracks) == 1
    assert tracks[0].filename == "song.mp3"
    assert tracks[0].extension == ".mp3"
    assert tracks[0].size == len(b"fake mp3 content")


def test_scan_directory_finds_files_recursively(tmp_path):
    artist_dir = tmp_path / "Music" / "Artist"
    artist_dir.mkdir(parents=True)

    song = artist_dir / "song.flac"
    song.write_bytes(b"fake flac content")

    tracks = scan_directory(tmp_path / "Music")

    assert len(tracks) == 1
    assert tracks[0].filename == "song.flac"


def test_scan_directory_ignores_unsupported_files(tmp_path):
    music_dir = tmp_path / "Music"
    music_dir.mkdir()

    (music_dir / "song.mp3").write_bytes(b"audio")
    (music_dir / "cover.jpg").write_bytes(b"image")
    (music_dir / "notes.txt").write_text("notes")

    tracks = scan_directory(music_dir)

    assert len(tracks) == 1
    assert tracks[0].extension == ".mp3"


def test_scan_directory_is_case_insensitive(tmp_path):
    music_dir = tmp_path / "Music"
    music_dir.mkdir()

    song = music_dir / "song.MP3"
    song.write_bytes(b"audio")

    tracks = scan_directory(music_dir)

    assert len(tracks) == 1
    assert tracks[0].extension == ".mp3"


def test_scan_directory_raises_for_missing_directory(tmp_path):
    missing_dir = tmp_path / "does-not-exist"

    with pytest.raises(FileNotFoundError):
        scan_directory(missing_dir)


def test_scan_directory_raises_for_file(tmp_path):
    file_path = tmp_path / "song.mp3"
    file_path.write_bytes(b"audio")

    with pytest.raises(NotADirectoryError):
        scan_directory(file_path)


def test_count_extensions(tmp_path):
    music_dir = tmp_path / "Music"
    music_dir.mkdir()

    (music_dir / "song1.mp3").write_bytes(b"audio")
    (music_dir / "song2.mp3").write_bytes(b"audio")
    (music_dir / "song3.flac").write_bytes(b"audio")
    (music_dir / "song4.m4a").write_bytes(b"audio")

    tracks = scan_directory(music_dir)

    counts = count_extensions(tracks)

    assert counts == {
        ".mp3": 2,
        ".flac": 1,
        ".m4a": 1,
    }

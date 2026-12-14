import pytest

from music_manager.scanner import scan_directory, scan_file, scan_path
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


def test_scan_file_valid(tmp_path):
    song = tmp_path / "single_song.flac"
    song.write_bytes(b"flac data")

    track = scan_file(song)
    assert track.filename == "single_song.flac"
    assert track.extension == ".flac"
    assert track.size == len(b"flac data")
    assert track.path == song


def test_scan_file_missing_raises(tmp_path):
    missing = tmp_path / "ghost.mp3"
    with pytest.raises(FileNotFoundError):
        scan_file(missing)


def test_scan_file_directory_raises(tmp_path):
    music_dir = tmp_path / "MusicFolder"
    music_dir.mkdir()
    with pytest.raises(ValueError, match="Not a file"):
        scan_file(music_dir)


def test_scan_file_unsupported_format_raises(tmp_path):
    text_file = tmp_path / "lyrics.txt"
    text_file.write_text("la la la")
    with pytest.raises(ValueError, match="Unsupported audio format"):
        scan_file(text_file)


def test_scan_path_with_single_file(tmp_path):
    song = tmp_path / "track.m4a"
    song.write_bytes(b"m4a data")

    tracks = scan_path(song)
    assert len(tracks) == 1
    assert tracks[0].filename == "track.m4a"
    assert tracks[0].extension == ".m4a"


def test_scan_path_with_directory(tmp_path):
    music_dir = tmp_path / "Album"
    music_dir.mkdir()
    (music_dir / "01.mp3").write_bytes(b"1")
    (music_dir / "02.mp3").write_bytes(b"2")

    tracks = scan_path(music_dir)
    assert len(tracks) == 2
    assert tracks[0].filename == "01.mp3"
    assert tracks[1].filename == "02.mp3"


def test_scan_path_missing_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        scan_path(tmp_path / "nonexistent")


def test_scan_path_unsupported_file_raises(tmp_path):
    image = tmp_path / "cover.png"
    image.write_bytes(b"png")
    with pytest.raises(ValueError, match="Unsupported audio format"):
        scan_path(image)

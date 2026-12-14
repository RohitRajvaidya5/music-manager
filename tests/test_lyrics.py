import shutil
from pathlib import Path
from unittest.mock import MagicMock, patch

from mutagen.flac import FLAC
from typer.testing import CliRunner

from music_manager.main import app
from music_manager.metadata.enricher import enrich_tracks
from music_manager.metadata.lrclib import LrcLibProvider
from music_manager.metadata.reader import read_lyrics
from music_manager.metadata.writer import write_lyrics
from music_manager.models.lyrics import Lyrics
from music_manager.models.metadata import TrackMetadata
from music_manager.models.metadata_query import MetadataQuery
from music_manager.models.track import Track, TrackFile

runner = CliRunner()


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
    raise FileNotFoundError("No sample MP3 found")


def test_lyrics_model():
    synced_lrc = "[00:10.00] Line one\n[00:20.00] Line two"
    lyr = Lyrics(synced=synced_lrc, plain="Line one\nLine two")

    assert lyr.is_synced is True
    assert lyr.text == synced_lrc

    plain_lyr = Lyrics(plain="Plain text only")
    assert plain_lyr.is_synced is False
    assert plain_lyr.text == "Plain text only"


def test_lrclib_provider_parses_synced_and_plain(monkeypatch):
    data = {
        "id": 1,
        "trackName": "Song",
        "artistName": "Artist",
        "syncedLyrics": "[00:05.00] First line\n[00:10.00] Second line",
        "plainLyrics": "First line\nSecond line",
        "instrumental": False,
    }

    class FakeResponse:
        status_code = 200

        def json(self):
            return data

    monkeypatch.setattr(
        "music_manager.metadata.lrclib.httpx.get",
        lambda *args, **kwargs: FakeResponse(),
    )

    provider = LrcLibProvider()
    query = MetadataQuery(title="Song", artist="Artist")

    result = provider.lookup(query)
    assert result is not None
    assert result.is_synced is True
    assert "[00:05.00]" in result.synced
    assert result.plain == "First line\nSecond line"


def test_write_and_read_lyrics_mp3(tmp_path):
    source = get_sample_mp3()
    test_file = tmp_path / "song.mp3"
    shutil.copy2(source, test_file)

    lrc_text = "[00:05.00] Synced line 1\n[00:10.00] Synced line 2"
    lyrics = Lyrics(synced=lrc_text)

    success = write_lyrics(test_file, lyrics, save_lrc_file=True)
    assert success is True

    # 1. Read back embedded ID3 USLT
    read_back = read_lyrics(test_file)
    assert read_back is not None
    assert read_back.is_synced is True
    assert "[00:05.00] Synced line 1" in read_back.text

    # 2. Verify companion .lrc file was written
    lrc_file = tmp_path / "song.lrc"
    assert lrc_file.exists()
    assert "[00:05.00] Synced line 1" in lrc_file.read_text(encoding="utf-8")


def test_write_and_read_lyrics_flac(tmp_path):
    source = Path("test_music/sample1.flac")
    test_file = tmp_path / "sample.flac"
    shutil.copy2(source, test_file)

    plain_text = "Verse 1\nLine 1\nLine 2"
    lyrics = Lyrics(plain=plain_text)

    success = write_lyrics(test_file, lyrics)
    assert success is True

    audio = FLAC(test_file)
    assert "LYRICS" in audio
    assert audio["LYRICS"][0] == plain_text

    read_back = read_lyrics(test_file)
    assert read_back is not None
    assert read_back.text == plain_text
    assert read_back.is_synced is False


def test_enrich_tracks_with_lyrics():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(
        file=track_file,
        metadata=TrackMetadata(title="Song", artist="Artist"),
    )

    mb = MagicMock()
    mb.lookup_result.return_value = None

    lrclib = MagicMock()
    synced_content = "[00:01.00] Synced line"
    lrclib.lookup.return_value = Lyrics(synced=synced_content)

    enriched = enrich_tracks(track, mb, lyrics_provider=lrclib)

    assert enriched.lyrics is not None
    assert enriched.lyrics.synced == synced_content
    assert enriched.lyrics.is_synced is True


def test_cli_lyrics_command_dry_run():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(
        file=track_file,
        metadata=TrackMetadata(title="Song"),
    )
    lyrics = Lyrics(synced="[00:01.00] Test")

    with (
        patch("music_manager.main.scan_directory", return_value=[track_file]),
        patch("music_manager.main.build_tracks", return_value=[track]),
        patch(
            "music_manager.metadata.lrclib.LrcLibProvider.lookup",
            return_value=lyrics,
        ),
        patch("music_manager.main.write_lyrics") as mock_write,
    ):
        result = runner.invoke(app, ["lyrics", "test_music", "--dry-run"])

    assert result.exit_code == 0
    assert "Lyrics found: Synced (LRC)" in result.stdout
    assert "Dry run: no changes written." in result.stdout
    mock_write.assert_not_called()


def test_cli_lyrics_command_yes():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(
        file=track_file,
        metadata=TrackMetadata(title="Song"),
    )
    lyrics = Lyrics(synced="[00:01.00] Test")

    with (
        patch("music_manager.main.scan_directory", return_value=[track_file]),
        patch("music_manager.main.build_tracks", return_value=[track]),
        patch(
            "music_manager.metadata.lrclib.LrcLibProvider.lookup",
            return_value=lyrics,
        ),
        patch("music_manager.main.write_lyrics", return_value=True) as mock_write,
    ):
        result = runner.invoke(app, ["lyrics", "test_music", "--yes", "--save-lrc"])

    assert result.exit_code == 0
    assert "Lyrics found: Synced (LRC)" in result.stdout
    assert "Updated lyrics successfully." in result.stdout
    mock_write.assert_called_once_with(track_file.path, lyrics, save_lrc_file=True)

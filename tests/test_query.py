from pathlib import Path

from music_manager.metadata.query import build_metadata_query
from music_manager.models.metadata import TrackMetadata
from music_manager.models.track import Track, TrackFile


def test_build_metadata_query():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(
        file=track_file,
        metadata=TrackMetadata(
            title="Test Song",
            artist="Test Artist",
            album="Test Album",
        ),
    )

    result = build_metadata_query(track)

    assert result.title == "Test Song"
    assert result.artist == "Test Artist"
    assert result.album == "Test Album"


def test_build_metadata_query_without_metadata():
    track_file = TrackFile(
        path=Path("song.mp3"),
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(file=track_file)

    result = build_metadata_query(track)

    assert result.title is None
    assert result.artist is None
    assert result.album is None


def test_parse_track_filename():
    from music_manager.metadata.query import parse_track_filename

    name1 = "Engelbert Humperdinck - A Man Without Love.mp3"
    title, artist = parse_track_filename(name1)
    assert title == "A Man Without Love"
    assert artist == "Engelbert Humperdinck"

    name2 = "01 - Queen - Bohemian Rhapsody (Official Video).flac"
    title, artist = parse_track_filename(name2)
    assert title == "Bohemian Rhapsody"
    assert artist == "Queen"

    title, artist = parse_track_filename("A Man Without Love(MP3_320K).mp3")
    assert title == "A Man Without Love"
    assert artist is None

    title, artist = parse_track_filename("Coldplay_-_Yellow.mp3")
    assert title == "Yellow"
    assert artist == "Coldplay"


def test_build_metadata_query_with_fallback_filename():
    track_file = TrackFile(
        path=Path("Queen - Bohemian Rhapsody.mp3"),
        filename="Queen - Bohemian Rhapsody.mp3",
        extension=".mp3",
        size=1000,
    )

    track = Track(file=track_file, metadata=None)
    result = build_metadata_query(track, fallback_filename=True)

    assert result.title == "Bohemian Rhapsody"
    assert result.artist == "Queen"

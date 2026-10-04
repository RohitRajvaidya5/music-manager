import shutil
from pathlib import Path

from mutagen.id3 import ID3

from music_manager.metadata.writer import write_metadata
from music_manager.models.metadata import TrackMetadata


def test_write_mp3_metadata(tmp_path):
    source = Path(r"test_music\A Man Without Love(MP3_320K).mp3")
    test_file = tmp_path / "test.mp3"

    shutil.copy2(source, test_file)

    metadata = TrackMetadata(
        title="Test Song",
        artist="Test Artist",
        album="Test Album",
        genre="Pop",
        year=2026,
        track_number=5,
    )

    write_metadata(test_file, metadata)

    tags = ID3(test_file)

    assert str(tags["TIT2"]) == "Test Song"
    assert str(tags["TPE1"]) == "Test Artist"
    assert str(tags["TALB"]) == "Test Album"
    assert str(tags["TCON"]) == "Pop"
    assert str(tags["TDRC"]) == "2026"
    assert str(tags["TRCK"]) == "5"

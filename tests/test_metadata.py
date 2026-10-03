from music_manager.metadata.reader import (
    _get_tag,
    _get_track_number,
    _get_year,
    read_metadata,
)
from music_manager.models.metadata import TrackMetadata


def test_get_tag_removes_bom():
    tags = {"TIT2": "\ufeffA Man Without Love"}

    result = _get_tag(tags, "TIT2")

    assert result == "A Man Without Love"


def test_get_year():
    tags = {"TDRC": "2024"}

    assert _get_year(tags, "TDRC") == 2024


def test_get_track_number():
    tags = {"TRCK": "3/12"}

    assert _get_track_number(tags, "TRCK") == 3


def test_get_year_returns_none_when_missing():
    assert _get_year({}, "TDRC") is None


def test_get_track_number_returns_none_when_missing():
    assert _get_track_number({}, "TRCK") is None


def test_read_metadata_handles_corrupt_file(tmp_path):
    audio_file = tmp_path / "corrupt.mp3"
    audio_file.write_bytes(b"this is not a real mp3")

    metadata = read_metadata(audio_file)

    assert metadata == TrackMetadata()

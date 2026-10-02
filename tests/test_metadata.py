import pytest

from music_manager.metadata.reader import read_metadata


def test_read_metadata_not_implemented(tmp_path):
    audio_file = tmp_path / "song.mp3"
    audio_file.write_bytes(b"fake audio")

    with pytest.raises(NotImplementedError):
        read_metadata(audio_file)

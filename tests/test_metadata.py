from music_manager.metadata.reader import _get_tag


def test_get_tag_removes_bom():
    tags = {"TIT2": "\ufeffA Man Without Love"}

    result = _get_tag(tags, "TIT2")

    assert result == "A Man Without Love"

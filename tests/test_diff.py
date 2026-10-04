from music_manager.metadata.diff import compare_metadata
from music_manager.models.metadata import TrackMetadata


def test_compare_metadata_returns_changed_fields():
    current = TrackMetadata(
        title="A Man Without Love",
        artist="Engelbert Humperdinck",
        album=None,
    )

    enriched = TrackMetadata(
        title="A Man Without Love",
        artist="Engelbert Humperdinck",
        album="Engelbert Humperdinck: 50",
    )

    changes = compare_metadata(current, enriched)

    assert len(changes) == 1
    assert changes[0].field == "album"
    assert changes[0].old_value is None
    assert changes[0].new_value == "Engelbert Humperdinck: 50"


def test_compare_metadata_returns_no_changes_when_equal():
    metadata = TrackMetadata(
        title="Test Song",
        artist="Test Artist",
        album="Test Album",
    )

    changes = compare_metadata(metadata, metadata)

    assert changes == []

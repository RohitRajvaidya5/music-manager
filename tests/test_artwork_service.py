import shutil
from pathlib import Path
from typing import cast
from unittest.mock import MagicMock

from mutagen.id3 import APIC, ID3

from music_manager.metadata.artwork_service import (
    CoverArtArchiveProvider,
    apply_artwork_to_file,
    fetch_and_apply_artwork,
    fetch_artwork_for_track,
    find_artwork,
)
from music_manager.models.artwork import AlbumArtwork
from music_manager.models.metadata import TrackMetadata
from music_manager.models.musicbrainz import MusicBrainzResult
from music_manager.models.track import Track, TrackFile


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


class FakeArtworkProvider:
    def lookup(self, release_id: str):
        return AlbumArtwork(
            url="https://example.com/cover.jpg",
            mime_type="image/jpeg",
        )


def test_find_artwork_uses_release_id():
    result = MusicBrainzResult(
        metadata=TrackMetadata(
            title="Test Song",
            artist="Test Artist",
        ),
        release_id="release-123",
    )

    artwork = find_artwork(
        result,
        cast(CoverArtArchiveProvider, FakeArtworkProvider()),
    )

    assert artwork is not None
    assert artwork.url == "https://example.com/cover.jpg"


def test_find_artwork_returns_none_without_release_id():
    result = MusicBrainzResult(
        metadata=TrackMetadata(
            title="Test Song",
            artist="Test Artist",
        ),
        release_id=None,
    )

    artwork = find_artwork(
        result,
        cast(CoverArtArchiveProvider, FakeArtworkProvider()),
    )

    assert artwork is None


def test_find_artwork_falls_back_to_release_ids():
    class MultiReleaseFakeProvider:
        def lookup(self, release_id: str):
            if release_id == "rel-fail":
                return None
            if release_id == "rel-success":
                return AlbumArtwork(
                    url="https://example.com/fallback.jpg",
                    mime_type="image/jpeg",
                )
            return None

    result = MusicBrainzResult(
        metadata=TrackMetadata(title="Song"),
        release_id="rel-fail",
        release_ids=("rel-fail", "rel-success"),
    )

    artwork = find_artwork(
        result,
        cast(CoverArtArchiveProvider, MultiReleaseFakeProvider()),
    )

    assert artwork is not None
    assert artwork.url == "https://example.com/fallback.jpg"


def test_fetch_artwork_for_track():
    track = Track(
        file=TrackFile(
            path=Path("song.mp3"),
            filename="song.mp3",
            extension=".mp3",
            size=100,
        ),
        metadata=TrackMetadata(title="Song", artist="Artist"),
    )

    mb = MagicMock()
    mb.lookup_result.return_value = MusicBrainzResult(
        metadata=TrackMetadata(title="Song", artist="Artist"),
        release_id="rel-xyz",
    )

    caa = MagicMock()
    caa.lookup.return_value = AlbumArtwork(
        url="https://example.com/front.jpg",
        mime_type="image/jpeg",
    )

    art = fetch_artwork_for_track(track, mb_provider=mb, caa_provider=caa)
    assert art is not None
    assert art.url == "https://example.com/front.jpg"


def test_fetch_artwork_for_track_returns_none_without_title():
    track = Track(
        file=TrackFile(
            path=Path("song.mp3"),
            filename="song.mp3",
            extension=".mp3",
            size=100,
        ),
        metadata=TrackMetadata(title=None),
    )

    art = fetch_artwork_for_track(track)
    assert art is None


def test_apply_artwork_to_file(tmp_path):
    dest = tmp_path / "song.mp3"
    shutil.copy2(SAMPLE_MP3, dest)

    fake_bytes = b"my-artwork-test-bytes"
    art = AlbumArtwork(
        url="https://example.com/art.jpg",
        mime_type="image/jpeg",
        data=fake_bytes,
    )

    success = apply_artwork_to_file(dest, art)
    assert success is True

    tags = ID3(dest)
    apic_frames = [tag for tag in tags.values() if isinstance(tag, APIC)]
    assert len(apic_frames) == 1
    assert apic_frames[0].data == fake_bytes


def test_fetch_and_apply_artwork(tmp_path):
    dest = tmp_path / "song.mp3"
    shutil.copy2(SAMPLE_MP3, dest)

    # Strip existing artwork
    tags = ID3(dest)
    tags.delall("APIC")
    tags.save()

    fake_bytes = b"api-fetched-artwork-bytes"
    mock_art = AlbumArtwork(
        url="https://example.com/cover.jpg",
        mime_type="image/jpeg",
        data=fake_bytes,
    )

    mb = MagicMock()
    mb.lookup_result.return_value = MusicBrainzResult(
        metadata=TrackMetadata(title="A Man Without Love"),
        release_id="rel-1",
    )
    caa = MagicMock()
    caa.lookup.return_value = mock_art

    applied = fetch_and_apply_artwork(
        dest,
        force=False,
        mb_provider=mb,
        caa_provider=caa,
    )

    assert applied is not None
    assert applied.data == fake_bytes

    tags_after = ID3(dest)
    apic_frames = [tag for tag in tags_after.values() if isinstance(tag, APIC)]
    assert len(apic_frames) == 1
    assert apic_frames[0].data == fake_bytes

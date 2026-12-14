import shutil
from pathlib import Path

from mutagen.id3 import APIC, ID3
from typer.testing import CliRunner

from music_manager.main import app
from music_manager.metadata.cover_art_archive import CoverArtArchiveProvider
from music_manager.metadata.musicbrainz import MusicBrainzProvider
from music_manager.metadata.reader import read_artwork, read_metadata
from music_manager.metadata.service import apply_metadata_changes, enrich_tracks
from music_manager.scanner.scanner import build_tracks, scan_directory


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
runner = CliRunner()


def prepare_track_with_missing_metadata(dest_path: Path) -> None:
    """Copy sample mp3 and remove album, year, track_number, and artwork."""
    shutil.copy2(SAMPLE_MP3, dest_path)
    tags = ID3(dest_path)
    tags.delall("TALB")
    tags.delall("TDRC")
    tags.delall("TRCK")
    tags.delall("APIC")
    tags.save()


def test_complete_enrichment_workflow(tmp_path, monkeypatch):
    """Integration test: scan -> enrich (meta+art) -> diff -> write -> verify."""

    music_dir = tmp_path / "music"
    music_dir.mkdir()
    track_path = music_dir / "test_song.mp3"
    prepare_track_with_missing_metadata(track_path)

    # 1. Mock MusicBrainz response
    mb_response = {
        "recordings": [
            {
                "title": "A Man Without Love",
                "artist-credit": [{"name": "Engelbert Humperdinck"}],
                "first-release-date": "1968-04-19",
                "releases": [
                    {
                        "id": "release-uuid-9999",
                        "title": "A Man Without Love (Album)",
                        "media": [{"track": [{"number": "1"}]}],
                    }
                ],
            }
        ]
    }

    # 2. Mock Cover Art Archive response & image download
    caa_response = {
        "images": [
            {
                "front": True,
                "image": "https://coverartarchive.org/release/release-uuid-9999/front.jpg",
                "thumbnails": {
                    "large": "https://coverartarchive.org/release/release-uuid-9999/front-large.jpg",
                },
            }
        ]
    }
    fake_image_bytes = b"sample-jpeg-image-bytes-54321"

    def fake_httpx_get(url, *args, **kwargs):
        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                if "musicbrainz.org" in str(url):
                    return mb_response
                if "coverartarchive.org/release" in str(url):
                    return caa_response
                return {}

            @property
            def content(self):
                return fake_image_bytes

        return FakeResponse()

    monkeypatch.setattr("music_manager.metadata.musicbrainz.httpx.get", fake_httpx_get)
    monkeypatch.setattr(
        "music_manager.metadata.cover_art_archive.httpx.get", fake_httpx_get
    )
    monkeypatch.setattr("music_manager.metadata.writer.httpx.get", fake_httpx_get)

    # Step 1: Scan directory
    track_files = scan_directory(music_dir)
    assert len(track_files) == 1

    # Step 2: Build tracks and verify missing fields
    tracks = build_tracks(track_files)
    assert len(tracks) == 1
    assert tracks[0].file.filename == "test_song.mp3"
    assert tracks[0].metadata.title == "A Man Without Love"
    assert tracks[0].metadata.artist == "Engelbert Humperdinck"
    assert tracks[0].metadata.album is None
    assert tracks[0].artwork is None

    # Step 3: Run enrichment with both providers
    mb_provider = MusicBrainzProvider()
    caa_provider = CoverArtArchiveProvider()
    items, result = enrich_tracks(tracks, mb_provider, artwork_provider=caa_provider)

    assert result.files_scanned == 1
    assert result.files_with_changes == 1
    assert len(items) == 1
    item = items[0]

    # Step 4: Verify differences detected (including artwork)
    assert item.enriched.metadata is not None
    assert item.enriched.metadata.album == "A Man Without Love (Album)"
    assert item.enriched.metadata.year == 1968
    assert item.artwork is not None
    assert (
        item.artwork.url
        == "https://coverartarchive.org/release/release-uuid-9999/front-large.jpg"
    )
    assert "album" in item.changes
    assert "artwork" in item.changes

    # Step 5: Apply metadata changes to file
    apply_metadata_changes(item)

    # Step 6: Verify written audio file on disk
    updated_meta = read_metadata(track_path)
    assert updated_meta.album == "A Man Without Love (Album)"
    assert updated_meta.year == 1968

    updated_art = read_artwork(track_path)
    assert updated_art is not None
    assert updated_art.data == fake_image_bytes

    tags = ID3(track_path)
    apic_frames = [tag for tag in tags.values() if isinstance(tag, APIC)]
    assert len(apic_frames) == 1
    assert apic_frames[0].data == fake_image_bytes


def test_artwork_workflow_missing_and_error_handling(tmp_path, monkeypatch):
    """Integration test: artwork workflow handles missing art and errors."""

    music_dir = tmp_path / "music"
    music_dir.mkdir()
    track_path = music_dir / "song_no_art.mp3"
    prepare_track_with_missing_metadata(track_path)

    mb_response = {
        "recordings": [
            {
                "title": "A Man Without Love",
                "artist-credit": [{"name": "Engelbert Humperdinck"}],
                "releases": [
                    {
                        "id": "release-no-art",
                        "title": "Album Without Artwork",
                    }
                ],
            }
        ]
    }

    # Cover Art Archive returns empty images
    caa_empty_response = {"images": []}

    def fake_httpx_get(url, *args, **kwargs):
        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                if "musicbrainz.org" in str(url):
                    return mb_response
                return caa_empty_response

            @property
            def content(self):
                return b""

        return FakeResponse()

    monkeypatch.setattr("music_manager.metadata.musicbrainz.httpx.get", fake_httpx_get)
    monkeypatch.setattr(
        "music_manager.metadata.cover_art_archive.httpx.get", fake_httpx_get
    )

    tracks = build_tracks(scan_directory(music_dir))
    items, result = enrich_tracks(
        tracks,
        MusicBrainzProvider(),
        artwork_provider=CoverArtArchiveProvider(),
    )

    assert len(items) == 1
    assert items[0].artwork is None
    assert "artwork" not in items[0].changes
    assert "album" in items[0].changes


def test_real_file_end_to_end_cli_dry_run(tmp_path, monkeypatch):
    """End-to-end test: CLI enrich --dry-run on real MP3 does not modify file."""

    music_dir = tmp_path / "music"
    music_dir.mkdir()
    track_path = music_dir / "real_song.mp3"
    prepare_track_with_missing_metadata(track_path)

    mb_response = {
        "recordings": [
            {
                "title": "A Man Without Love",
                "artist-credit": [{"name": "Engelbert Humperdinck"}],
                "releases": [
                    {
                        "id": "release-uuid-123",
                        "title": "New Album Title",
                    }
                ],
            }
        ]
    }

    def fake_get(*args, **kwargs):
        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return mb_response

        return FakeResponse()

    monkeypatch.setattr("music_manager.metadata.musicbrainz.httpx.get", fake_get)
    monkeypatch.setattr("music_manager.metadata.cover_art_archive.httpx.get", fake_get)

    result = runner.invoke(app, ["enrich", str(music_dir), "--dry-run"])

    assert result.exit_code == 0
    assert "Changes:" in result.stdout
    assert "Dry run: no changes written." in result.stdout

    # File on disk remains unmodified
    tags = ID3(track_path)
    assert "TALB" not in tags


def test_real_file_end_to_end_cli_yes(tmp_path, monkeypatch):
    """End-to-end test: CLI enrich --yes modifies real MP3 file on disk."""

    music_dir = tmp_path / "music"
    music_dir.mkdir()
    track_path = music_dir / "real_song.mp3"
    prepare_track_with_missing_metadata(track_path)

    mb_response = {
        "recordings": [
            {
                "title": "A Man Without Love",
                "artist-credit": [{"name": "Engelbert Humperdinck"}],
                "first-release-date": "1968-05-01",
                "releases": [
                    {
                        "id": "rel-real-test",
                        "title": "E2E Verified Album",
                        "media": [{"track": [{"number": "7"}]}],
                    }
                ],
            }
        ]
    }
    caa_response = {
        "images": [
            {
                "front": True,
                "image": "https://coverartarchive.org/release/rel-real-test/front.jpg",
                "thumbnails": {
                    "large": "https://coverartarchive.org/release/rel-real-test/front-large.jpg"
                },
            }
        ]
    }
    fake_cover_data = b"e2e-verified-artwork-binary-data"

    def fake_get(url, *args, **kwargs):
        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                if "musicbrainz.org" in str(url):
                    return mb_response
                return caa_response

            @property
            def content(self):
                return fake_cover_data

        return FakeResponse()

    monkeypatch.setattr("music_manager.metadata.musicbrainz.httpx.get", fake_get)
    monkeypatch.setattr("music_manager.metadata.cover_art_archive.httpx.get", fake_get)
    monkeypatch.setattr("music_manager.metadata.writer.httpx.get", fake_get)

    result = runner.invoke(app, ["enrich", str(music_dir), "--yes"])

    assert result.exit_code == 0
    assert "Enrichment complete." in result.stdout
    assert "Files scanned:       1" in result.stdout
    assert "Files with changes:  1" in result.stdout
    assert "Files updated:       1" in result.stdout
    assert "Files skipped:       0" in result.stdout

    # Verify real file metadata on disk
    tags = ID3(track_path)
    assert str(tags["TALB"]) == "E2E Verified Album"
    assert str(tags["TDRC"]) == "1968"
    assert str(tags["TRCK"]) == "7"

    # Verify real file artwork on disk
    apic_frames = [tag for tag in tags.values() if isinstance(tag, APIC)]
    assert len(apic_frames) == 1
    assert apic_frames[0].data == fake_cover_data


def test_real_file_end_to_end_single_file_cli(tmp_path, monkeypatch):
    """End-to-end test: CLI enrich --yes modifies a single audio file on disk."""

    track_path = tmp_path / "single_test_song.mp3"
    prepare_track_with_missing_metadata(track_path)

    mb_response = {
        "recordings": [
            {
                "title": "A Man Without Love",
                "artist-credit": [{"name": "Engelbert Humperdinck"}],
                "first-release-date": "1968-05-01",
                "releases": [
                    {
                        "id": "rel-single-file-test",
                        "title": "Single File Album",
                        "media": [{"track": [{"number": "3"}]}],
                    }
                ],
            }
        ]
    }
    caa_response = {
        "images": [
            {
                "front": True,
                "image": "https://coverartarchive.org/release/rel-single-file-test/front.jpg",
                "thumbnails": {
                    "large": "https://coverartarchive.org/release/rel-single-file-test/front-large.jpg"
                },
            }
        ]
    }
    fake_cover_data = b"single-file-artwork-data-1234"

    def fake_get(url, *args, **kwargs):
        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                if "musicbrainz.org" in str(url):
                    return mb_response
                return caa_response

            @property
            def content(self):
                return fake_cover_data

        return FakeResponse()

    monkeypatch.setattr("music_manager.metadata.musicbrainz.httpx.get", fake_get)
    monkeypatch.setattr("music_manager.metadata.cover_art_archive.httpx.get", fake_get)
    monkeypatch.setattr("music_manager.metadata.writer.httpx.get", fake_get)

    # Pass the single file path directly instead of a directory
    result = runner.invoke(app, ["enrich", str(track_path), "--yes"])

    assert result.exit_code == 0
    assert "Enrichment complete." in result.stdout
    assert "Files scanned:       1" in result.stdout
    assert "Files with changes:  1" in result.stdout
    assert "Files updated:       1" in result.stdout

    # Verify metadata and artwork written directly to the single file
    tags = ID3(track_path)
    assert str(tags["TALB"]) == "Single File Album"
    assert str(tags["TDRC"]) == "1968"
    assert str(tags["TRCK"]) == "3"

    apic_frames = [tag for tag in tags.values() if isinstance(tag, APIC)]
    assert len(apic_frames) == 1
    assert apic_frames[0].data == fake_cover_data

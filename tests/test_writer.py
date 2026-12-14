import shutil
from pathlib import Path

import httpx
from mutagen.id3 import APIC, ID3

from music_manager.metadata.reader import read_artwork
from music_manager.metadata.writer import write_metadata
from music_manager.models.artwork import AlbumArtwork
from music_manager.models.metadata import TrackMetadata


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


def test_write_mp3_metadata(tmp_path):
    source = get_sample_mp3()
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


def test_write_mp3_metadata_with_artwork(tmp_path):
    source = get_sample_mp3()
    test_file = tmp_path / "test.mp3"

    shutil.copy2(source, test_file)

    metadata = TrackMetadata(title="Test Song With Art")
    fake_img = b"fake-jpg-binary-data-12345"
    artwork = AlbumArtwork(
        url="https://example.com/cover.jpg",
        mime_type="image/jpeg",
        data=fake_img,
    )

    write_metadata(test_file, metadata, artwork=artwork)

    tags = ID3(test_file)
    apic_tags = [tag for tag in tags.values() if isinstance(tag, APIC)]
    assert len(apic_tags) > 0
    assert apic_tags[0].data == fake_img
    assert apic_tags[0].mime == "image/jpeg"

    # Also test read_artwork
    read_art = read_artwork(test_file)
    assert read_art is not None
    assert read_art.data == fake_img


def test_write_mp3_metadata_downloads_artwork_from_url(tmp_path, monkeypatch):
    source = get_sample_mp3()
    test_file = tmp_path / "test.mp3"

    shutil.copy2(source, test_file)

    downloaded_bytes = b"downloaded-cover-art"

    class FakeResponse:
        def raise_for_status(self):
            pass

        @property
        def content(self):
            return downloaded_bytes

    monkeypatch.setattr(
        "music_manager.metadata.writer.httpx.get",
        lambda *args, **kwargs: FakeResponse(),
    )

    metadata = TrackMetadata(title="Test Song URL Art")
    artwork = AlbumArtwork(
        url="https://example.com/cover.jpg",
        mime_type="image/jpeg",
    )

    write_metadata(test_file, metadata, artwork=artwork)

    tags = ID3(test_file)
    apic_tags = [tag for tag in tags.values() if isinstance(tag, APIC)]
    assert len(apic_tags) > 0
    assert apic_tags[0].data == downloaded_bytes


def test_write_mp3_metadata_download_failure_does_not_break_write(
    tmp_path, monkeypatch
):
    source = get_sample_mp3()
    test_file = tmp_path / "test.mp3"

    shutil.copy2(source, test_file)

    def fake_get(*args, **kwargs):
        raise httpx.ConnectError("Network offline")

    monkeypatch.setattr(
        "music_manager.metadata.writer.httpx.get",
        fake_get,
    )

    metadata = TrackMetadata(title="Song Safe Write")
    artwork = AlbumArtwork(
        url="https://example.com/missing.jpg",
        mime_type="image/jpeg",
    )

    # Should not raise exception
    write_metadata(test_file, metadata, artwork=artwork)

    tags = ID3(test_file)
    assert str(tags["TIT2"]) == "Song Safe Write"


def test_write_flac_metadata(tmp_path):
    from mutagen.flac import FLAC

    source = Path(r"test_music\sample1.flac")
    test_file = tmp_path / "test.flac"

    shutil.copy2(source, test_file)

    metadata = TrackMetadata(
        title="Flac Title",
        artist="Flac Artist",
        album="Flac Album",
        genre="Jazz",
        year=2024,
        track_number=2,
    )

    write_metadata(test_file, metadata)

    audio = FLAC(test_file)
    assert audio["TITLE"][0] == "Flac Title"
    assert audio["ARTIST"][0] == "Flac Artist"
    assert audio["ALBUM"][0] == "Flac Album"
    assert audio["GENRE"][0] == "Jazz"
    assert audio["DATE"][0] == "2024"
    assert audio["TRACKNUMBER"][0] == "2"


def test_write_flac_metadata_with_artwork(tmp_path):
    from mutagen.flac import FLAC

    source = Path(r"test_music\sample1.flac")
    test_file = tmp_path / "test.flac"

    shutil.copy2(source, test_file)

    fake_art = b"fake-flac-picture-binary"
    artwork = AlbumArtwork(
        url="https://example.com/cover.jpg",
        mime_type="image/jpeg",
        data=fake_art,
    )

    metadata = TrackMetadata(title="Flac With Art")
    write_metadata(test_file, metadata, artwork=artwork)

    audio = FLAC(test_file)
    assert len(audio.pictures) == 1
    assert audio.pictures[0].data == fake_art

    read_art = read_artwork(test_file)
    assert read_art is not None
    assert read_art.data == fake_art


def test_write_unsupported_format(tmp_path):
    import pytest

    unsupported_file = tmp_path / "test.txt"
    unsupported_file.write_bytes(b"not an audio format")

    with pytest.raises(ValueError, match="Unsupported audio format"):
        write_metadata(unsupported_file, TrackMetadata(title="Test"))


def test_write_artwork_standalone(tmp_path):
    from music_manager.metadata.writer import write_artwork

    source = get_sample_mp3()
    test_file = tmp_path / "test.mp3"
    shutil.copy2(source, test_file)

    fake_bytes = b"standalone-artwork-bytes"
    art = AlbumArtwork(
        url="https://example.com/art.jpg",
        mime_type="image/jpeg",
        data=fake_bytes,
    )

    success = write_artwork(test_file, art)
    assert success is True

    read_art = read_artwork(test_file)
    assert read_art is not None
    assert read_art.data == fake_bytes


def test_load_artwork_data_passes_follow_redirects(monkeypatch):
    from music_manager.metadata.writer import _load_artwork_data

    called_kwargs = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        @property
        def content(self):
            return b"art"

    def fake_get(*args, **kwargs):
        called_kwargs.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(
        "music_manager.metadata.writer.httpx.get",
        fake_get,
    )

    art = AlbumArtwork(url="https://example.com/art.jpg")
    data = _load_artwork_data(art)

    assert data == b"art"
    assert called_kwargs.get("follow_redirects") is True


def test_write_wav_metadata_and_artwork(tmp_path):
    import struct
    import wave

    from music_manager.metadata.reader import read_artwork, read_metadata
    from music_manager.models.artwork import AlbumArtwork

    wav_file = tmp_path / "test_song.wav"
    with wave.open(str(wav_file), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(44100)
        f.writeframes(struct.pack("<h", 0) * 100)

    meta = TrackMetadata(
        title="Main Kya Karoon",
        artist="Nikhil Paul George",
        album="Barfi!",
        year=2012,
        track_number=2,
    )
    art = AlbumArtwork(url="", data=b"test-wav-art-data", mime_type="image/jpeg")

    write_metadata(wav_file, meta, artwork=art)

    read_meta = read_metadata(wav_file)
    assert read_meta.title == "Main Kya Karoon"
    assert read_meta.artist == "Nikhil Paul George"
    assert read_meta.album == "Barfi!"
    assert read_meta.year == 2012
    assert read_meta.track_number == 2

    loaded_art = read_artwork(wav_file)
    assert loaded_art is not None
    assert loaded_art.data == b"test-wav-art-data"


def test_write_wav_lyrics(tmp_path):
    import struct
    import wave

    from music_manager.metadata.reader import read_lyrics
    from music_manager.metadata.writer import write_lyrics
    from music_manager.models.lyrics import Lyrics

    wav_file = tmp_path / "test_lyrics.wav"
    with wave.open(str(wav_file), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(44100)
        f.writeframes(struct.pack("<h", 0) * 100)

    lyrics = Lyrics(synced="[00:01.00]Hello world")
    success = write_lyrics(wav_file, lyrics)
    assert success is True

    read_lyr = read_lyrics(wav_file)
    assert read_lyr is not None
    assert read_lyr.synced == "[00:01.00]Hello world"


def test_read_wav_riff_info(tmp_path):
    import struct
    import wave

    from music_manager.metadata.reader import read_metadata

    wav_file = tmp_path / "test_riff.wav"
    with wave.open(str(wav_file), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(44100)
        f.writeframes(struct.pack("<h", 0) * 10)

    # Append a RIFF LIST INFO chunk manually
    with open(wav_file, "r+b") as f:
        content = f.read()
        inam_data = b"Song Title\x00"
        # Word-align inam chunk
        if len(inam_data) % 2 != 0:
            inam_raw = inam_data + b"\x00"
        else:
            inam_raw = inam_data
        inam_chunk = b"INAM" + struct.pack("<I", len(inam_data)) + inam_raw

        iart_data = b"Song Artist\x00"
        if len(iart_data) % 2 != 0:
            iart_raw = iart_data + b"\x00"
        else:
            iart_raw = iart_data
        iart_chunk = b"IART" + struct.pack("<I", len(iart_data)) + iart_raw

        list_data = b"INFO" + inam_chunk + iart_chunk
        list_chunk = b"LIST" + struct.pack("<I", len(list_data)) + list_data

        new_content = content + list_chunk
        riff_size = len(new_content) - 8
        f.seek(0)
        f.write(new_content[:4] + struct.pack("<I", riff_size) + new_content[8:])

    meta = read_metadata(wav_file)
    assert meta.title == "Song Title"
    assert meta.artist == "Song Artist"

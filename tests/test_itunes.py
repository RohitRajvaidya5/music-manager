from unittest.mock import MagicMock

import httpx

from music_manager.metadata.artwork_service import fetch_artwork_for_track
from music_manager.metadata.enricher import enrich_tracks
from music_manager.metadata.itunes import ITunesProvider
from music_manager.models.artwork import AlbumArtwork
from music_manager.models.metadata import TrackMetadata
from music_manager.models.metadata_query import MetadataQuery
from music_manager.models.musicbrainz import MusicBrainzResult
from music_manager.models.track import Track, TrackFile


def test_itunes_lookup_returns_metadata(monkeypatch):
    response_data = {
        "resultCount": 1,
        "results": [
            {
                "trackName": "Parvati",
                "artistName": "Sadhu Tiwari",
                "collectionName": "Hanuman Ansh",
                "primaryGenreName": "Bollywood",
                "releaseDate": "2026-01-15T08:00:00Z",
                "trackNumber": 3,
                "artworkUrl100": "https://example.com/art/100x100bb.jpg",
            }
        ],
    }

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return response_data

    monkeypatch.setattr(
        "music_manager.metadata.itunes.httpx.get",
        lambda *args, **kwargs: FakeResponse(),
    )

    provider = ITunesProvider()
    query = MetadataQuery(title="Parvati", artist="Sadhu Tiwari")

    meta = provider.lookup(query)
    assert meta is not None
    assert meta.title == "Parvati"
    assert meta.artist == "Sadhu Tiwari"
    assert meta.album == "Hanuman Ansh"
    assert meta.genre == "Bollywood"
    assert meta.year == 2026
    assert meta.track_number == 3


def test_itunes_lookup_artwork_returns_high_res_url(monkeypatch):
    response_data = {
        "resultCount": 1,
        "results": [
            {
                "trackName": "Song",
                "artworkUrl100": "https://is1-ssl.mzstatic.com/image/thumb/Music115/v4/100x100bb.jpg",
            }
        ],
    }

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return response_data

    monkeypatch.setattr(
        "music_manager.metadata.itunes.httpx.get",
        lambda *args, **kwargs: FakeResponse(),
    )

    provider = ITunesProvider()
    query = MetadataQuery(title="Song")

    art = provider.lookup_artwork(query)
    assert art is not None
    assert "1000x1000bb.jpg" in art.url
    assert art.mime_type == "image/jpeg"


def test_itunes_lookup_returns_none_when_no_results(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"resultCount": 0, "results": []}

    monkeypatch.setattr(
        "music_manager.metadata.itunes.httpx.get",
        lambda *args, **kwargs: FakeResponse(),
    )

    provider = ITunesProvider()
    query = MetadataQuery(title="Nonexistent Track 12345")

    assert provider.lookup(query) is None
    assert provider.lookup_artwork(query) is None


def test_itunes_lookup_handles_network_error(monkeypatch):
    def fake_get(*args, **kwargs):
        raise httpx.ConnectError("Network offline")

    monkeypatch.setattr(
        "music_manager.metadata.itunes.httpx.get",
        fake_get,
    )

    provider = ITunesProvider()
    query = MetadataQuery(title="Any Song")

    assert provider.lookup(query) is None
    assert provider.lookup_artwork(query) is None


def test_enrich_track_falls_back_to_itunes_when_primary_missing():
    track_file = TrackFile(
        path="song.mp3",
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(
        file=track_file,
        metadata=TrackMetadata(title="Song", artist="Artist"),
    )

    # Primary provider returns None
    mb = MagicMock()
    mb.lookup_result.return_value = None

    # iTunes fallback provider returns metadata and art
    itunes = MagicMock()
    itunes_meta = TrackMetadata(
        title="Song",
        artist="Artist",
        album="Fallback Album",
        year=2023,
    )
    itunes_art = AlbumArtwork(url="https://example.com/itunes_cover.jpg")
    itunes.lookup_track_and_art.return_value = (itunes_meta, itunes_art)

    enriched = enrich_tracks(track, mb, itunes_provider=itunes)

    assert enriched.metadata.album == "Fallback Album"
    assert enriched.metadata.year == 2023
    assert enriched.artwork is not None
    assert enriched.artwork.url == "https://example.com/itunes_cover.jpg"


def test_fetch_artwork_falls_back_to_itunes_when_caa_missing():
    track_file = TrackFile(
        path="song.mp3",
        filename="song.mp3",
        extension=".mp3",
        size=1000,
    )
    track = Track(
        file=track_file,
        metadata=TrackMetadata(title="Song", artist="Artist"),
    )

    mb = MagicMock()
    mb.lookup_result.return_value = MusicBrainzResult(
        metadata=TrackMetadata(title="Song", artist="Artist"),
        release_id="rel-123",
    )

    # CAA has no art
    caa = MagicMock()
    caa.lookup.return_value = None

    # iTunes has art
    itunes = MagicMock()
    itunes.lookup_artwork.return_value = AlbumArtwork(
        url="https://example.com/itunes_highres.jpg"
    )

    art = fetch_artwork_for_track(
        track,
        mb_provider=mb,
        caa_provider=caa,
        itunes_provider=itunes,
    )

    assert art is not None
    assert art.url == "https://example.com/itunes_highres.jpg"

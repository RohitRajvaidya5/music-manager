import httpx

from music_manager.metadata.musicbrainz import MusicBrainzProvider
from music_manager.models.metadata import TrackMetadata
from music_manager.models.metadata_query import MetadataQuery


def test_musicbrainz_provider_returns_metadata(monkeypatch):
    response_data = {
        "recordings": [
            {
                "title": "A Man Without Love",
                "artist-credit": [
                    {
                        "name": "Engelbert Humperdinck",
                    }
                ],
                "first-release-date": "1968-03-01",
                "releases": [
                    {
                        "title": "A Man Without Love",
                        "media": [
                            {
                                "track": [
                                    {
                                        "number": "1",
                                    }
                                ]
                            }
                        ],
                    }
                ],
            }
        ]
    }

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return response_data

    def fake_get(*args, **kwargs):
        return FakeResponse()

    monkeypatch.setattr(
        "music_manager.metadata.musicbrainz.httpx.get",
        fake_get,
    )

    provider = MusicBrainzProvider()

    query = MetadataQuery(
        title="A Man Without Love",
        artist="Engelbert Humperdinck",
    )

    result = provider.lookup(query)

    assert result == TrackMetadata(
        title="A Man Without Love",
        artist="Engelbert Humperdinck",
        album="A Man Without Love",
        year=1968,
        track_number=1,
    )


def test_musicbrainz_provider_returns_none_when_no_results(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"recordings": []}

    def fake_get(*args, **kwargs):
        return FakeResponse()

    monkeypatch.setattr(
        "music_manager.metadata.musicbrainz.httpx.get",
        fake_get,
    )

    provider = MusicBrainzProvider()

    query = MetadataQuery(
        title="Definitely Not A Real Song",
        artist="Unknown Artist",
    )

    result = provider.lookup(query)

    assert result is None


def test_musicbrainz_provider_handles_network_error(monkeypatch):
    def fake_get(*args, **kwargs):
        raise httpx.ConnectError("Connection failed")

    monkeypatch.setattr(
        "music_manager.metadata.musicbrainz.httpx.get",
        fake_get,
    )

    provider = MusicBrainzProvider()

    query = MetadataQuery(
        title="A Man Without Love",
        artist="Engelbert Humperdinck",
    )

    result = provider.lookup(query)

    assert result is None

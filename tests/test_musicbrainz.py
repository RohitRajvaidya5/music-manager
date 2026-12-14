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


def test_musicbrainz_provider_lookup_result_preserves_release_id(monkeypatch):
    response_data = {
        "recordings": [
            {
                "title": "A Man Without Love",
                "artist-credit": [{"name": "Engelbert Humperdinck"}],
                "first-release-date": "1968-03-01",
                "releases": [
                    {
                        "id": "release-uuid-456",
                        "title": "A Man Without Love",
                        "media": [{"track": [{"number": "1"}]}],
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

    monkeypatch.setattr(
        "music_manager.metadata.musicbrainz.httpx.get",
        lambda *args, **kwargs: FakeResponse(),
    )

    provider = MusicBrainzProvider()
    query = MetadataQuery(
        title="A Man Without Love",
        artist="Engelbert Humperdinck",
    )

    result = provider.lookup_result(query)

    assert result is not None
    assert result.release_id == "release-uuid-456"
    assert result.metadata.title == "A Man Without Love"
    assert result.metadata.artist == "Engelbert Humperdinck"
    assert result.metadata.album == "A Man Without Love"
    assert result.metadata.year == 1968
    assert result.metadata.track_number == 1


def test_musicbrainz_provider_fallback_to_primary_artist(monkeypatch):
    queries_made = []

    class FakeResponse:
        def __init__(self, data):
            self._data = data

        def raise_for_status(self):
            pass

        def json(self):
            return self._data

    def fake_get(url, params=None, **kwargs):
        q = (params or {}).get("query", "")
        queries_made.append(q)
        # First strict query with all artists returns 0
        if 'artist:"Main Artist, Feat Artist"' in q:
            return FakeResponse({"recordings": []})
        # Fallback with primary artist returns recording
        if 'artist:"Main Artist"' in q:
            return FakeResponse(
                {
                    "recordings": [
                        {
                            "title": "Collab Song",
                            "artist-credit": [{"name": "Main Artist"}],
                            "releases": [{"id": "rel-collab"}],
                        }
                    ]
                }
            )
        return FakeResponse({"recordings": []})

    monkeypatch.setattr(
        "music_manager.metadata.musicbrainz.httpx.get",
        fake_get,
    )

    provider = MusicBrainzProvider()
    query = MetadataQuery(
        title="Collab Song",
        artist="Main Artist, Feat Artist",
    )

    result = provider.lookup_result(query)

    assert result is not None
    assert result.release_id == "rel-collab"
    assert result.metadata.title == "Collab Song"
    assert len(queries_made) >= 2

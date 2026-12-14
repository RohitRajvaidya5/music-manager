import httpx

from music_manager.metadata.cover_art_archive import CoverArtArchiveProvider


def test_cover_art_archive_returns_front_cover(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "images": [
                    {
                        "front": True,
                        "image": "https://example.com/cover.jpg",
                        "thumbnails": {
                            "large": "https://example.com/cover-large.jpg",
                        },
                    }
                ]
            }

    def fake_get(*args, **kwargs):
        return FakeResponse()

    monkeypatch.setattr(
        "music_manager.metadata.cover_art_archive.httpx.get",
        fake_get,
    )

    provider = CoverArtArchiveProvider()

    result = provider.lookup("89473fc2-cb94-4492-b2cd-26ecbdf2a332")

    assert result is not None
    assert result.url == "https://example.com/cover-large.jpg"
    assert result.mime_type == "image/jpeg"


def test_cover_art_archive_returns_none_when_no_front_cover(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "images": [
                    {
                        "front": False,
                        "image": "https://example.com/back.jpg",
                    }
                ]
            }

    def fake_get(*args, **kwargs):
        return FakeResponse()

    monkeypatch.setattr(
        "music_manager.metadata.cover_art_archive.httpx.get",
        fake_get,
    )

    provider = CoverArtArchiveProvider()

    result = provider.lookup("release-id")

    assert result is None


def test_cover_art_archive_returns_none_on_http_error(monkeypatch):
    def fake_get(*args, **kwargs):
        raise httpx.HTTPError("Connection failed")

    monkeypatch.setattr(
        "music_manager.metadata.cover_art_archive.httpx.get",
        fake_get,
    )

    provider = CoverArtArchiveProvider()

    result = provider.lookup("release-id")

    assert result is None


def test_cover_art_archive_passes_follow_redirects(monkeypatch):
    called_kwargs = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"images": []}

    def fake_get(*args, **kwargs):
        called_kwargs.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(
        "music_manager.metadata.cover_art_archive.httpx.get",
        fake_get,
    )

    provider = CoverArtArchiveProvider()
    provider.lookup("test-uuid")

    assert called_kwargs.get("follow_redirects") is True


def test_cover_art_archive_lookup_release_group(monkeypatch):
    called_url = []

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "images": [
                    {
                        "front": True,
                        "thumbnails": {"large": "https://example.com/rg.jpg"},
                    }
                ]
            }

    def fake_get(url, *args, **kwargs):
        called_url.append(url)
        return FakeResponse()

    monkeypatch.setattr(
        "music_manager.metadata.cover_art_archive.httpx.get",
        fake_get,
    )

    provider = CoverArtArchiveProvider()
    res = provider.lookup_release_group("rg-123")

    assert res is not None
    assert res.url == "https://example.com/rg.jpg"
    assert "release-group/rg-123" in called_url[0]

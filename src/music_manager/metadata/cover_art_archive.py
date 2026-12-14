import httpx

from music_manager.models.artwork import AlbumArtwork


class CoverArtArchiveProvider:
    """Artwork provider backed by Cover Art Archive."""

    BASE_URL = "https://coverartarchive.org/release"
    RELEASE_GROUP_BASE_URL = "https://coverartarchive.org/release-group"

    def __init__(self, client: httpx.Client | None = None) -> None:
        self.client = client

    def lookup(self, release_id: str) -> AlbumArtwork | None:
        """Find the front cover for a MusicBrainz release."""
        return self._lookup_url(f"{self.BASE_URL}/{release_id}")

    def lookup_release_group(self, release_group_id: str) -> AlbumArtwork | None:
        """Find the front cover for a MusicBrainz release group."""
        return self._lookup_url(f"{self.RELEASE_GROUP_BASE_URL}/{release_group_id}")

    def _lookup_url(self, url: str) -> AlbumArtwork | None:
        """Query Cover Art Archive URL and extract the front cover."""
        try:
            if self.client is not None:
                response = self.client.get(
                    url,
                    timeout=10,
                    follow_redirects=True,
                )
            else:
                response = httpx.get(
                    url,
                    timeout=10,
                    follow_redirects=True,
                )
            response.raise_for_status()
        except httpx.HTTPError:
            return None

        try:
            data = response.json()
        except Exception:
            return None

        for image in data.get("images", []):
            if image.get("front"):
                thumbnails = image.get("thumbnails", {})

                artwork_url = (
                    thumbnails.get("large")
                    or thumbnails.get("500")
                    or thumbnails.get("250")
                    or thumbnails.get("small")
                    or image.get("image")
                )

                if artwork_url:
                    return AlbumArtwork(
                        url=artwork_url,
                        mime_type="image/jpeg",
                    )

        return None

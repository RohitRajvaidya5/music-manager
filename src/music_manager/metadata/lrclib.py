import logging
import re

import httpx

from music_manager.models.lyrics import Lyrics
from music_manager.models.metadata_query import MetadataQuery

logger = logging.getLogger(__name__)


class LrcLibProvider:
    """Lyrics provider backed by LRCLIB (https://lrclib.net)."""

    BASE_URL = "https://lrclib.net/api"

    def __init__(
        self,
        timeout: float = 10.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.timeout = timeout
        self.client = client

    def _get(
        self,
        endpoint: str,
        params: dict[str, str],
        headers: dict[str, str],
    ) -> httpx.Response | None:
        try:
            if self.client is not None:
                return self.client.get(
                    f"{self.BASE_URL}{endpoint}",
                    params=params,
                    headers=headers,
                    timeout=self.timeout,
                    follow_redirects=True,
                )
            return httpx.get(
                f"{self.BASE_URL}{endpoint}",
                params=params,
                headers=headers,
                timeout=self.timeout,
                follow_redirects=True,
            )
        except Exception as e:
            logger.debug("LRCLIB request to %s failed: %s", endpoint, e)
            return None

    def lookup(self, query: MetadataQuery) -> Lyrics | None:
        """Find synced or plain lyrics for a track query."""
        if not query.title:
            return None

        clean_title = self._clean_title(query.title)
        clean_artist = self._clean_artist(query.artist) if query.artist else ""

        headers = {
            "User-Agent": "MusicMetadataManager/0.1.0 (https://github.com/music-metadata-manager/music-metadata-manager)",
        }

        # 1. Try exact /api/get if artist is available
        if clean_artist:
            params = {
                "track_name": clean_title,
                "artist_name": clean_artist,
            }
            if query.album:
                params["album_name"] = query.album

            response = self._get("/get", params, headers)
            if response is not None and response.status_code == 200:
                return self._parse_response(response.json())

        # 2. Try /api/search with track_name and artist_name
        search_params: dict[str, str] = {"track_name": clean_title}
        if clean_artist:
            search_params["artist_name"] = clean_artist

        response = self._get("/search", search_params, headers)
        if response is not None and response.status_code == 200:
            results = response.json()
            if results and isinstance(results, list):
                return self._parse_response(results[0])

        # 3. Fall back to /api/search with query string
        q_term = f"{clean_artist} {clean_title}".strip()
        response = self._get("/search", {"q": q_term}, headers)
        if response is not None and response.status_code == 200:
            results = response.json()
            if results and isinstance(results, list):
                return self._parse_response(results[0])

        return None

    def _parse_response(self, data: dict) -> Lyrics | None:
        """Parse LRCLIB response into a Lyrics instance."""
        synced = data.get("syncedLyrics")
        plain = data.get("plainLyrics")
        instrumental = bool(data.get("instrumental", False))

        if not synced and not plain and not instrumental:
            return None

        return Lyrics(
            synced=synced.strip() if synced else None,
            plain=plain.strip() if plain else None,
            instrumental=instrumental,
        )

    def _clean_title(self, title: str) -> str:
        """Strip file extensions and noise like '|' from title."""
        if "|" in title:
            title = title.split("|")[0]
        t = re.sub(r"\.(mp3|flac|m4a|ogg|wav)$", "", title.strip(), flags=re.IGNORECASE)
        return t.strip()

    def _clean_artist(self, artist: str) -> str:
        """Get the primary artist if multiple are separated by comma or feat."""
        parts = re.split(r",|&|\bfeat\.?\b|\bft\.?\b", artist, flags=re.IGNORECASE)
        return parts[0].strip() if parts else artist.strip()

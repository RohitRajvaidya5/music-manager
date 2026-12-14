import logging
import re

import httpx

from music_manager.metadata.provider import MetadataProvider
from music_manager.models.artwork import AlbumArtwork
from music_manager.models.metadata import TrackMetadata
from music_manager.models.metadata_query import MetadataQuery

logger = logging.getLogger(__name__)


class ITunesProvider(MetadataProvider):
    """Metadata and artwork provider backed by Apple iTunes Search API."""

    BASE_URL = "https://itunes.apple.com/search"

    def __init__(
        self,
        timeout: float = 10.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.timeout = timeout
        self.client = client

    def _get(self, params: dict[str, str | int]) -> list[dict] | None:
        try:
            if self.client is not None:
                response = self.client.get(
                    self.BASE_URL,
                    params=params,
                    timeout=self.timeout,
                    follow_redirects=True,
                )
            else:
                response = httpx.get(
                    self.BASE_URL,
                    params=params,
                    timeout=self.timeout,
                    follow_redirects=True,
                )
            response.raise_for_status()
            data = response.json()
            results = data.get("results", [])
            return results if isinstance(results, list) else []
        except Exception as e:
            logger.debug("iTunes request failed: %s", e)
            return None

    def search_song(self, query: MetadataQuery) -> dict | None:
        """Search iTunes for a song matching the query."""
        if not query.title:
            return None

        clean_title = re.sub(
            r"\.(mp3|flac|m4a|ogg|wav)$",
            "",
            query.title,
            flags=re.IGNORECASE,
        ).strip()
        term = f"{query.artist} {clean_title}" if query.artist else clean_title

        params: dict[str, str | int] = {
            "term": term,
            "media": "music",
            "entity": "song",
            "limit": 5,
        }

        results = self._get(params)
        if results is None:
            results = []
        if not results and query.artist and term != clean_title:
            try:
                response = httpx.get(
                    self.BASE_URL,
                    params={
                        "term": clean_title,
                        "media": "music",
                        "entity": "song",
                        "limit": 5,
                    },
                    timeout=self.timeout,
                    follow_redirects=True,
                )
                response.raise_for_status()
                results = response.json().get("results", [])
            except Exception:
                return None

        if not results and "|" in clean_title:
            simple_title = clean_title.split("|")[0].strip()
            if simple_title:
                try:
                    response = httpx.get(
                        self.BASE_URL,
                        params={
                            "term": simple_title,
                            "media": "music",
                            "entity": "song",
                            "limit": 5,
                        },
                        timeout=self.timeout,
                        follow_redirects=True,
                    )
                    response.raise_for_status()
                    results = response.json().get("results", [])
                except Exception:
                    return None

        if not results:
            return None

        if query.album:
            q_album_lower = query.album.lower()
            for r in results:
                if q_album_lower in r.get("collectionName", "").lower():
                    return r

        return results[0]

    def lookup(self, query: MetadataQuery) -> TrackMetadata | None:
        """Look up metadata from iTunes."""
        song = self.search_song(query)
        if not song:
            return None
        return self._parse_song(song)

    def lookup_artwork(self, query: MetadataQuery) -> AlbumArtwork | None:
        """Look up album art from iTunes in high resolution."""
        song = self.search_song(query)
        if not song:
            return None
        return self._extract_artwork(song)

    def lookup_track_and_art(
        self, query: MetadataQuery
    ) -> tuple[TrackMetadata | None, AlbumArtwork | None]:
        """Look up both metadata and artwork in a single request."""
        song = self.search_song(query)
        if not song:
            return None, None
        return self._parse_song(song), self._extract_artwork(song)

    def _parse_song(self, song: dict) -> TrackMetadata:
        """Parse iTunes song result into TrackMetadata."""
        year = None
        release_date = song.get("releaseDate")
        if release_date:
            try:
                year = int(release_date[:4])
            except (ValueError, TypeError):
                pass

        track_number = song.get("trackNumber")
        if track_number is not None:
            try:
                track_number = int(track_number)
            except (ValueError, TypeError):
                track_number = None

        return TrackMetadata(
            title=song.get("trackName"),
            artist=song.get("artistName"),
            album=song.get("collectionName"),
            genre=song.get("primaryGenreName"),
            year=year,
            track_number=track_number,
        )

    def _extract_artwork(self, song: dict) -> AlbumArtwork | None:
        """Extract high-resolution album artwork URL from iTunes song result."""
        raw_url = song.get("artworkUrl100") or song.get("artworkUrl60")
        if not raw_url:
            return None

        high_res_url = re.sub(r"\d+x\d+bb\.", "1000x1000bb.", raw_url)

        return AlbumArtwork(
            url=high_res_url,
            mime_type="image/jpeg",
        )

import logging
import os
import re
import time
from typing import Any

import httpx

from music_manager.metadata.provider import MetadataProvider
from music_manager.models.metadata import TrackMetadata
from music_manager.models.metadata_query import MetadataQuery
from music_manager.models.musicbrainz import MusicBrainzResult

logger = logging.getLogger(__name__)


class MusicBrainzProvider(MetadataProvider):
    """Metadata provider backed by MusicBrainz."""

    BASE_URL = "https://musicbrainz.org/ws/2/recording/"

    def __init__(
        self,
        client: httpx.Client | None = None,
        rate_limit_delay: float = 0.0,
    ) -> None:
        self.client = client
        self.rate_limit_delay = rate_limit_delay
        self._last_request_time: float = 0.0

    def _throttle(self) -> None:
        """Ensure minimum delay between requests to respect MusicBrainz rate limits."""
        if self.rate_limit_delay > 0:
            elapsed = time.time() - self._last_request_time
            if elapsed < self.rate_limit_delay:
                time.sleep(self.rate_limit_delay - elapsed)
        self._last_request_time = time.time()

    def _search_recordings(
        self,
        search_query: str,
        headers: dict[str, str],
        limit: int = 1,
    ) -> list[dict[str, Any]]:
        self._throttle()
        params: dict[str, str | int] = {
            "query": search_query,
            "fmt": "json",
            "limit": limit,
        }
        try:
            if self.client is not None:
                response = self.client.get(
                    self.BASE_URL,
                    params=params,
                    headers=headers,
                    timeout=10,
                )
            else:
                response = httpx.get(
                    self.BASE_URL,
                    params=params,
                    headers=headers,
                    timeout=10,
                )

            status_code = getattr(response, "status_code", 200)
            if status_code in (429, 503):
                logger.warning(
                    "MusicBrainz rate limit encountered (HTTP %s). Backing off...",
                    status_code,
                )
                time.sleep(1.0)
                if self.client is not None:
                    response = self.client.get(
                        self.BASE_URL,
                        params=params,
                        headers=headers,
                        timeout=10,
                    )
                else:
                    response = httpx.get(
                        self.BASE_URL,
                        params=params,
                        headers=headers,
                        timeout=10,
                    )

            response.raise_for_status()
            data: dict[str, Any] = response.json()
            recordings: list[dict[str, Any]] = data.get("recordings", [])
            return recordings
        except httpx.HTTPError as exc:
            logger.debug("MusicBrainz HTTP error for query '%s': %s", search_query, exc)
            return []
        except Exception as exc:
            logger.debug(
                "MusicBrainz lookup failed for query '%s': %s", search_query, exc
            )
            return []

    def lookup_result(self, query: MetadataQuery) -> MusicBrainzResult | None:
        """Look up a recording and return a MusicBrainzResult with release_id."""

        if not query.title:
            return None

        user_agent = os.getenv(
            "MUSICBRAINZ_USER_AGENT",
            "MusicMetadataManager/0.1.0 (https://github.com/music-metadata-manager/music-metadata-manager)",
        )
        headers = {
            "User-Agent": user_agent,
        }

        search_query = f'recording:"{query.title}"'
        if query.artist:
            search_query += f' AND artist:"{query.artist}"'

        recordings = self._search_recordings(search_query, headers, limit=1)

        # If strict search returned nothing and artist is given, try primary artist
        if not recordings and query.artist:
            primary_artist = re.split(
                r",|&|\bfeat\.?\b|\bft\.?\b", query.artist, flags=re.IGNORECASE
            )[0].strip()
            if primary_artist and primary_artist != query.artist:
                fallback_query = (
                    f'recording:"{query.title}" AND artist:"{primary_artist}"'
                )
                recordings = self._search_recordings(fallback_query, headers, limit=1)

        # Fallback to title search and match artist credit
        if not recordings and query.artist:
            title_recordings = self._search_recordings(
                f'recording:"{query.title}"', headers, limit=5
            )
            clean_q_artist = "".join(c.lower() for c in query.artist if c.isalnum())
            for candidate in title_recordings:
                credit_text = " ".join(
                    a.get("name", "") for a in candidate.get("artist-credit", [])
                )
                clean_credit = "".join(c.lower() for c in credit_text if c.isalnum())
                if clean_q_artist in clean_credit or clean_credit in clean_q_artist:
                    recordings = [candidate]
                    break

        if not recordings:
            return None

        recording = recordings[0]
        metadata = self._parse_recording(recording)

        release_id = None
        release_group_id = None
        releases = recording.get("releases", [])

        if releases:
            matched_rel = None
            if query.album:
                q_album_lower = query.album.lower()
                for rel in releases:
                    if rel.get("title", "").lower() == q_album_lower:
                        matched_rel = rel
                        break
            if matched_rel is None:
                matched_rel = releases[0]

            release_id = matched_rel.get("id")
            release_group_id = matched_rel.get("release-group", {}).get("id")

        release_ids = tuple(rel.get("id") for rel in releases if rel.get("id"))

        return MusicBrainzResult(
            metadata=metadata,
            release_id=release_id,
            release_ids=release_ids,
            release_group_id=release_group_id,
        )

    lookup_recording = lookup_result

    def lookup(self, query: MetadataQuery) -> TrackMetadata | None:
        """Look up a recording using title and artist."""
        result = self.lookup_result(query)
        return result.metadata if result else None

    def _parse_recording(self, recording: dict) -> TrackMetadata:
        """Convert a MusicBrainz recording into TrackMetadata."""

        title = recording.get("title")

        artist = None
        artist_credit = recording.get("artist-credit", [])

        if artist_credit:
            artist = artist_credit[0].get("name")

        album = None
        releases = recording.get("releases", [])

        if releases:
            album = releases[0].get("title")

        year = None
        release_date = recording.get("first-release-date")

        if release_date:
            try:
                year = int(release_date[:4])
            except ValueError:
                pass

        track_number = None

        if releases:
            media = releases[0].get("media", [])

            if media:
                tracks = media[0].get("track", [])

                if tracks:
                    number = tracks[0].get("number")

                    try:
                        track_number = int(number)
                    except (TypeError, ValueError):
                        pass

        return TrackMetadata(
            title=title,
            artist=artist,
            album=album,
            year=year,
            track_number=track_number,
        )

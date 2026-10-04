import httpx

from music_manager.metadata.provider import MetadataProvider
from music_manager.models.metadata import TrackMetadata
from music_manager.models.metadata_query import MetadataQuery


class MusicBrainzProvider(MetadataProvider):
    """Metadata provider backed by MusicBrainz."""

    BASE_URL = "https://musicbrainz.org/ws/2/recording/"

    def lookup(self, query: MetadataQuery) -> TrackMetadata | None:
        """Look up a recording using title and artist."""

        if not query.title:
            return None

        search_query = f'recording:"{query.title}"'

        if query.artist:
            search_query += f' AND artist:"{query.artist}"'

        params = {
            "query": search_query,
            "fmt": "json",
            "limit": 1,
        }

        headers = {
            "User-Agent": "MusicManager/0.1.0",
        }

        try:
            response = httpx.get(
                self.BASE_URL,
                params=params,
                headers=headers,
                timeout=10,
            )

            response.raise_for_status()

        except httpx.HTTPError:
            return None

        data = response.json()

        recordings = data.get("recordings", [])

        if not recordings:
            return None

        recording = recordings[0]

        return self._parse_recording(recording)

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

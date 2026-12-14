import html
import logging
import os
import re

import httpx

from music_manager.models.lyrics import Lyrics
from music_manager.models.metadata_query import MetadataQuery

logger = logging.getLogger(__name__)

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/132.0.0.0 Safari/537.36"
)


class LyricsifyProvider:
    """Lyrics provider backed by Lyricsify (https://www.lyricsify.com).

    Supports synchronized (LRC) lyrics. If Cloudflare bot protection prevents
    access, requests fail gracefully and return None.
    """

    BASE_URL = "https://www.lyricsify.com"

    def __init__(
        self,
        timeout: float = 10.0,
        client: httpx.Client | None = None,
        cookie: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        self.timeout = timeout
        self.client = client
        self.cookie = cookie or os.getenv("LYRICSIFY_COOKIE")
        self.user_agent = (
            user_agent or os.getenv("LYRICSIFY_USER_AGENT") or DEFAULT_USER_AGENT
        )

    def _get(
        self,
        endpoint_or_url: str,
        params: dict[str, str] | None = None,
    ) -> httpx.Response | None:
        """Perform a GET request with headers and handle failures gracefully."""
        if endpoint_or_url.startswith("http://") or endpoint_or_url.startswith(
            "https://"
        ):
            url = endpoint_or_url
        else:
            if not endpoint_or_url.startswith("/"):
                endpoint_or_url = f"/{endpoint_or_url}"
            url = f"{self.BASE_URL}{endpoint_or_url}"

        headers = {
            "User-Agent": self.user_agent,
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;q=0.9,"
                "image/webp,*/*;q=0.8"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        }
        if self.cookie:
            headers["Cookie"] = self.cookie

        try:
            if self.client is not None:
                resp = self.client.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self.timeout,
                    follow_redirects=True,
                )
            else:
                resp = httpx.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self.timeout,
                    follow_redirects=True,
                )

            # Check for Cloudflare challenge or forbidden response
            if resp.status_code == 403 or "cf-mitigated" in resp.headers:
                logger.debug(
                    "Lyricsify request to %s was blocked by Cloudflare (HTTP %s)",
                    url,
                    resp.status_code,
                )
                return None

            if resp.status_code != 200:
                logger.debug(
                    "Lyricsify request to %s returned HTTP %s", url, resp.status_code
                )
                return None

            # Detect Cloudflare challenge page returned with 200
            if "challenges.cloudflare.com" in resp.text:
                logger.debug(
                    "Lyricsify returned Cloudflare challenge page for %s", url
                )
                return None

            return resp

        except Exception as exc:
            logger.debug("Lyricsify request to %s failed: %s", url, exc)
            return None

    def lookup(self, query: MetadataQuery) -> Lyrics | None:
        """Find synced (LRC) or plain lyrics for a track query on Lyricsify."""
        if not query.title:
            return None

        clean_title = self._clean_title(query.title)
        clean_artist = self._clean_artist(query.artist) if query.artist else ""

        # 1. Try search endpoint (/search?q=...)
        search_term = f"{clean_artist} {clean_title}".strip()
        search_resp = self._get("/search", params={"q": search_term})
        if search_resp is not None:
            links = re.findall(r'href=["\'](/lyrics/[^"\']+)["\']', search_resp.text)
            if links:
                song_url = links[0]
                song_resp = self._get(song_url)
                if song_resp is not None:
                    parsed = self.parse_lyrics_html(song_resp.text)
                    if parsed is not None:
                        return parsed

        # 2. Try direct URL scheme (/lyrics/{artist}/{title})
        if clean_artist and clean_title:
            slug_artist = self._slugify(clean_artist)
            slug_title = self._slugify(clean_title)
            direct_url = f"/lyrics/{slug_artist}/{slug_title}"
            direct_resp = self._get(direct_url)
            if direct_resp is not None:
                parsed = self.parse_lyrics_html(direct_resp.text)
                if parsed is not None:
                    return parsed

        return None

    def parse_lyrics_html(self, raw_html: str) -> Lyrics | None:
        """Parse LRC synchronized lyrics or plain lyrics from song page HTML."""
        if not raw_html:
            return None

        # 1. Try matching the details container: <div id="lyrics_..._details">...</div>
        container_match = re.search(
            r'<div[^>]*id=["\']lyrics_[^"\']*_details["\'][^>]*>(.*?)</div>',
            raw_html,
            re.DOTALL | re.IGNORECASE,
        )
        if container_match:
            block = container_match.group(1)
        else:
            # Fallback: check for any block containing timestamp patterns
            block = raw_html

        # Replace <br> tags with newlines
        block = re.sub(r"<br\s*/?>", "\n", block, flags=re.IGNORECASE)
        # Strip remaining HTML tags
        block = re.sub(r"<[^>]+>", "", block)
        # Decode HTML entities like &#039;
        text = html.unescape(block).strip()

        # Extract timestamped LRC lines (e.g. [00:12.34] ...)
        lrc_lines: list[str] = []
        for line in text.splitlines():
            line = line.strip()
            if re.match(r"^\[\d{2}:\d{2}(?:\.\d{2,3})?\]", line):
                lrc_lines.append(line)

        if lrc_lines:
            synced_text = "\n".join(lrc_lines)
            # Create plain lyrics by stripping timestamps
            plain_lines = [
                re.sub(r"\[\d{2}:\d{2}(?:\.\d{2,3})?\]", "", line_item).strip()
                for line_item in lrc_lines
            ]
            plain_text = "\n".join(
                clean_line for clean_line in plain_lines if clean_line
            )
            return Lyrics(
                synced=synced_text,
                plain=plain_text if plain_text else None,
                instrumental=False,
            )

        # If no timestamps found, but container text exists
        if container_match and text:
            return Lyrics(
                synced=None,
                plain=text,
                instrumental=False,
            )

        return None

    def _slugify(self, text: str) -> str:
        """Convert string to lyricsify URL slug (lowercase, dashes)."""
        t = text.lower()
        t = re.sub(r"[^\w\s-]", "", t)
        t = re.sub(r"[\s_]+", "-", t)
        return t.strip("-")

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

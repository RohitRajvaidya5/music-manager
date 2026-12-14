import logging

from music_manager.metadata.language import is_english_or_hindi
from music_manager.metadata.lrclib import LrcLibProvider
from music_manager.metadata.lyricsify import LyricsifyProvider
from music_manager.models.lyrics import Lyrics
from music_manager.models.metadata_query import MetadataQuery

logger = logging.getLogger(__name__)


class FallbackLyricsProvider:
    """Lyrics provider that checks LRCLIB first, validates lyrics are in English

    or Hindi, and falls back to Lyricsify if lyrics are missing or not in English/Hindi.
    """

    def __init__(
        self,
        primary: LrcLibProvider | None = None,
        fallback: LyricsifyProvider | None = None,
        filter_language: bool = True,
    ) -> None:
        self.primary = primary or LrcLibProvider()
        self.fallback = fallback or LyricsifyProvider()
        self.filter_language = filter_language

    def lookup(self, query: MetadataQuery) -> Lyrics | None:
        """Find lyrics for the query using LRCLIB with English/Hindi validation,

        falling back to Lyricsify.
        """
        # 1. Try primary provider (LRCLIB)
        lyrics = self.primary.lookup(query)
        if lyrics is not None and lyrics.text:
            if not self.filter_language or is_english_or_hindi(lyrics.text):
                return lyrics
            logger.info(
                "Lyrics for '%s' from primary provider are not in English or Hindi; "
                "falling back to Lyricsify",
                query.title,
            )
        else:
            logger.debug(
                "Lyrics not found for '%s' from primary provider; searching Lyricsify",
                query.title,
            )

        # 2. Try fallback provider (Lyricsify)
        fallback_lyrics = self.fallback.lookup(query)
        if fallback_lyrics is not None and fallback_lyrics.text:
            if not self.filter_language or is_english_or_hindi(fallback_lyrics.text):
                return fallback_lyrics
            logger.debug(
                "Lyrics found for '%s' from Lyricsify are not in English or Hindi",
                query.title,
            )

        return None

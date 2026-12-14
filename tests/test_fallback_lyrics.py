from unittest.mock import MagicMock

from music_manager.metadata.fallback_lyrics import FallbackLyricsProvider
from music_manager.models.lyrics import Lyrics
from music_manager.models.metadata_query import MetadataQuery


def test_fallback_primary_english_returned_directly():
    primary = MagicMock()
    fallback = MagicMock()

    primary_lyrics = Lyrics(synced="[00:05.00] Hello world, this is English lyrics")
    primary.lookup.return_value = primary_lyrics

    provider = FallbackLyricsProvider(primary=primary, fallback=fallback)
    result = provider.lookup(MetadataQuery(title="Hello", artist="Adele"))

    assert result == primary_lyrics
    fallback.lookup.assert_not_called()


def test_fallback_primary_hindi_returned_directly():
    primary = MagicMock()
    fallback = MagicMock()

    hindi_lyrics = Lyrics(synced="[00:05.00] केसरिया तेरा इश्क़ है पिया")
    primary.lookup.return_value = hindi_lyrics

    provider = FallbackLyricsProvider(primary=primary, fallback=fallback)
    result = provider.lookup(MetadataQuery(title="Kesariya", artist="Arijit Singh"))

    assert result == hindi_lyrics
    fallback.lookup.assert_not_called()


def test_fallback_primary_hinglish_returned_directly():
    primary = MagicMock()
    fallback = MagicMock()

    hinglish_lyrics = Lyrics(synced="[00:05.00] Tere bina jiya jaye na, kya hai jeena")
    primary.lookup.return_value = hinglish_lyrics

    provider = FallbackLyricsProvider(primary=primary, fallback=fallback)
    result = provider.lookup(MetadataQuery(title="Song", artist="Artist"))

    assert result == hinglish_lyrics
    fallback.lookup.assert_not_called()


def test_fallback_primary_spanish_falls_back_to_lyricsify():
    primary = MagicMock()
    fallback = MagicMock()

    spanish_lyrics = Lyrics(
        synced=(
            "[00:10.00] Despacito quiero respirar tu cuello "
            "despacito deja que te diga cosas"
        )
    )
    english_lyrics = Lyrics(
        synced="[00:05.00] English lyrics from Lyricsify for this track"
    )

    primary.lookup.return_value = spanish_lyrics
    fallback.lookup.return_value = english_lyrics

    provider = FallbackLyricsProvider(primary=primary, fallback=fallback)
    result = provider.lookup(MetadataQuery(title="Song", artist="Artist"))

    # Spanish lyrics should be rejected, fallback should be called
    fallback.lookup.assert_called_once()
    assert result == english_lyrics


def test_fallback_primary_not_found_falls_back_to_lyricsify():
    primary = MagicMock()
    fallback = MagicMock()

    english_lyrics = Lyrics(synced="[00:05.00] Lyrics found on Lyricsify")
    primary.lookup.return_value = None
    fallback.lookup.return_value = english_lyrics

    provider = FallbackLyricsProvider(primary=primary, fallback=fallback)
    result = provider.lookup(MetadataQuery(title="Song", artist="Artist"))

    fallback.lookup.assert_called_once()
    assert result == english_lyrics


def test_fallback_both_fail_or_blocked_returns_none():
    primary = MagicMock()
    fallback = MagicMock()

    primary.lookup.return_value = None
    # Fallback blocked by Cloudflare returning None
    fallback.lookup.return_value = None

    provider = FallbackLyricsProvider(primary=primary, fallback=fallback)
    result = provider.lookup(MetadataQuery(title="Song", artist="Artist"))

    assert result is None

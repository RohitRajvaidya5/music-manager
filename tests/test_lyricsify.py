from unittest.mock import MagicMock

import httpx

from music_manager.metadata.lyricsify import LyricsifyProvider
from music_manager.models.metadata_query import MetadataQuery


def test_lyricsify_parse_lyrics_html():
    sample_html = """
    <html>
      <body>
        <div id="lyrics_98765_details">
          [00:10.50] Hello from the other side<br/>
          [00:15.00] I must have called a thousand times<br/>
          [00:20.00] To tell you I'm sorry
        </div>
      </body>
    </html>
    """
    provider = LyricsifyProvider()
    lyrics = provider.parse_lyrics_html(sample_html)

    assert lyrics is not None
    assert lyrics.is_synced is True
    assert "[00:10.50] Hello from the other side" in lyrics.synced
    assert "Hello from the other side" in lyrics.plain
    assert "[00:10.50]" not in lyrics.plain


def test_lyricsify_parse_html_escaped_characters():
    sample_html = """
    <div id="lyrics_111_details">
      [00:05.00] It&#039;s a beautiful day &amp; I love it
    </div>
    """
    provider = LyricsifyProvider()
    lyrics = provider.parse_lyrics_html(sample_html)

    assert lyrics is not None
    assert "It's a beautiful day & I love it" in lyrics.plain


def test_lyricsify_lookup_via_search():
    search_html = """
    <html>
      <a href="/lyrics/coldplay/yellow" class="item">Coldplay - Yellow</a>
    </html>
    """
    song_html = """
    <div id="lyrics_456_details">
      [00:10.00] Look at the stars<br>
      [00:15.00] Look how they shine for you
    </div>
    """

    mock_client = MagicMock(spec=httpx.Client)

    def mock_get(url, *args, **kwargs):
        mock_resp = MagicMock(spec=httpx.Response)
        mock_resp.status_code = 200
        mock_resp.headers = {}
        if "/search" in url:
            mock_resp.text = search_html
        elif "/lyrics/coldplay/yellow" in url:
            mock_resp.text = song_html
        else:
            mock_resp.status_code = 404
            mock_resp.text = "Not Found"
        return mock_resp

    mock_client.get.side_effect = mock_get

    provider = LyricsifyProvider(client=mock_client)
    result = provider.lookup(MetadataQuery(title="Yellow", artist="Coldplay"))

    assert result is not None
    assert result.is_synced is True
    assert "[00:10.00] Look at the stars" in result.synced


def test_lyricsify_lookup_direct_fallback():
    song_html = """
    <div id="lyrics_789_details">
      [00:05.00] Direct match line 1<br/>
      [00:10.00] Direct match line 2
    </div>
    """

    mock_client = MagicMock(spec=httpx.Client)

    def mock_get(url, *args, **kwargs):
        mock_resp = MagicMock(spec=httpx.Response)
        mock_resp.headers = {}
        if "/search" in url:
            mock_resp.status_code = 200
            mock_resp.text = "<html>No links found</html>"
        elif "/lyrics/adele/hello" in url:
            mock_resp.status_code = 200
            mock_resp.text = song_html
        else:
            mock_resp.status_code = 404
            mock_resp.text = "Not Found"
        return mock_resp

    mock_client.get.side_effect = mock_get

    provider = LyricsifyProvider(client=mock_client)
    result = provider.lookup(MetadataQuery(title="Hello", artist="Adele"))

    assert result is not None
    assert result.is_synced is True
    assert "Direct match line 1" in result.plain


def test_lyricsify_cloudflare_403_graceful_handling():
    mock_client = MagicMock(spec=httpx.Client)
    mock_resp = MagicMock(spec=httpx.Response)
    mock_resp.status_code = 403
    mock_resp.headers = {"cf-mitigated": "challenge"}
    mock_resp.text = "<title>Just a moment...</title>"
    mock_client.get.return_value = mock_resp

    provider = LyricsifyProvider(client=mock_client)
    result = provider.lookup(MetadataQuery(title="Song", artist="Artist"))

    # Must return None without raising exception
    assert result is None


def test_lyricsify_cloudflare_challenge_body_graceful_handling():
    mock_client = MagicMock(spec=httpx.Client)
    mock_resp = MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.headers = {}
    mock_resp.text = "<html><script src='https://challenges.cloudflare.com/turnstile'></script></html>"
    mock_client.get.return_value = mock_resp

    provider = LyricsifyProvider(client=mock_client)
    result = provider.lookup(MetadataQuery(title="Song", artist="Artist"))

    assert result is None


def test_lyricsify_slugify_and_clean():
    provider = LyricsifyProvider()
    assert provider._slugify("Drake & 21 Savage") == "drake-21-savage"
    assert provider._clean_title("Song Name.mp3|Remix") == "Song Name"
    assert provider._clean_artist("Artist feat. Guest") == "Artist"

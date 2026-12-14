import logging
from pathlib import Path

import httpx
from mutagen.flac import FLAC, Picture
from mutagen.id3 import APIC, ID3, TALB, TCON, TDRC, TIT2, TPE1, TRCK, USLT

from music_manager.models.artwork import AlbumArtwork
from music_manager.models.lyrics import Lyrics
from music_manager.models.metadata import TrackMetadata

logger = logging.getLogger(__name__)


def write_metadata(
    path: Path,
    metadata: TrackMetadata,
    artwork: AlbumArtwork | None = None,
    lyrics: Lyrics | None = None,
    save_lrc_file: bool = False,
) -> None:
    """Write metadata, optional artwork, and optional lyrics to an audio file."""
    suffix = path.suffix.lower()

    if suffix == ".mp3":
        _write_mp3_metadata(path, metadata, artwork=artwork)
    elif suffix == ".flac":
        _write_flac_metadata(path, metadata, artwork=artwork)
    elif suffix == ".m4a":
        _write_m4a_metadata(path, metadata, artwork=artwork)
    elif suffix == ".wav":
        _write_wav_metadata(path, metadata, artwork=artwork)
    elif suffix == ".ogg":
        _write_ogg_metadata(path, metadata, artwork=artwork)
    else:
        raise ValueError(f"Unsupported audio format: {path.suffix}")

    if lyrics is not None:
        write_lyrics(path, lyrics, save_lrc_file=save_lrc_file)


def write_lyrics(
    path: Path,
    lyrics: Lyrics,
    save_lrc_file: bool = False,
) -> bool:
    """Embed lyrics into audio metadata and optionally save companion .lrc file."""
    text = lyrics.text
    if not text:
        return False

    suffix = path.suffix.lower()
    written = False

    if suffix in (".mp3", ".wav"):
        try:
            if suffix == ".wav":
                from mutagen.wave import WAVE

                audio_wav = WAVE(path)
                if audio_wav.tags is None:
                    audio_wav.add_tags()
                wav_tags = audio_wav.tags
                if wav_tags is not None:
                    wav_tags.delall("USLT")
                    wav_tags.add(USLT(encoding=3, lang="eng", desc="", text=text))
                    audio_wav.save()
            else:
                try:
                    audio_mp3 = ID3(path)
                except Exception:
                    audio_mp3 = ID3()
                audio_mp3.delall("USLT")
                audio_mp3.add(USLT(encoding=3, lang="eng", desc="", text=text))
                audio_mp3.save(path)
            written = True
        except Exception as e:
            logger.warning(
                "Could not write lyrics to %s %s: %s", suffix.upper(), path, e
            )

    elif suffix in (".flac", ".ogg"):
        try:
            if suffix == ".ogg":
                from mutagen.oggvorbis import OggVorbis

                audio_ogg = OggVorbis(path)
                audio_ogg["LYRICS"] = [text]
                audio_ogg.save()
            else:
                audio_flac = FLAC(path)
                audio_flac["LYRICS"] = text
                audio_flac.save()
            written = True
        except Exception as e:
            logger.warning(
                "Could not write lyrics to %s %s: %s", suffix.upper(), path, e
            )

    elif suffix == ".m4a":
        try:
            from mutagen.mp4 import MP4

            audio_mp4 = MP4(path)
            audio_mp4["\xa9lyr"] = [text]
            audio_mp4.save()
            written = True
        except Exception as e:
            logger.warning("Could not write lyrics to M4A %s: %s", path, e)

    if save_lrc_file and lyrics.synced:
        try:
            lrc_path = path.with_suffix(".lrc")
            lrc_path.write_text(lyrics.synced, encoding="utf-8")
        except Exception as e:
            logger.warning("Could not write .lrc file for %s: %s", path, e)

    return written


def write_artwork(path: Path, artwork: AlbumArtwork) -> bool:
    """Embed album artwork directly into an audio file (.mp3, .flac, .m4a, .wav, .ogg).

    Returns True if artwork was successfully written, False otherwise.
    """
    artwork_bytes = _load_artwork_data(artwork)
    if not artwork_bytes:
        return False

    suffix = path.suffix.lower()
    if suffix == ".mp3":
        try:
            audio_mp3 = ID3(path)
        except Exception:
            audio_mp3 = ID3()
        audio_mp3.delall("APIC")
        audio_mp3.add(
            APIC(
                encoding=3,
                mime=artwork.mime_type or "image/jpeg",
                type=3,  # Front cover
                desc="Cover",
                data=artwork_bytes,
            )
        )
        audio_mp3.save(path)
        return True

    if suffix == ".wav":
        try:
            from mutagen.wave import WAVE

            audio_wav = WAVE(path)
            if audio_wav.tags is None:
                audio_wav.add_tags()
            wav_tags = audio_wav.tags
            if wav_tags is not None:
                wav_tags.delall("APIC")
                wav_tags.add(
                    APIC(
                        encoding=3,
                        mime=artwork.mime_type or "image/jpeg",
                        type=3,  # Front cover
                        desc="Cover",
                        data=artwork_bytes,
                    )
                )
                audio_wav.save()
                return True
        except Exception as e:
            logger.warning("Could not write artwork to WAV %s: %s", path, e)
            return False

    if suffix == ".flac":
        audio_flac = FLAC(path)
        pic = Picture()
        pic.type = 3  # Front cover
        pic.mime = artwork.mime_type or "image/jpeg"
        pic.desc = "Cover"
        pic.data = artwork_bytes
        audio_flac.clear_pictures()
        audio_flac.add_picture(pic)
        audio_flac.save()
        return True

    if suffix == ".ogg":
        try:
            import base64

            from mutagen.oggvorbis import OggVorbis

            audio_ogg = OggVorbis(path)
            pic = Picture()
            pic.type = 3  # Front cover
            pic.mime = artwork.mime_type or "image/jpeg"
            pic.desc = "Cover"
            pic.data = artwork_bytes
            audio_ogg["metadata_block_picture"] = [
                base64.b64encode(pic.write()).decode("ascii")
            ]
            audio_ogg.save()
            return True
        except Exception as e:
            logger.warning("Could not write artwork to OGG %s: %s", path, e)
            return False

    if suffix == ".m4a":
        try:
            from mutagen.mp4 import MP4, MP4Cover

            audio_mp4 = MP4(path)
            fmt = (
                MP4Cover.FORMAT_PNG
                if "png" in (artwork.mime_type or "").lower()
                else MP4Cover.FORMAT_JPEG
            )
            audio_mp4["covr"] = [MP4Cover(artwork_bytes, imageformat=fmt)]
            audio_mp4.save()
            return True
        except Exception as e:
            logger.warning("Could not write artwork to M4A %s: %s", path, e)
            return False

    return False


def _load_artwork_data(artwork: AlbumArtwork) -> bytes | None:
    """Obtain raw artwork bytes, downloading from URL if necessary."""
    if artwork.data is not None:
        return artwork.data

    if artwork.url:
        try:
            response = httpx.get(
                artwork.url,
                timeout=10,
                follow_redirects=True,
            )
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.warning("Could not download artwork from %s: %s", artwork.url, e)
            return None

    return None


def _write_m4a_metadata(
    path: Path,
    metadata: TrackMetadata,
    artwork: AlbumArtwork | None = None,
) -> None:
    """Write metadata and optional artwork to an M4A file."""
    from mutagen.mp4 import MP4, MP4Cover

    audio = MP4(path)

    if metadata.title is not None:
        audio["\xa9nam"] = [metadata.title]

    if metadata.artist is not None:
        audio["\xa9ART"] = [metadata.artist]

    if metadata.album is not None:
        audio["\xa9alb"] = [metadata.album]

    if metadata.genre is not None:
        audio["\xa9gen"] = [metadata.genre]

    if metadata.year is not None:
        audio["\xa9day"] = [str(metadata.year)]

    if metadata.track_number is not None:
        audio["trkn"] = [(metadata.track_number, 0)]

    if artwork is not None:
        artwork_bytes = _load_artwork_data(artwork)
        if artwork_bytes:
            fmt = (
                MP4Cover.FORMAT_PNG
                if "png" in (artwork.mime_type or "").lower()
                else MP4Cover.FORMAT_JPEG
            )
            audio["covr"] = [MP4Cover(artwork_bytes, imageformat=fmt)]

    audio.save()


def _write_mp3_metadata(
    path: Path,
    metadata: TrackMetadata,
    artwork: AlbumArtwork | None = None,
) -> None:
    """Write ID3 metadata and optional artwork to an MP3 file."""
    try:
        audio = ID3(path)
    except Exception:
        audio = ID3()

    if metadata.title is not None:
        audio["TIT2"] = TIT2(encoding=3, text=metadata.title)

    if metadata.artist is not None:
        audio["TPE1"] = TPE1(encoding=3, text=metadata.artist)

    if metadata.album is not None:
        audio["TALB"] = TALB(encoding=3, text=metadata.album)

    if metadata.genre is not None:
        audio["TCON"] = TCON(encoding=3, text=metadata.genre)

    if metadata.year is not None:
        audio["TDRC"] = TDRC(encoding=3, text=str(metadata.year))

    if metadata.track_number is not None:
        audio["TRCK"] = TRCK(
            encoding=3,
            text=str(metadata.track_number),
        )

    if artwork is not None:
        artwork_bytes = _load_artwork_data(artwork)
        if artwork_bytes:
            audio.delall("APIC")
            audio.add(
                APIC(
                    encoding=3,
                    mime=artwork.mime_type or "image/jpeg",
                    type=3,  # Front cover
                    desc="Cover",
                    data=artwork_bytes,
                )
            )

    audio.save(path)


def _write_wav_metadata(
    path: Path,
    metadata: TrackMetadata,
    artwork: AlbumArtwork | None = None,
) -> None:
    """Write ID3 metadata and optional artwork to a WAV file."""
    from mutagen.wave import WAVE

    try:
        audio = WAVE(path)
        if audio.tags is None:
            audio.add_tags()
    except Exception as e:
        logger.warning("Could not open WAV file %s for writing: %s", path, e)
        return

    tags = audio.tags
    if tags is None:
        return
    if metadata.title is not None:
        tags["TIT2"] = TIT2(encoding=3, text=metadata.title)

    if metadata.artist is not None:
        tags["TPE1"] = TPE1(encoding=3, text=metadata.artist)

    if metadata.album is not None:
        tags["TALB"] = TALB(encoding=3, text=metadata.album)

    if metadata.genre is not None:
        tags["TCON"] = TCON(encoding=3, text=metadata.genre)

    if metadata.year is not None:
        tags["TDRC"] = TDRC(encoding=3, text=str(metadata.year))

    if metadata.track_number is not None:
        tags["TRCK"] = TRCK(
            encoding=3,
            text=str(metadata.track_number),
        )

    if artwork is not None:
        artwork_bytes = _load_artwork_data(artwork)
        if artwork_bytes:
            tags.delall("APIC")
            tags.add(
                APIC(
                    encoding=3,
                    mime=artwork.mime_type or "image/jpeg",
                    type=3,  # Front cover
                    desc="Cover",
                    data=artwork_bytes,
                )
            )

    audio.save()


def _write_flac_metadata(
    path: Path,
    metadata: TrackMetadata,
    artwork: AlbumArtwork | None = None,
) -> None:
    """Write metadata and optional artwork to FLAC Vorbis comments."""
    audio = FLAC(path)

    if metadata.title is not None:
        audio["TITLE"] = metadata.title

    if metadata.artist is not None:
        audio["ARTIST"] = metadata.artist

    if metadata.album is not None:
        audio["ALBUM"] = metadata.album

    if metadata.genre is not None:
        audio["GENRE"] = metadata.genre

    if metadata.year is not None:
        audio["DATE"] = str(metadata.year)

    if metadata.track_number is not None:
        audio["TRACKNUMBER"] = str(metadata.track_number)

    if artwork is not None:
        artwork_bytes = _load_artwork_data(artwork)
        if artwork_bytes:
            pic = Picture()
            pic.type = 3  # Front cover
            pic.mime = artwork.mime_type or "image/jpeg"
            pic.desc = "Cover"
            pic.data = artwork_bytes
            audio.clear_pictures()
            audio.add_picture(pic)

    audio.save()


def _write_ogg_metadata(
    path: Path,
    metadata: TrackMetadata,
    artwork: AlbumArtwork | None = None,
) -> None:
    """Write Vorbis comments and optional artwork to an OGG Vorbis file."""
    import base64

    from mutagen.oggvorbis import OggVorbis

    audio = OggVorbis(path)

    if metadata.title is not None:
        audio["TITLE"] = [metadata.title]

    if metadata.artist is not None:
        audio["ARTIST"] = [metadata.artist]

    if metadata.album is not None:
        audio["ALBUM"] = [metadata.album]

    if metadata.genre is not None:
        audio["GENRE"] = [metadata.genre]

    if metadata.year is not None:
        audio["DATE"] = [str(metadata.year)]

    if metadata.track_number is not None:
        audio["TRACKNUMBER"] = [str(metadata.track_number)]

    if artwork is not None:
        artwork_bytes = _load_artwork_data(artwork)
        if artwork_bytes:
            pic = Picture()
            pic.type = 3  # Front cover
            pic.mime = artwork.mime_type or "image/jpeg"
            pic.desc = "Cover"
            pic.data = artwork_bytes
            audio["metadata_block_picture"] = [
                base64.b64encode(pic.write()).decode("ascii")
            ]

    audio.save()

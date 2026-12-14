import logging
import re
from pathlib import Path
from typing import Any

from mutagen import File
from mutagen.flac import FLAC, Picture
from mutagen.id3 import APIC, ID3, USLT

from music_manager.models.artwork import AlbumArtwork
from music_manager.models.lyrics import Lyrics
from music_manager.models.metadata import TrackMetadata


def read_lyrics(path: Path) -> Lyrics | None:
    """Read embedded or companion (.lrc) lyrics from an audio file."""
    # 1. Check for companion .lrc file first
    lrc_path = path.with_suffix(".lrc")
    if lrc_path.exists():
        try:
            content = lrc_path.read_text(encoding="utf-8", errors="replace")
            if content.strip():
                return Lyrics(synced=content.strip())
        except Exception:
            pass

    # 2. Check embedded tags
    try:
        suffix = path.suffix.lower()
        if suffix in (".mp3", ".wav"):
            try:
                if suffix == ".wav":
                    from mutagen.wave import WAVE

                    audio_wav = WAVE(path)
                    tag_values = audio_wav.tags.values() if audio_wav.tags else []
                else:
                    audio_id3 = ID3(path)
                    tag_values = audio_id3.values()
                for tag in tag_values:
                    if isinstance(tag, USLT):
                        text = str(getattr(tag, "text", "")).strip()
                        if text:
                            is_synced = bool(
                                re.search(r"\[\d{2}:\d{2}\.\d{2,3}\]", text)
                            )
                            return Lyrics(
                                synced=text if is_synced else None,
                                plain=text if not is_synced else None,
                            )
            except Exception:
                return None

        elif suffix in (".flac", ".ogg"):
            try:
                audio_comments: Any
                if suffix == ".ogg":
                    from mutagen.oggvorbis import OggVorbis

                    audio_comments = OggVorbis(path)
                else:
                    audio_comments = FLAC(path)
                for key in ("LYRICS", "SYNCEDLYRICS", "UNSYNCEDLYRICS"):
                    if key in audio_comments and audio_comments[key]:
                        text = str(audio_comments[key][0]).strip()
                        if text:
                            is_synced = bool(
                                re.search(r"\[\d{2}:\d{2}\.\d{2,3}\]", text)
                            )
                            return Lyrics(
                                synced=text if is_synced else None,
                                plain=text if not is_synced else None,
                            )
            except Exception:
                return None

        elif suffix == ".m4a":
            try:
                from mutagen.mp4 import MP4

                audio_mp4 = MP4(path)
                if "\xa9lyr" in audio_mp4 and audio_mp4["\xa9lyr"]:
                    text = str(audio_mp4["\xa9lyr"][0]).strip()
                    if text:
                        is_synced = bool(re.search(r"\[\d{2}:\d{2}\.\d{2,3}\]", text))
                        return Lyrics(
                            synced=text if is_synced else None,
                            plain=text if not is_synced else None,
                        )
            except Exception:
                return None

        return None
    except Exception as e:
        logging.debug(f"Error reading lyrics from {path}: {e}")
        return None


def read_artwork(path: Path) -> AlbumArtwork | None:
    """Read embedded album artwork from an audio file."""
    try:
        suffix = path.suffix.lower()
        if suffix in (".mp3", ".wav"):
            try:
                if suffix == ".wav":
                    from mutagen.wave import WAVE

                    audio_wav = WAVE(path)
                    tag_values = audio_wav.tags.values() if audio_wav.tags else []
                else:
                    audio_id3 = ID3(path)
                    tag_values = audio_id3.values()
                for tag in tag_values:
                    if isinstance(tag, APIC):
                        return AlbumArtwork(
                            url="",
                            mime_type=getattr(tag, "mime", "image/jpeg"),
                            data=getattr(tag, "data", b""),
                        )
            except Exception:
                return None

        elif suffix in (".flac", ".ogg"):
            try:
                if suffix == ".ogg":
                    import base64

                    from mutagen.oggvorbis import OggVorbis

                    audio_ogg = OggVorbis(path)
                    pics = audio_ogg.get("metadata_block_picture", [])
                    if pics:
                        pic = Picture(base64.b64decode(pics[0]))
                        return AlbumArtwork(
                            url="",
                            mime_type=pic.mime,
                            data=pic.data,
                        )
                else:
                    audio_flac = FLAC(path)
                    if audio_flac.pictures:
                        pic = audio_flac.pictures[0]
                        return AlbumArtwork(
                            url="",
                            mime_type=pic.mime,
                            data=pic.data,
                        )
            except Exception:
                return None

        elif suffix == ".m4a":
            try:
                from mutagen.mp4 import MP4, MP4Cover

                audio_mp4 = MP4(path)
                if "covr" in audio_mp4 and audio_mp4["covr"]:
                    cover = audio_mp4["covr"][0]
                    mime = (
                        "image/png"
                        if getattr(cover, "imageformat", None) == MP4Cover.FORMAT_PNG
                        else "image/jpeg"
                    )
                    return AlbumArtwork(
                        url="",
                        mime_type=mime,
                        data=bytes(cover),
                    )
            except Exception:
                return None

        return None
    except Exception as e:
        logging.debug(f"Error reading artwork from {path}: {e}")
        return None


def _read_wav_riff_metadata(path: Path) -> TrackMetadata:
    """Read RIFF INFO chunk metadata from a WAV file."""
    try:
        from mutagen._riff import RiffFile

        with open(path, "rb") as fp:
            rf = RiffFile(fp)
            info: dict[str, str] = {}
            for c in rf.root.subchunks():
                if c.id == "LIST" and getattr(c, "name", None) == "INFO":
                    for sub in c.subchunks():
                        try:
                            val = (
                                sub.read()
                                .decode("utf-8", errors="replace")
                                .rstrip("\x00")
                                .strip()
                            )
                            if val:
                                info[sub.id] = val
                        except Exception:
                            pass
            if not info:
                return TrackMetadata()

            track_num = None
            if "ITRK" in info:
                trk_str = info["ITRK"].split("/")[0]
                try:
                    track_num = int(trk_str)
                except ValueError:
                    pass

            year_val = None
            if "ICRD" in info:
                try:
                    year_val = int(info["ICRD"][:4])
                except ValueError:
                    pass

            return TrackMetadata(
                title=info.get("INAM"),
                artist=info.get("IART"),
                album=info.get("IPRD"),
                genre=info.get("IGNR"),
                year=year_val,
                track_number=track_num,
            )
    except Exception:
        return TrackMetadata()


def read_metadata(path: Path) -> TrackMetadata:
    """Read embedded metadata from an audio file."""

    try:
        suffix = path.suffix.lower()
        if suffix == ".wav":
            audio = File(path)
            id3_meta = (
                _read_id3_metadata(audio.tags)
                if audio and audio.tags
                else TrackMetadata()
            )
            # If primary tags are missing from ID3, complement with RIFF INFO
            if not (id3_meta.title and id3_meta.artist and id3_meta.album):
                riff_meta = _read_wav_riff_metadata(path)
                return TrackMetadata(
                    title=id3_meta.title or riff_meta.title,
                    artist=id3_meta.artist or riff_meta.artist,
                    album=id3_meta.album or riff_meta.album,
                    genre=id3_meta.genre or riff_meta.genre,
                    year=(
                        id3_meta.year if id3_meta.year is not None else riff_meta.year
                    ),
                    track_number=(
                        id3_meta.track_number
                        if id3_meta.track_number is not None
                        else riff_meta.track_number
                    ),
                )
            return id3_meta

        audio = File(path)

        if audio is None or audio.tags is None:
            return TrackMetadata()

        if suffix == ".mp3":
            return _read_id3_metadata(audio.tags)

        if suffix in (".flac", ".ogg"):
            return _read_flac_metadata(audio.tags)

        if suffix == ".m4a":
            return _read_m4a_metadata(audio.tags)

        return TrackMetadata()

    except Exception as e:
        logging.error(f"Error reading metadata from {path}: {e}")
        return TrackMetadata()


def _read_id3_metadata(tags) -> TrackMetadata:
    return TrackMetadata(
        title=_get_tag(tags, "TIT2"),
        artist=_get_tag(tags, "TPE1"),
        album=_get_tag(tags, "TALB"),
        genre=_get_tag(tags, "TCON"),
        year=_get_year(tags, "TDRC"),
        track_number=_get_track_number(tags, "TRCK"),
    )


def _read_flac_metadata(tags) -> TrackMetadata:
    """Read metadata from FLAC/Vorbis comments."""

    return TrackMetadata(
        title=_get_tag(tags, "TITLE"),
        artist=_get_tag(tags, "ARTIST"),
        album=_get_tag(tags, "ALBUM"),
        genre=_get_tag(tags, "GENRE"),
        year=_get_year(tags, "DATE"),
        track_number=_get_track_number(tags, "TRACKNUMBER"),
    )


def _read_m4a_metadata(tags) -> TrackMetadata:
    """Read metadata from MP4/M4A tags."""
    if tags is None:
        return TrackMetadata()

    track_number = None
    if "trkn" in tags and tags["trkn"]:
        try:
            track_number = int(tags["trkn"][0][0])
        except (IndexError, TypeError, ValueError):
            pass

    return TrackMetadata(
        title=_get_tag(tags, "\xa9nam"),
        artist=_get_tag(tags, "\xa9ART"),
        album=_get_tag(tags, "\xa9alb"),
        genre=_get_tag(tags, "\xa9gen"),
        year=_get_year(tags, "\xa9day"),
        track_number=track_number,
    )


def _read_common_metadata(tags) -> TrackMetadata:
    return TrackMetadata(
        title=_get_tag(tags, "title"),
        artist=_get_tag(tags, "artist"),
        album=_get_tag(tags, "album"),
        genre=_get_tag(tags, "genre"),
        year=_get_year(tags, "date"),
        track_number=_get_track_number(tags, "track_number"),
    )


def _get_tag(tags, key: str) -> str | None:
    """Return a text value from a metadata tag."""

    value = tags.get(key)

    if not value:
        return None

    if isinstance(value, list):
        value = value[0]

    return str(value).lstrip("\ufeff")


def _get_year(tags, key: str) -> int | None:
    """Return the year from a metadata tag."""

    value = tags.get(key)

    if value is None:
        return None

    if isinstance(value, list):
        value = value[0]

    try:
        return int(str(value)[:4])
    except ValueError:
        return None


def _get_track_number(tags, key: str) -> int | None:
    """Return the track number from a metadata tag."""

    value = tags.get(key)

    if value is None:
        return None

    if isinstance(value, list):
        value = value[0]

    try:
        return int(str(value).split("/")[0])
    except ValueError:
        return None

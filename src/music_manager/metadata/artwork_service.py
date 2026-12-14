from pathlib import Path

from music_manager.metadata.cover_art_archive import CoverArtArchiveProvider
from music_manager.metadata.itunes import ITunesProvider
from music_manager.metadata.musicbrainz import MusicBrainzProvider
from music_manager.metadata.query import build_metadata_query
from music_manager.metadata.reader import read_artwork, read_metadata
from music_manager.metadata.writer import write_artwork
from music_manager.models.artwork import AlbumArtwork
from music_manager.models.musicbrainz import MusicBrainzResult
from music_manager.models.track import Track, TrackFile


def find_artwork(
    result: MusicBrainzResult,
    provider: CoverArtArchiveProvider,
) -> AlbumArtwork | None:
    """Find artwork for a MusicBrainz release."""
    if result.release_id:
        art = provider.lookup(result.release_id)
        if art is not None:
            return art

    # Check other releases associated with the recording
    for rid in getattr(result, "release_ids", ()):
        if rid != result.release_id:
            art = provider.lookup(rid)
            if art is not None:
                return art

    # Check release group if available
    release_group_id = getattr(result, "release_group_id", None)
    if release_group_id and hasattr(provider, "lookup_release_group"):
        art = provider.lookup_release_group(release_group_id)
        if art is not None:
            return art

    return None


def fetch_artwork_for_track(
    track: Track,
    mb_provider: MusicBrainzProvider | None = None,
    caa_provider: CoverArtArchiveProvider | None = None,
    itunes_provider: ITunesProvider | None = None,
) -> AlbumArtwork | None:
    """Fetch album artwork from MusicBrainz, Cover Art Archive, or iTunes fallback."""
    mb = mb_provider or MusicBrainzProvider()
    caa = caa_provider or CoverArtArchiveProvider()

    query = build_metadata_query(track)
    if not query.title:
        return None

    artwork = None
    mb_result = mb.lookup_result(query)
    if mb_result is not None and (mb_result.release_id or mb_result.release_ids):
        artwork = find_artwork(mb_result, caa)

    # Fall back to iTunes if Cover Art Archive did not have artwork
    if artwork is None and itunes_provider is not None:
        artwork = itunes_provider.lookup_artwork(query)

    return artwork


def apply_artwork_to_file(
    path: Path,
    artwork: AlbumArtwork,
) -> bool:
    """Apply/embed album artwork into a music file's metadata."""
    return write_artwork(path, artwork)


def fetch_and_apply_artwork(
    path: Path,
    force: bool = False,
    mb_provider: MusicBrainzProvider | None = None,
    caa_provider: CoverArtArchiveProvider | None = None,
    itunes_provider: ITunesProvider | None = None,
) -> AlbumArtwork | None:
    """Fetch album art from API and apply it directly to a music file's metadata.

    Parameters:
    - path: Path to the audio file (.mp3, .flac, or .m4a).
    - force: If False, preserves existing embedded artwork. If True, fetches
             and overwrites existing artwork.
    - mb_provider: Optional MusicBrainzProvider instance.
    - caa_provider: Optional CoverArtArchiveProvider instance.
    - itunes_provider: Optional ITunesProvider instance for fallback.

    Returns:
    - The AlbumArtwork applied, or None if no artwork was found or applied.
    """
    if not force:
        existing = read_artwork(path)
        if existing is not None:
            return existing

    metadata = read_metadata(path)
    track_file = TrackFile(
        path=path,
        filename=path.name,
        extension=path.suffix.lower(),
        size=path.stat().st_size if path.exists() else 0,
    )
    track = Track(file=track_file, metadata=metadata)

    artwork = fetch_artwork_for_track(
        track,
        mb_provider=mb_provider,
        caa_provider=caa_provider,
        itunes_provider=itunes_provider,
    )
    if artwork is None:
        return None

    success = apply_artwork_to_file(path, artwork)
    if success:
        return artwork

    return None

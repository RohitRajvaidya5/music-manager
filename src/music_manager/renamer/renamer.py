import os
from pathlib import Path

from music_manager.models.rename import RenameItem, RenameResult
from music_manager.models.track import Track
from music_manager.renamer.sanitizer import sanitize_filename


def generate_filename(
    track: Track,
    template: str = "{title}",
) -> str | None:
    """Generate a clean, sanitized music filename from track metadata.

    Supports template variables:
    - {artist}: Artist name (falls back to title only if artist is empty)
    - {title}: Track title
    - {album}: Album name
    - {track} / {track_number}: 2-digit track number (e.g. '01')
    """
    metadata = track.metadata
    if metadata is None or not metadata.title:
        return None

    clean_artist = sanitize_filename(metadata.artist) if metadata.artist else ""
    clean_title = sanitize_filename(metadata.title)
    clean_album = sanitize_filename(metadata.album) if metadata.album else ""
    track_int = metadata.track_number if metadata.track_number is not None else 0
    track_str = (
        f"{metadata.track_number:02d}" if metadata.track_number is not None else ""
    )

    if not clean_title:
        return None

    # If the template asks for {artist} but artist is missing, fall back to title
    if "{artist}" in template and not clean_artist:
        base_name = clean_title
    else:
        try:
            base_name = template.format(
                artist=clean_artist,
                title=clean_title,
                album=clean_album,
                track=track_int,
                track_number=track_int,
            )
        except (KeyError, ValueError):
            try:
                base_name = template.format(
                    artist=clean_artist,
                    title=clean_title,
                    album=clean_album,
                    track=track_str,
                    track_number=track_str,
                )
            except (KeyError, ValueError):
                # Fallback to standard "Title"
                base_name = clean_title

    base_name = sanitize_filename(base_name)
    if not base_name:
        return None

    extension = track.file.extension
    return f"{base_name}{extension}"


def plan_renames(
    tracks: list[Track],
    format_template: str = "{title}",
) -> tuple[list[RenameItem], RenameResult]:
    """Plan renames for a collection of tracks without modifying filesystem."""
    result = RenameResult(files_scanned=len(tracks))
    items = []

    planned_targets: set[Path] = set()

    for track in tracks:
        old_path = track.file.path
        new_filename = generate_filename(track, template=format_template)

        if not new_filename:
            items.append(
                RenameItem(
                    track=track,
                    old_path=old_path,
                    new_path=old_path,
                    old_filename=old_path.name,
                    new_filename=old_path.name,
                    changed=False,
                )
            )
            continue

        target_dir = old_path.parent
        new_path = target_dir / new_filename

        # If name is unchanged, record as unchanged
        if new_path.name == old_path.name:
            items.append(
                RenameItem(
                    track=track,
                    old_path=old_path,
                    new_path=old_path,
                    old_filename=old_path.name,
                    new_filename=new_path.name,
                    changed=False,
                )
            )
            continue

        # Handle potential collision with existing files or earlier planned renames
        stem = new_path.stem
        ext = new_path.suffix
        counter = 1
        while (
            new_path.exists() and new_path != old_path
        ) or new_path in planned_targets:
            new_filename = f"{stem} ({counter}){ext}"
            new_path = target_dir / new_filename
            counter += 1

        planned_targets.add(new_path)
        result.files_with_changes += 1

        items.append(
            RenameItem(
                track=track,
                old_path=old_path,
                new_path=new_path,
                old_filename=old_path.name,
                new_filename=new_path.name,
                changed=True,
            )
        )

    return items, result


def apply_rename(item: RenameItem) -> Path:
    """Safely apply a file rename on disk.

    Handles Windows case-preserving renames and cross-platform paths.
    """
    if not item.changed or item.old_path == item.new_path:
        return item.old_path

    if not item.old_path.exists():
        return item.old_path

    # On Windows, renaming with case changes only requires a temp step
    if (
        os.name == "nt"
        and item.old_path.resolve() == item.new_path.resolve()
        and item.old_path.name != item.new_path.name
    ):
        temp_path = item.old_path.with_name(f"__rename_tmp__{item.old_path.name}")
        item.old_path.rename(temp_path)
        temp_path.rename(item.new_path)
    else:
        item.old_path.rename(item.new_path)

    # Synchronize companion lyrics file (.lrc) if it exists
    old_lrc = item.old_path.with_suffix(".lrc")
    new_lrc = item.new_path.with_suffix(".lrc")
    if old_lrc.exists() and old_lrc != new_lrc:
        try:
            if (
                os.name == "nt"
                and old_lrc.resolve() == new_lrc.resolve()
                and old_lrc.name != new_lrc.name
            ):
                temp_lrc = old_lrc.with_name(f"__rename_tmp__{old_lrc.name}")
                old_lrc.rename(temp_lrc)
                temp_lrc.rename(new_lrc)
            else:
                old_lrc.rename(new_lrc)
        except Exception:
            pass

    return item.new_path


def rename_track_file(track: Track, new_filename: str) -> Path:
    """Rename a single track's file directly to a new filename."""
    target_dir = track.file.path.parent
    new_path = target_dir / new_filename
    item = RenameItem(
        track=track,
        old_path=track.file.path,
        new_path=new_path,
        old_filename=track.file.path.name,
        new_filename=new_filename,
        changed=(track.file.path.name != new_filename),
    )
    return apply_rename(item)

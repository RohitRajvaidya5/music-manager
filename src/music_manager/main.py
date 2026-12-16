import logging
from pathlib import Path

import typer

from music_manager import __version__
from music_manager.logging_config import setup_logging
from music_manager.metadata.artwork_service import (
    apply_artwork_to_file,
    fetch_artwork_for_track,
)
from music_manager.metadata.cover_art_archive import CoverArtArchiveProvider
from music_manager.metadata.fallback_lyrics import FallbackLyricsProvider
from music_manager.metadata.itunes import ITunesProvider
from music_manager.metadata.musicbrainz import MusicBrainzProvider
from music_manager.metadata.query import build_metadata_query
from music_manager.metadata.service import (
    apply_metadata_changes,
    enrich_tracks,
)
from music_manager.metadata.writer import write_lyrics
from music_manager.models.track import TrackFile
from music_manager.music_downloader.downloader import download_music as download_audio
from music_manager.renamer import (
    apply_rename,
    generate_filename,
    plan_renames,
    rename_track_file,
)
from music_manager.scanner import (
    SUPPORTED_EXTENSIONS,
    scan_directory,
    scan_file,
)
from music_manager.scanner.scanner import build_tracks

app = typer.Typer(
    name="music-manager",
    help="Identify, enrich, and organize music metadata.",
    no_args_is_help=True,
)

logger = logging.getLogger(__name__)


def validate_directory(directory: Path) -> None:
    """Validate that the target directory exists and is a directory."""
    if not directory.exists():
        typer.secho(
            f"Error: Directory does not exist: {directory}",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)
    if not directory.is_dir():
        typer.secho(
            f"Error: Path is not a directory: {directory}",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)


def validate_path(path: Path) -> None:
    """Validate that target path exists and is a supported audio file or directory."""
    if not path.exists():
        if path.suffix:
            typer.secho(
                f"Error: File does not exist: {path}",
                fg=typer.colors.RED,
                err=True,
            )
        else:
            typer.secho(
                f"Error: Directory does not exist: {path}",
                fg=typer.colors.RED,
                err=True,
            )
        raise typer.Exit(code=1)

    if path.is_file():
        extension = path.suffix.lower()
        if extension not in SUPPORTED_EXTENSIONS:
            supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
            typer.secho(
                f"Error: Unsupported audio format '{extension}'. "
                f"Supported: {supported}",
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(code=1)
    elif not path.is_dir():
        typer.secho(
            f"Error: Path is neither a regular file nor a directory: {path}",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)


def get_track_files(path: Path) -> list[TrackFile]:
    """Retrieve TrackFile list from either a single audio file or directory."""
    if path.is_file():
        return [scan_file(path)]
    return scan_directory(path)


@app.callback()
def app_callback() -> None:
    """Initialize CLI environment and logging."""
    setup_logging()


@app.command()
def version() -> None:
    """Show the application version."""
    logger.info("Checking application version.")
    print(f"Music Metadata Manager v{__version__}")


@app.command()
def scan(path: Path) -> None:
    """Scan a music file or directory for music files."""
    validate_path(path)

    files = get_track_files(path)
    tracks = build_tracks(files)

    print(f"Found {len(tracks)} music files.")

    for track in tracks:
        print(f"\nFile: {track.file.filename}")

        if track.metadata:
            print(f"Title: {track.metadata.title}")
            print(f"Artist: {track.metadata.artist}")
            print(f"Album: {track.metadata.album}")
            print(f"Year: {track.metadata.year}")
            print(f"Track Number: {track.metadata.track_number}")
            artwork_status = "Present" if track.artwork else "None"
            print(f"Artwork: {artwork_status}")
            lyrics_status = (
                "Synced (LRC)"
                if track.lyrics and track.lyrics.is_synced
                else ("Plain" if track.lyrics else "None")
            )
            print(f"Lyrics: {lyrics_status}")
            print()
        else:
            print("No metadata found.")


@app.command()
def enrich(
    path: Path,
    yes: bool = typer.Option(
        False,
        "--yes",
        help="Apply all metadata changes without asking for confirmation.",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show metadata changes without modifying files.",
    ),
    rename: bool = typer.Option(
        False,
        "--rename",
        help="Also rename files using their enriched metadata.",
    ),
    force_artwork: bool = typer.Option(
        False,
        "--force-artwork",
        help="Fetch and replace album art from API even if file already has artwork.",
    ),
    lyrics: bool = typer.Option(
        False,
        "--lyrics",
        help=(
            "Also fetch and embed synchronized (LRC) or plain lyrics from LRCLIB "
            "with Lyricsify fallback."
        ),
    ),
    force_lyrics: bool = typer.Option(
        False,
        "--force-lyrics",
        help="Fetch and replace lyrics even if file already has lyrics.",
    ),
    save_lrc: bool = typer.Option(
        False,
        "--save-lrc",
        help="Also save a companion .lrc file alongside the song.",
    ),
    all_command: bool = typer.Option(
        False,
        "--all-command",
        help="Run each command (enrich, art, lyrics, rename) one by one with --yes.",
    ),
) -> None:
    """Enrich missing music metadata using MusicBrainz, iTunes, and LRCLIB."""

    validate_path(path)

    if all_command:
        run_all_commands(
            path=path,
            yes=yes or (not dry_run),
            dry_run=dry_run,
            force_artwork=force_artwork,
            force_lyrics=force_lyrics,
            save_lrc=save_lrc,
        )
        return

    track_files = get_track_files(path)
    tracks = build_tracks(track_files)

    provider = MusicBrainzProvider(rate_limit_delay=0.5)
    artwork_provider = CoverArtArchiveProvider()
    itunes_provider = ITunesProvider()
    lyrics_provider = FallbackLyricsProvider() if lyrics else None

    items, result = enrich_tracks(
        tracks,
        provider,
        artwork_provider=artwork_provider,
        force_artwork=force_artwork,
        itunes_provider=itunes_provider,
        lyrics_provider=lyrics_provider,
        force_lyrics=force_lyrics,
    )

    files_renamed = 0

    for item in items:
        print(f"\nFile: {item.enriched.file.filename}")

        proposed_name = generate_filename(item.enriched) if rename else None
        has_rename = (
            proposed_name is not None and proposed_name != item.enriched.file.filename
        )

        if not item.changes and not has_rename:
            print("No metadata changes.")
            continue

        print("Changes:")

        for field, (old_value, new_value) in item.changes.items():
            print(f"  {field}:")
            print(f"    {old_value} -> {new_value}")

        if has_rename:
            print("  filename:")
            print(f"    {item.enriched.file.filename} -> {proposed_name}")

        if dry_run:
            print("Dry run: no changes written.")
            continue

        if yes:
            apply = True
        else:
            apply = typer.confirm(
                "Apply these changes?",
                default=False,
            )

        if not apply:
            print("Skipped.")
            result.files_skipped += 1
            continue

        metadata = item.enriched.metadata
        if metadata is None:
            print("Skipped: no metadata available.")
            result.files_skipped += 1
            continue

        try:
            if save_lrc:
                apply_metadata_changes(item, save_lrc_file=True)
            else:
                apply_metadata_changes(item)

            if has_rename and proposed_name:
                rename_track_file(item.enriched, proposed_name)
                files_renamed += 1

            print("Updated successfully.")
            result.files_updated += 1
        except Exception as exc:
            logger.error("Failed to update %s: %s", item.enriched.file.filename, exc)
            print(f"Error: Failed to update {item.enriched.file.filename}: {exc}")
            result.files_skipped += 1

    print("\n" + "=" * 40)
    print("Enrichment complete.")
    print("=" * 40)
    print(f"Files scanned:       {result.files_scanned}")
    print(f"Files with changes:  {result.files_with_changes}")
    print(f"Files updated:       {result.files_updated}")
    if rename:
        print(f"Files renamed:       {files_renamed}")
    print(f"Files skipped:       {result.files_skipped}")
    print(f"Metadata changes:    {result.total_changes}")


@app.command()
def artwork(
    path: Path,
    force: bool = typer.Option(
        False,
        "--force",
        help="Fetch and overwrite album art even if file already has artwork.",
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        help="Apply all artwork changes without asking for confirmation.",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show proposed artwork without modifying files.",
    ),
) -> None:
    """Fetch album art from API and apply directly to music files."""
    validate_path(path)

    track_files = get_track_files(path)
    tracks = build_tracks(track_files)

    mb_provider = MusicBrainzProvider(rate_limit_delay=0.5)
    caa_provider = CoverArtArchiveProvider()
    itunes_provider = ITunesProvider()

    files_scanned = len(tracks)
    files_with_art = 0
    files_updated = 0
    files_skipped = 0

    for track in tracks:
        if not force and track.artwork is not None:
            continue

        art = fetch_artwork_for_track(
            track,
            mb_provider=mb_provider,
            caa_provider=caa_provider,
            itunes_provider=itunes_provider,
        )
        if art is None:
            continue

        files_with_art += 1
        print(f"\nFile: {track.file.filename}")
        print(f"  Artwork found: {art.url}")

        if dry_run:
            print("Dry run: no changes written.")
            continue

        if yes:
            apply = True
        else:
            apply = typer.confirm(
                "Apply this artwork?",
                default=False,
            )

        if not apply:
            print("Skipped.")
            files_skipped += 1
            continue

        try:
            success = apply_artwork_to_file(track.file.path, art)
            if success:
                print("Updated artwork successfully.")
                files_updated += 1
            else:
                print("Failed to download or apply artwork.")
                files_skipped += 1
        except Exception as exc:
            logger.error("Failed applying artwork to %s: %s", track.file.filename, exc)
            print(f"Error applying artwork to {track.file.filename}: {exc}")
            files_skipped += 1

    print("\n" + "=" * 40)
    print("Artwork processing complete.")
    print("=" * 40)
    print(f"Files scanned:       {files_scanned}")
    print(f"Files with artwork:  {files_with_art}")
    print(f"Files updated:       {files_updated}")
    print(f"Files skipped:       {files_skipped}")


@app.command()
def rename(
    path: Path,
    format: str = typer.Option(
        "{title}",
        "--format",
        "-f",
        help="Format template for new filenames, e.g. '{title}'",
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        help="Apply all file renames without asking for confirmation.",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show proposed renames without modifying files.",
    ),
) -> None:
    """Rename music files using their metadata."""
    validate_path(path)

    track_files = get_track_files(path)
    tracks = build_tracks(track_files)

    items, result = plan_renames(tracks, format_template=format)

    for item in items:
        if not item.changed:
            continue

        print(f"\nFile: {item.old_filename}")
        print(f"  Proposed rename: {item.old_filename} -> {item.new_filename}")

        if dry_run:
            print("Dry run: no changes written.")
            continue

        if yes:
            apply = True
        else:
            apply = typer.confirm(
                "Apply this rename?",
                default=False,
            )

        if not apply:
            print("Skipped.")
            result.files_skipped += 1
            continue

        try:
            apply_rename(item)
            print("Renamed successfully.")
            result.files_renamed += 1
        except Exception as exc:
            logger.error("Failed to rename %s: %s", item.old_filename, exc)
            print(f"Error renaming {item.old_filename}: {exc}")
            result.files_skipped += 1

    print("\n" + "=" * 40)
    print("Renaming complete.")
    print("=" * 40)
    print(f"Files scanned:       {result.files_scanned}")
    print(f"Files with changes:  {result.files_with_changes}")
    print(f"Files renamed:       {result.files_renamed}")
    print(f"Files skipped:       {result.files_skipped}")


@app.command()
def lyrics(
    path: Path,
    force: bool = typer.Option(
        False,
        "--force",
        help="Fetch and overwrite lyrics even if file already has them.",
    ),
    save_lrc: bool = typer.Option(
        False,
        "--save-lrc",
        help="Also save a companion .lrc file next to the song.",
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        help="Apply all lyrics changes without asking for confirmation.",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show proposed lyrics without modifying files.",
    ),
) -> None:
    """Fetch synchronized (LRC) or plain lyrics and embed into files."""
    validate_path(path)

    track_files = get_track_files(path)
    tracks = build_tracks(track_files)

    provider = FallbackLyricsProvider()

    files_scanned = len(tracks)
    files_with_lyrics = 0
    files_updated = 0
    files_skipped = 0

    for track in tracks:
        if not force and track.lyrics is not None:
            continue

        query = build_metadata_query(track)
        if not query.title:
            continue

        lyrics_obj = provider.lookup(query)
        if lyrics_obj is None or not lyrics_obj.text:
            continue

        files_with_lyrics += 1
        lyrics_type = "Synced (LRC)" if lyrics_obj.is_synced else "Plain Text"
        print(f"\nFile: {track.file.filename}")
        print(f"  Lyrics found: {lyrics_type}")

        if dry_run:
            print("Dry run: no changes written.")
            continue

        if yes:
            apply = True
        else:
            apply = typer.confirm(
                f"Apply {lyrics_type} lyrics?",
                default=False,
            )

        if not apply:
            print("Skipped.")
            files_skipped += 1
            continue

        try:
            success = write_lyrics(track.file.path, lyrics_obj, save_lrc_file=save_lrc)
            if success:
                print("Updated lyrics successfully.")
                files_updated += 1
            else:
                print("Failed to apply lyrics.")
                files_skipped += 1
        except Exception as exc:
            logger.error("Failed applying lyrics to %s: %s", track.file.filename, exc)
            print(f"Error applying lyrics to {track.file.filename}: {exc}")
            files_skipped += 1

    print("\n" + "=" * 40)
    print("Lyrics processing complete.")
    print("=" * 40)
    print(f"Files scanned:       {files_scanned}")
    print(f"Files with lyrics:   {files_with_lyrics}")
    print(f"Files updated:       {files_updated}")
    print(f"Files skipped:       {files_skipped}")


@app.command(name="download-music")
def download_music(
    url: str,
    output_dir: Path = typer.Option(
        Path("downloads"), "--output-dir", "-o", help="Directory for downloaded audio."
    ),
) -> None:
    """Download audio from a URL as a 192 kbps MP3."""
    try:
        files = download_audio(url, output_dir)
    except Exception as exc:
        typer.secho(f"Error downloading audio: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if not files:
        print("No audio files were downloaded.")
        return
    for file in files:
        print(f"Downloaded: {file}")


def run_all_commands(
    path: Path | None = None,
    directory: Path | None = None,
    yes: bool = True,
    dry_run: bool = False,
    format: str = "{title}",
    force_artwork: bool = False,
    force_lyrics: bool = False,
    save_lrc: bool = False,
    download_url: str | None = None,
) -> None:
    """Run each command (enrich, artwork, lyrics, rename) one by one with --yes flag."""
    target = path if path is not None else directory
    if target is None:
        raise ValueError("A path or directory must be specified.")

    if download_url is None:
        validate_path(target)
    effective_yes = False if dry_run else yes
    mode_str = "--dry-run" if dry_run else ("--yes" if effective_yes else "interactive")
    target_type = "URL download" if download_url else ("File" if target.is_file() else "Directory")

    print("\n" + "=" * 60)
    print(f"ALL-COMMAND: Running each command one by one ({mode_str})")
    print(f"Target {target_type}: {target}")
    print("=" * 60)

    if download_url:
        print(f"\n>>> [0/4] Downloading audio from: {download_url}")
        try:
            downloaded = download_audio(download_url, target)
        except Exception as exc:
            typer.secho(f"Error downloading audio: {exc}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1) from exc
        if not downloaded:
            print("No audio files were downloaded; pipeline stopped.")
            return
        targets = downloaded
    else:
        targets = [target]

    for pipeline_target in targets:
        print(f"\nProcessing: {pipeline_target}")
        print(f"\n>>> [1/4] Running: enrich ({mode_str})")
        enrich(
            path=pipeline_target,
            yes=effective_yes,
            dry_run=dry_run,
            rename=False,
            force_artwork=force_artwork,
            lyrics=False,
            force_lyrics=force_lyrics,
            save_lrc=save_lrc,
            all_command=False,
        )

        print(f"\n>>> [2/4] Running: artwork ({mode_str})")
        artwork(path=pipeline_target, force=force_artwork, yes=effective_yes, dry_run=dry_run)

        print(f"\n>>> [3/4] Running: lyrics ({mode_str})")
        lyrics(path=pipeline_target, force=force_lyrics, save_lrc=save_lrc, yes=effective_yes, dry_run=dry_run)

        print(f"\n>>> [4/4] Running: rename ({mode_str})")
        rename(path=pipeline_target, format=format, yes=effective_yes, dry_run=dry_run)

    print("\n" + "=" * 60)
    print("ALL-COMMAND: All commands completed.")
    print("=" * 60)


@app.command(name="all-command")
@app.command(name="all_command", hidden=True)
def all_command(
    path: str,
    yes: bool = typer.Option(
        True,
        "--yes/--interactive",
        help="Apply all changes without asking for confirmation (default: True).",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show proposed changes across all commands without modifying files.",
    ),
    format: str = typer.Option(
        "{title}",
        "--format",
        "-f",
        help="Format template for new filenames in the rename step, e.g. '{title}'",
    ),
    force_artwork: bool = typer.Option(
        False,
        "--force-artwork",
        help="Fetch and overwrite album art even if file already has artwork.",
    ),
    force_lyrics: bool = typer.Option(
        False,
        "--force-lyrics",
        help="Fetch and overwrite lyrics even if file already has lyrics.",
    ),
    save_lrc: bool = typer.Option(
        False,
        "--save-lrc",
        help="Also save companion .lrc file alongside songs during lyrics step.",
    ),
    output_dir: Path = typer.Option(
        Path("downloads"), "--output-dir", "-o", help="Download directory when using --download."
    ),
) -> None:
    """Run each command (enrich, artwork, lyrics, rename) one by one with --yes flag.

    Ideal for songs missing metadata, album art, and lyrics.
    """
    download = path.startswith(("http://", "https://"))
    target = Path(output_dir) if download else Path(path)
    run_all_commands(
        path=target,
        yes=yes,
        dry_run=dry_run,
        format=format,
        force_artwork=force_artwork,
        force_lyrics=force_lyrics,
        save_lrc=save_lrc,
        download_url=path if download else None,
    )


def main() -> None:
    setup_logging()
    app()


if __name__ == "__main__":
    main()

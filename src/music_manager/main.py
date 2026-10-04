import logging
from pathlib import Path

import typer

from music_manager.logging_config import setup_logging
from music_manager.metadata.musicbrainz import MusicBrainzProvider
from music_manager.metadata.service import (
    apply_metadata_changes,
    enrich_tracks,
)
from music_manager.scanner import scan_directory
from music_manager.scanner.scanner import build_tracks

app = typer.Typer(
    name="music-manager",
    help="Identify, enrich, and organize music metadata.",
    no_args_is_help=True,
)

logger = logging.getLogger(__name__)


@app.command()
def version() -> None:
    """Show the application version."""
    logger.info("Checking application version.")
    print("Music Metadata Manager v0.1.0")


@app.command()
def scan(directory: Path) -> None:
    """Scan a directory for music files."""

    tracks = scan_directory(directory)
    tracks = build_tracks(tracks)

    print(f"Found {len(tracks)} music files.")

    for track in tracks:
        print(f"\nFile: {track.file.filename}")

        if track.metadata:
            print(f"Title: {track.metadata.title}")
            print(f"Artist: {track.metadata.artist}")
            print(f"Album: {track.metadata.album}")
            print(f"Year: {track.metadata.year}")
            print(f"Track Number: {track.metadata.track_number}")
            print()
        else:
            print("No metadata found.")


@app.command()
def enrich(
    directory: Path,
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
) -> None:
    """Enrich missing music metadata using MusicBrainz."""

    track_files = scan_directory(directory)
    tracks = build_tracks(track_files)

    provider = MusicBrainzProvider()

    items, result = enrich_tracks(
        tracks,
        provider,
    )

    for item in items:
        print(f"\nFile: {item.enriched.file.filename}")

        if not item.changes:
            print("No metadata changes.")
            continue

        print("Changes:")

        for field, (old_value, new_value) in item.changes.items():
            print(f"  {field}:")
            print(f"    {old_value} -> {new_value}")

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

        apply_metadata_changes(item)

        print("Updated successfully.")
        result.files_updated += 1

    print("\n" + "=" * 40)
    print("Enrichment complete.")
    print("=" * 40)
    print(f"Files scanned:       {result.files_scanned}")
    print(f"Files with changes:  {result.files_with_changes}")
    print(f"Files updated:       {result.files_updated}")
    print(f"Files skipped:       {result.files_skipped}")
    print(f"Metadata changes:    {result.total_changes}")


def main() -> None:
    setup_logging()
    app()


if __name__ == "__main__":
    main()

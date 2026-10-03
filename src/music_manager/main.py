import logging
from pathlib import Path

import typer

from music_manager.logging_config import setup_logging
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

    # extension_counts = count_extensions(tracks)

    # print(f"Found {len(tracks)} music files.")

    # for extension, count in extension_counts.items():
    #     print(f"{extension}: {count}")


def main() -> None:
    setup_logging()
    app()


if __name__ == "__main__":
    main()

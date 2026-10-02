import logging
from pathlib import Path

import typer

from music_manager.logging_config import setup_logging
from music_manager.scanner import scan_directory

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
def scan(directory: str) -> None:
    """Scan a directory for music files."""

    tracks = scan_directory(Path(directory))
    print(f"Found {len(tracks)} music files in {directory}")

    for track in tracks:
        print(f"{track.filename} | {track.extension} | {track.size} bytes")


def main() -> None:
    setup_logging()
    app()


if __name__ == "__main__":
    main()

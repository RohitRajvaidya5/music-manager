import logging
from pathlib import Path

import typer

from music_manager.logging_config import setup_logging
from music_manager.scanner import count_extensions, scan_directory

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

    extension_counts = count_extensions(tracks)

    print(f"Found {len(tracks)} music files.")

    for extension, count in extension_counts.items():
        print(f"{extension}: {count}")

def main() -> None:
    setup_logging()
    app()


if __name__ == "__main__":
    main()

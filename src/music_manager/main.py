import logging
from pathlib import Path

from music_manager.scanner import scan_directory
import typer

from music_manager.logging_config import setup_logging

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
    files = scan_directory(Path(directory))
    print(f"Found {len(files)} music files in {directory}")

def main() -> None:
    setup_logging()
    app()

if __name__ == "__main__":
    main()

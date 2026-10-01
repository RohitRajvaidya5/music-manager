import logging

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
def scan() -> None:
    """Scan a directory for music files."""
    print("Scanner not implemented yet.")

def main() -> None:
    setup_logging()
    app()


if __name__ == "__main__":
    main()

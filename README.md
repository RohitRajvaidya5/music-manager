# Music Metadata Manager

A Python CLI application for identifying, enriching, and organizing music metadata.

## Planned Features

- Read existing audio metadata
- Parse song information from filenames
- Identify songs using MusicBrainz and AcoustID
- Fetch verified metadata
- Download album artwork
- Embed album artwork
- Fetch plain and synchronized lyrics
- Embed lyrics
- Safely update audio metadata
- Create backups before modification
- Generate processing reports

## Supported Formats

Planned support:

- MP3
- FLAC
- M4A
- OGG
- WAV

## Development

This project uses:

- Python 3.12
- uv
- Ruff
- pytest

Run the CLI:

```bash
uv run music-manager --help

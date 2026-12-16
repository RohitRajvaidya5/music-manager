# Music Metadata Manager

A Python CLI application for identifying, enriching, and organizing music metadata, album artwork, and file names.

Music Metadata Manager scans audio collections, inspects embedded metadata, queries external databases (MusicBrainz and the Cover Art Archive) to fill in missing information, previews differences safely, writes verified tags and album artwork directly back to your audio files, and renames music files into clean, consistent names.

---

## Features

- **Flexible Audio Scanner**: Works seamlessly on either an individual music file (e.g. `song.mp3`) or an entire directory recursively, supporting `.mp3`, `.flac`, `.m4a`, `.ogg`, and `.wav`.
- **Local Metadata Extraction**: Reads existing tags (Title, Artist, Album, Genre, Year, Track Number, Artwork) using Mutagen. Handles missing or malformed tags gracefully.
- **MusicBrainz Integration**: Resolves recordings by title and artist, extracting release titles, release dates, track numbers, and MusicBrainz Release IDs.
- **Cover Art Archive Integration**: Uses MusicBrainz Release IDs to fetch front cover artwork from the Cover Art Archive.
- **Safe Metadata Merging**: Enriches missing fields without overwriting your existing metadata.
- **Tag & Artwork Embedding**: Writes updated metadata and embeds front cover artwork directly into audio files (ID3 `APIC` tags for MP3, Vorbis `Picture` blocks for FLAC).
- **Proper File Renamer**:
  - Automatically renames files using clean, consistent metadata (e.g. `Title.mp3`).
  - Cross-platform filename sanitization (handles forbidden Windows/POSIX characters like `\ / : * ? " < > |`).
  - Configurable format template (`--format "{title}"`, `"{artist} - {title}"`, `"{track:02d} - {title}"`, etc.).
  - Automatic collision prevention (appends `(1)`, `(2)` if a target file already exists).
- **Interactive & Safe Workflow**:
  - Clear difference preview showing exact field changes and artwork URL before writing.
  - Per-track confirmation prompt to skip or apply changes.
  - `--dry-run` flag to test changes without modifying files.
  - `--yes` flag for non-interactive / automated enrichment and renaming.
  - Complete execution summary report.

---

## Architecture & Workflow

```text
                Music Manager
                     │
                     ▼
              Scan directory
                     │
                     ▼
               Read metadata
                     │
                     ▼
          Missing metadata?
             /           \
           No             Yes
           │               │
           │               ▼
           │          MusicBrainz
           │               │
           │               ├── Metadata
           │               │
           │               └── Release ID
           │                       │
           │                       ▼
           │                Cover Art Archive
           │                       │
           │                       ▼
           │                    Artwork
           │
           └──────────────┬──────────────┘
                          ▼
                  Show differences
                          │
                    --dry-run?
                     /       \
                   Yes        No
                   │           │
                   │       Confirm / --yes
                   │           │
                   │           ▼
                   │      Write metadata
                   │      & embed artwork
                   │           │
                   │     [--rename?]
                   │           │
                   │           ▼
                   │      Rename file
                   │
                   └───────────┘
```

---

## Installation & Setup

### Install via pip (PyPI)

```bash
pip install music-metadata-manager
```

### Install from Source

This project uses [uv](https://docs.astral.sh/uv/) for Python packaging and dependency management.

```bash
# Clone the repository
git clone <repository-url>
cd "Music Manager"

# Sync dependencies with uv
uv sync
```

---

## CLI Usage

The CLI is available directly as `music_manager` (or `music-manager`). All commands accept either a **directory path** or a **single audio file path** (e.g. `.mp3`, `.flac`, `.m4a`, `.ogg`, `.wav`).

### 1. View Version

Display the application version:

```bash
music_manager version
```

### 2. Scan a Directory or Single File

Inspect a directory or a single audio file and display existing metadata:

```bash
# Scan an entire directory:
uv run music-manager scan ./path/to/music

# Scan a single audio file:
uv run music-manager scan ./path/to/song.mp3
```

Example output:

```text
Found 1 music files.

File: A Man Without Love.mp3
Title: A Man Without Love
Artist: Engelbert Humperdinck
Album: None
Year: None
Track Number: None
Artwork: None
```

### 3. Enrich Metadata & Artwork

Enrich tracks with missing metadata and artwork using MusicBrainz and the Cover Art Archive (works on a directory or a single file):

#### Interactive Mode (Default)

Prompts for confirmation before applying changes to each track:

```bash
uv run music-manager enrich ./path/to/music
# Or for a single file:
uv run music-manager enrich ./path/to/song.mp3
```

#### Dry-Run Mode

Preview proposed changes without writing anything to disk:

```bash
uv run music-manager enrich ./path/to/music --dry-run
# Or for a single file:
uv run music-manager enrich ./path/to/song.mp3 --dry-run
```

#### Automatic Mode

Apply all detected changes without asking for confirmation:

```bash
uv run music-manager enrich ./path/to/music --yes
# Or for a single file:
uv run music-manager enrich ./path/to/song.mp3 --yes
```

#### Enrich and Rename Together

Pass `--rename` to enrich tags, embed artwork, and rename the file to an appropriate music name in a single command:

```bash
uv run music-manager enrich ./path/to/music --yes --rename
# Or for a single file:
uv run music-manager enrich ./path/to/song.mp3 --yes --rename
```

Example enrichment output:

```text
File: A Man Without Love(MP3_320K).mp3
Changes:
  album:
    None -> A Man Without Love
  year:
    None -> 1968
  track_number:
    None -> 1
  artwork:
    None -> https://coverartarchive.org/release/89473fc2-cb94-4492-b2cd-26ecbdf2a332/front-large.jpg
  filename:
    A Man Without Love(MP3_320K).mp3 -> Engelbert Humperdinck - A Man Without Love.mp3

Apply these changes? [y/N]: y
Updated successfully.

========================================
Enrichment complete.
========================================
Files scanned:       1
Files with changes:  1
Files updated:       1
Files renamed:       1
Files skipped:       0
Metadata changes:    4
```

### 4. Fetch & Apply Album Artwork

Specifically fetch album cover art from the Cover Art Archive API and embed it directly into your audio files:

```bash
# Preview artwork to be fetched
uv run music-manager artwork ./path/to/music --dry-run

# Interactively confirm artwork application
uv run music-manager artwork ./path/to/music

# Apply artwork automatically
uv run music-manager artwork ./path/to/music --yes

# Overwrite existing artwork with fresh API art
uv run music-manager artwork ./path/to/music --yes --force
```

### 5. Rename Files

Rename audio files in a directory using their metadata tags into clean, appropriate filenames:

#### Default Format (`{title}`)

```bash
# Preview proposed renames
uv run music-manager rename ./path/to/music --dry-run

# Apply renames with confirmation
uv run music-manager rename ./path/to/music

# Apply renames automatically
uv run music-manager rename ./path/to/music --yes
```

#### Custom Format

Use the `--format` (`-f`) option to specify custom naming templates:

```bash
# Name by Artist and Title: "Artist - Song Title.mp3"
uv run music-manager rename ./path/to/music --format "{artist} - {title}" --yes

# Name by Track Number and Title: "01 - Song Title.mp3"
uv run music-manager rename ./path/to/music --format "{track:02d} - {title}" --yes

# Name by Artist, Album, and Title: "Artist - Album - Song Title.mp3"
uv run music-manager rename ./path/to/music --format "{artist} - {album} - {title}" --yes
```

Example rename output:

```text
File: A Man Without Love(MP3_320K).mp3
  Proposed rename: A Man Without Love(MP3_320K).mp3 -> Engelbert Humperdinck - A Man Without Love.mp3

Apply this rename? [y/N]: y
Renamed successfully.

========================================
Renaming complete.
========================================
Files scanned:       1
Files with changes:  1
Files renamed:       1
Files skipped:       0
```

### 6. Fetch & Apply Synchronized / Plain Lyrics

Fetch synchronized (`.lrc`) or plain text lyrics from LRCLIB and embed them directly into audio files:

- **Language Validation**: Ensures retrieved lyrics are in **English** or **Hindi** (supporting both Devanagari script and Romanized Hindi / Hinglish).
- **Lyricsify Fallback**: If lyrics are not found or are in a different language, queries [Lyricsify.com](https://www.lyricsify.com) for synchronized LRC lyrics.
- **Graceful Protection Handling**: If Lyricsify requests are blocked by Cloudflare (HTTP 403), requests fail gracefully without interrupting processing. You can optionally supply your browser session via `LYRICSIFY_COOKIE` and `LYRICSIFY_USER_AGENT` environment variables.

```bash
# Preview lyrics to be fetched
uv run music-manager lyrics ./path/to/music --dry-run

# Interactively confirm lyrics embedding
uv run music-manager lyrics ./path/to/music

# Apply lyrics automatically
uv run music-manager lyrics ./path/to/music --yes

# Apply lyrics and also save companion .lrc files (e.g. Song.mp3 + Song.lrc)
uv run music-manager lyrics ./path/to/music --yes --save-lrc

# Force overwrite existing lyrics
uv run music-manager lyrics ./path/to/music --yes --force
```

### 7. All-in-One Enrichment (Metadata, Art, & Lyrics)

Enrich metadata, cover artwork, and lyrics in a single pass:

```bash
uv run music-manager enrich ./path/to/music --force-artwork --lyrics --yes
```

### 8. Run All Commands Sequentially (`all-command`)

For songs missing metadata, album artwork, and lyrics, the `all-command` executes each pipeline step (`enrich`, `artwork`, `lyrics`, `rename`) one by one automatically with `--yes`:

```bash
# Download a URL as MP3:
uv run music-manager download-music "https://www.youtube.com/watch?v=VIDEO_ID" --output-dir ./downloads

# Run all commands sequentially with --yes flag automatically:
uv run music-manager all-command ./path/to/music

# A URL is downloaded to ./downloads, then the pipeline runs on the downloaded audio:
uv run music-manager all-command "https://www.youtube.com/watch?v=VIDEO_ID" --output-dir ./downloads --yes

# Preview all changes across all commands without modifying files:
uv run music-manager all-command ./path/to/music --dry-run

# Run with custom renaming format and force overwrite options:
uv run music-manager all-command ./path/to/music --format "{artist} - {title}" --force-artwork --force-lyrics

# Alternatively, run via the --all-command flag on the enrich command:
uv run music-manager enrich ./path/to/music --all-command
```

Sequential execution pipeline:
1. If PATH is a URL, it is downloaded as an MP3 into the output directory; subsequent steps process each downloaded file. Local paths continue to be processed directly.
2. `enrich`: Fetches and writes missing metadata (Album, Year, Track Number) and cover art.
3. `artwork`: Ensures cover art is fetched and embedded into audio files.
4. `lyrics`: Resolves and embeds synchronized (LRC) or plain lyrics from LRCLIB.
5. `rename`: Renames audio files to clean, consistent names using the enriched tags.

---

## Deployment & Distribution

### 1. Standalone CLI Tool Installation (pipx / uv)

Install directly into an isolated environment as a system-wide CLI command:

```bash
# Using pipx (recommended)
pipx install .

# Using uv
uv tool install .
```

After installation, invoke the command directly anywhere:
```bash
music-manager scan ~/Music
```

### 2. Build Wheel & Tarball Distributions

```bash
uv build
```

This generates `dist/music_manager-0.1.0-py3-none-any.whl` and `dist/music_manager-0.1.0.tar.gz`.

### 3. Docker Deployment

A production-ready multi-stage `Dockerfile` is provided:

```bash
# Build the Docker image
docker build -t music-manager .

# Run scan on a mounted music directory
docker run --rm -v /path/to/music:/music music-manager scan /music

# Run enrich with volume mount
docker run --rm -v /path/to/music:/music music-manager enrich /music --yes --force-artwork --lyrics
```

---

## Supported Formats

| Format | Extension | Metadata Reading | Metadata Writing | Artwork Embedding | Lyrics (Synced/Plain) | File Renaming |
|---|---|---|---|---|---|---|
| MP3 | `.mp3` | ID3v2.3 / ID3v2.4 | ID3v2.4 | APIC Frame | USLT / .lrc | Yes |
| FLAC | `.flac` | Vorbis comments | Vorbis comments | Picture Block | LYRICS / .lrc | Yes |
| M4A | `.m4a` | MP4 tags | MP4 tags | covr Atom | ©lyr / .lrc | Yes |
| OGG | `.ogg` | Vorbis comments | - | - | - | Yes |
| WAV | `.wav` | RIFF / ID3 chunk | - | - | - | Yes |

---

## Python Library Usage

You can use `music_manager` as a Python module in your own applications:

```python
from pathlib import Path
from music_manager import (
    scan_path,
    scan_file,
    scan_directory,
    read_metadata,
    write_metadata,
    enrich_tracks,
    MusicBrainzProvider,
    CoverArtArchiveProvider,
    ITunesProvider,
    LrcLibProvider,
    plan_renames,
    apply_rename,
    TrackMetadata,
)

# 1. Discover audio files (supports both directories and single files)
tracks_found = scan_path(Path("./music"))  # or scan_path(Path("./music/song.mp3"))

# 2. Read metadata from a file
meta = read_metadata(Path("./music/song.mp3"))
print(f"Title: {meta.title}, Artist: {meta.artist}")

# 3. Enrich tracks with MusicBrainz and iTunes
from music_manager.scanner.scanner import build_tracks

tracks = build_tracks(tracks_found)

items, summary = enrich_tracks(
    tracks,
    provider=MusicBrainzProvider(),
    artwork_provider=CoverArtArchiveProvider(),
    itunes_provider=ITunesProvider(),
    lyrics_provider=LrcLibProvider(),
)

# 4. Plan and apply file renaming
items, rename_summary = plan_renames(tracks, format_template="{artist} - {title}")
for item in items:
    if item.changed:
        apply_rename(item)
```

---

## Development & Testing

### Running Tests

Execute the full test suite using `pytest`:

```bash
uv run pytest
```

The test suite includes:
- Unit tests for scanner, metadata reader, diff calculator, enricher, providers, and writers.
- Unit tests for Cover Art Archive provider and artwork service.
- Unit tests for Apple iTunes provider and fallback chain.
- Unit tests for LRCLIB lyrics provider, synchronized lyrics embedding, and companion `.lrc` generation.
- Unit tests for cross-platform filename sanitizer and renamer service.
- CLI command tests (`version`, `scan`, `enrich`, `artwork`, `lyrics`, `rename` with `--dry-run`, `--yes`, and `--format`).
- End-to-end integration tests on real audio files.

### Code Quality & Linting

Run Ruff to lint and format code:

```bash
# Check code style and rules
uv run ruff check

# Verify formatting
uv run ruff format --check
```

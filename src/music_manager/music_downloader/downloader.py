"""Audio downloads backed by yt-dlp."""

from pathlib import Path
import re

from yt_dlp import YoutubeDL


def download_music(url: str, output_dir: Path) -> list[Path]:
    """Download audio from a URL into ``output_dir`` and return created files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    options = {
        "format": "bestaudio/best",
        "outtmpl": str(output_dir / "%(title)s.%(ext)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
        "noplaylist": True,
        "overwrites": False,
        "quiet": True,
        "no_warnings": True,
    }
    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=True)
        entries = info.get("entries") or [info]
        return [
            output_dir / f"{re.sub(r'[<>:\"/\\|?*]', '_', entry['title'])}.mp3"
            for entry in entries
            if entry and entry.get("title")
        ]

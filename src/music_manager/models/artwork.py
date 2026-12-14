from dataclasses import dataclass


@dataclass(frozen=True)
class AlbumArtwork:
    url: str
    mime_type: str = "image/jpeg"
    data: bytes | None = None

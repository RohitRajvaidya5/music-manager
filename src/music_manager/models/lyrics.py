from dataclasses import dataclass


@dataclass(frozen=True)
class Lyrics:
    """Represents synchronized (LRC) or plain lyrics for a track."""

    synced: str | None = None
    plain: str | None = None
    instrumental: bool = False

    @property
    def text(self) -> str | None:
        """Return synced lyrics if available, else plain lyrics."""
        return self.synced or self.plain

    @property
    def is_synced(self) -> bool:
        """Return True if synchronized (LRC) lyrics with timestamps are present."""
        return self.synced is not None and len(self.synced.strip()) > 0

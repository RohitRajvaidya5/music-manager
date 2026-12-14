from dataclasses import dataclass

from music_manager.models.metadata import TrackMetadata


@dataclass(frozen=True)
class MusicBrainzResult:
    metadata: TrackMetadata
    release_id: str | None = None
    release_ids: tuple[str, ...] = ()
    release_group_id: str | None = None

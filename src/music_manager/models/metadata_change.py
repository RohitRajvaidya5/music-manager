from dataclasses import dataclass


@dataclass(frozen=True)
class MetadataChange:
    field: str
    old_value: str | int | None
    new_value: str | int | None

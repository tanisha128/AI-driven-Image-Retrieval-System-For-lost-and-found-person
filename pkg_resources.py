from __future__ import annotations

from dataclasses import dataclass
from importlib import metadata


class DistributionNotFound(Exception):
    pass


@dataclass(frozen=True)
class _Distribution:
    version: str


def get_distribution(name: str) -> _Distribution:
    try:
        return _Distribution(version=metadata.version(name))
    except metadata.PackageNotFoundError as exc:
        raise DistributionNotFound(name) from exc
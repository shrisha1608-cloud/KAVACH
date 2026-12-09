"""Registry access loader (no scraping; every external source declared in YAML)."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

import yaml

from kavach.config import RULES_DIR

AccessType = Literal["api", "official_list", "deep_link_only", "none"]


@dataclass(frozen=True)
class RegistryEntry:
    key: str
    name: str
    access: AccessType
    status: str
    url: str
    notes: str


@lru_cache(maxsize=4)
def load_registry_access() -> dict[str, RegistryEntry]:
    raw = yaml.safe_load((RULES_DIR / "registry_access.yaml").read_text(encoding="utf-8")) or {}
    entries: dict[str, RegistryEntry] = {}
    for key, cfg in (raw.get("registries") or {}).items():
        entries[key] = RegistryEntry(
            key=key,
            name=str(cfg.get("name", key)),
            access=cfg.get("access", "none"),
            status=str(cfg.get("status", "unknown")),
            url=str(cfg.get("url", "")),
            notes=str(cfg.get("notes", "")),
        )
    return entries

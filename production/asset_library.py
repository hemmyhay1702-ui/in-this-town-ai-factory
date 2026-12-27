"""Asset-library discovery and semantic matching for the Blender production pipeline.

Downloaded asset packs belong under assets/library (or a directory supplied via
ASSET_LIBRARY_DIR). Optional assets/library/asset_manifest.json can provide
stable IDs, categories, tags, and licence/attribution metadata.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

SUPPORTED_FORMATS = {
    ".glb": "glb", ".gltf": "gltf", ".fbx": "fbx",
    ".obj": "obj", ".blend": "blend", ".usd": "usd",
    ".usdz": "usdz",
}
DEFAULT_LIBRARY = Path(__file__).resolve().parents[1] / "assets" / "library"


def _normalise(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value).lower()).strip("_")


def _safe_library_path(root: Path, relative: str) -> Path | None:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate if candidate.is_file() else None


def scan_asset_library(library_dir: str | Path | None = None) -> list[dict[str, Any]]:
    """Index supported model files, enriched by an optional curated JSON manifest."""
    root = Path(library_dir or os.getenv("ASSET_LIBRARY_DIR") or DEFAULT_LIBRARY).resolve()
    if not root.exists():
        return []
    manifest_path = root / "asset_manifest.json"
    curated: dict[str, dict[str, Any]] = {}
    if manifest_path.is_file():
        try:
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            entries = payload.get("assets", []) if isinstance(payload, dict) else []
            for entry in entries:
                if isinstance(entry, dict) and entry.get("id") and entry.get("path"):
                    curated[_normalise(entry["path"])] = entry
        except (OSError, json.JSONDecodeError):
            curated = {}

    records: list[dict[str, Any]] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name == "asset_manifest.json":
            continue
        fmt = SUPPORTED_FORMATS.get(path.suffix.lower())
        if not fmt:
            continue
        relative = path.relative_to(root).as_posix()
        metadata = curated.get(_normalise(relative), {})
        records.append({
            "id": str(metadata.get("id") or _normalise(path.stem)),
            "path": relative,
            "format": fmt,
            "category": str(metadata.get("category", "unknown")).lower(),
            "tags": [str(tag).lower() for tag in metadata.get("tags", []) if isinstance(tag, str)],
            "license": str(metadata.get("license", "unspecified")),
            "attribution": str(metadata.get("attribution", "")),
        })
    return records


def match_asset(requirement: dict[str, Any], records: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Return a deterministic best match; never guess when no useful words overlap."""
    preferred = _normalise(requirement.get("preferred_asset_id", ""))
    category = str(requirement.get("category", "")).lower()
    if preferred:
        for record in records:
            if _normalise(record.get("id", "")) == preferred:
                return record

    query = _normalise(
        str(requirement.get("description", "")) + " " + str(requirement.get("purpose", ""))
    )
    terms = {term for term in query.split("_") if len(term) > 2}
    if not terms:
        return None
    ranked: list[tuple[int, str, dict[str, Any]]] = []
    for record in records:
        searchable = "_".join([
            str(record.get("id", "")), Path(str(record.get("path", ""))).stem,
            *record.get("tags", []),
        ])
        candidate_terms = {term for term in _normalise(searchable).split("_") if len(term) > 2}
        overlap = len(terms & candidate_terms)
        if overlap == 0:
            continue
        score = overlap * 10 + (3 if record.get("category") == category else 0)
        ranked.append((score, str(record.get("path", "")), record))
    if not ranked:
        return None
    format_rank = {
        ".glb": 0, ".gltf": 1, ".fbx": 2, ".blend": 3,
        ".obj": 4, ".usd": 5, ".usdz": 6,
    }
    ranked.sort(
        key=lambda item: (
            -item[0],
            format_rank.get(Path(str(item[2].get("path", ""))).suffix.lower(), 99),
            item[1],
        )
    )
    return ranked[0][2]


def resolve_asset_path(record: dict[str, Any], library_dir: str | Path | None = None) -> Path | None:
    """Resolve an indexed path while preventing manifest path traversal."""
    root = Path(library_dir or os.getenv("ASSET_LIBRARY_DIR") or DEFAULT_LIBRARY).resolve()
    return _safe_library_path(root, str(record.get("path", "")))

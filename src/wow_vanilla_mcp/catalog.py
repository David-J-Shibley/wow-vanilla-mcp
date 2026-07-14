"""Load and query the Vanilla WoW API index."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

# Prefer packaged data next to the module; fall back to repo data/
_PACKAGE_DIR = Path(__file__).resolve().parent
_CANDIDATE_PATHS = (
    _PACKAGE_DIR / "data" / "api_index.json",
    _PACKAGE_DIR.parents[2] / "data" / "api_index.json",
    Path.cwd() / "data" / "api_index.json",
)


def _resolve_index_path() -> Path:
    for path in _CANDIDATE_PATHS:
        if path.is_file():
            return path
    raise FileNotFoundError(
        "api_index.json not found. Run: python scripts/build_index.py"
    )


@lru_cache(maxsize=1)
def load_index() -> dict[str, Any]:
    path = _resolve_index_path()
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def all_apis() -> list[dict[str, Any]]:
    return list(load_index()["apis"])


def categories() -> list[str]:
    return list(load_index()["categories"])


def get_api(name: str) -> dict[str, Any] | None:
    needle = name.strip().lower()
    for api in all_apis():
        if api["name"].lower() == needle:
            return api
    return None


def search_apis(
    query: str,
    *,
    category: str | None = None,
    protected_only: bool = False,
    max_results: int = 25,
) -> list[dict[str, Any]]:
    q = (query or "").strip().lower()
    if not q and not category and not protected_only:
        return []

    cat_filter = (category or "").strip().lower() or None
    results: list[tuple[int, dict[str, Any]]] = []

    for api in all_apis():
        if protected_only and not api.get("protected"):
            continue
        if cat_filter and cat_filter not in api.get("category", "").lower():
            continue

        name = api["name"].lower()
        summary = (api.get("summary") or "").lower()
        signature = (api.get("signature") or "").lower()
        cat = (api.get("category") or "").lower()

        if q:
            score = 0
            if name == q:
                score = 100
            elif name.startswith(q):
                score = 80
            elif q in name:
                score = 60
            elif q in signature:
                score = 40
            elif q in summary:
                score = 30
            elif q in cat:
                score = 20
            else:
                continue
        else:
            score = 10

        results.append((score, api))

    results.sort(key=lambda item: (-item[0], item[1]["name"].lower()))
    limit = max(1, min(100, int(max_results)))
    return [api for _, api in results[:limit]]


def list_by_category(category: str, *, max_results: int = 100) -> list[dict[str, Any]]:
    return search_apis("", category=category, max_results=max_results)


def summarize_api(api: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": api["name"],
        "signature": api.get("signature"),
        "category": api.get("category"),
        "summary": api.get("summary"),
        "tags": api.get("tags", []),
        "protected": bool(api.get("protected")),
        "ui": bool(api.get("ui")),
        "removed": bool(api.get("removed")),
        "wiki_url": api.get("wiki_url"),
    }

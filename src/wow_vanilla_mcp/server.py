"""Vanilla WoW API documentation MCP server."""

from __future__ import annotations

import json
from typing import Optional

from mcp.server.fastmcp import FastMCP

from . import __version__
from .catalog import (
    all_apis,
    categories,
    get_api,
    list_by_category,
    load_index,
    search_apis,
    summarize_api,
)

mcp = FastMCP("wow-vanilla-mcp")


def _dumps(payload: object) -> str:
    return json.dumps(payload, indent=2)


@mcp.tool()
def get_index_info() -> str:
    """Return metadata about the Vanilla WoW API index (source, flavor, counts)."""
    index = load_index()
    return _dumps(
        {
            "version": __version__,
            "source": index.get("source"),
            "flavor": index.get("flavor"),
            "client": index.get("client"),
            "api_count": index.get("api_count"),
            "category_count": len(index.get("categories", [])),
            "note": (
                "This is a documentation MCP for Vanilla/Classic 1.12 Lua AddOn APIs. "
                "It does not control a running WoW client."
            ),
        }
    )


@mcp.tool()
def list_categories() -> str:
    """List all Vanilla WoW API categories in the index."""
    cats = categories()
    counts: dict[str, int] = {c: 0 for c in cats}
    for api in all_apis():
        counts[api["category"]] = counts.get(api["category"], 0) + 1
    return _dumps(
        {
            "categories": [
                {"name": name, "count": counts.get(name, 0)} for name in cats
            ]
        }
    )


@mcp.tool()
def search_wow_api(
    query: str,
    category: Optional[str] = None,
    protected_only: bool = False,
    max_results: int = 25,
) -> str:
    """Search Vanilla WoW APIs by name, signature, summary, or category.

    query: search text (e.g. "UnitBuff", "auction", "GetMoney")
    category: optional category filter (e.g. "Unit", "Spell", "Container/Bag")
    protected_only: if true, only return PROTECTED (Blizzard-signed) APIs
    max_results: 1–100 (default 25)
    """
    hits = search_apis(
        query,
        category=category,
        protected_only=protected_only,
        max_results=max_results,
    )
    return _dumps(
        {
            "query": query,
            "category": category,
            "protected_only": protected_only,
            "count": len(hits),
            "results": [summarize_api(api) for api in hits],
        }
    )


@mcp.tool()
def get_wow_api(name: str) -> str:
    """Get full details for a Vanilla WoW API function by exact name.

    Example: get_wow_api("GetContainerItemInfo")
    """
    api = get_api(name)
    if api is None:
        suggestions = search_apis(name, max_results=5)
        return _dumps(
            {
                "error": f"API not found: {name}",
                "suggestions": [summarize_api(s) for s in suggestions],
            }
        )
    return _dumps(summarize_api(api))


@mcp.tool()
def list_apis_by_category(category: str, max_results: int = 100) -> str:
    """List APIs in a category (e.g. \"Unit\", \"Spell\", \"Auction\", \"Quest\")."""
    hits = list_by_category(category, max_results=max_results)
    if not hits:
        return _dumps(
            {
                "error": f"No APIs found for category: {category}",
                "available_categories": categories(),
            }
        )
    return _dumps(
        {
            "category": category,
            "count": len(hits),
            "apis": [summarize_api(api) for api in hits],
        }
    )


@mcp.tool()
def check_protected(name: str) -> str:
    """Check whether a Vanilla WoW API is PROTECTED (Blizzard-signed addons only).

    Also returns UI / REMOVED flags when present.
    """
    api = get_api(name)
    if api is None:
        suggestions = search_apis(name, max_results=5)
        return _dumps(
            {
                "error": f"API not found: {name}",
                "suggestions": [s["name"] for s in suggestions],
            }
        )
    return _dumps(
        {
            "name": api["name"],
            "protected": bool(api.get("protected")),
            "ui": bool(api.get("ui")),
            "removed": bool(api.get("removed")),
            "tags": api.get("tags", []),
            "summary": api.get("summary"),
            "wiki_url": api.get("wiki_url"),
            "guidance": (
                "PROTECTED APIs can only be called by Blizzard-signed code "
                "(not normal addons). Prefer alternatives or hardware-event "
                "workarounds documented on the wiki."
                if api.get("protected")
                else "Callable from normal addons/macros (subject to taint rules)."
            ),
        }
    )


@mcp.tool()
def list_protected_apis(max_results: int = 50) -> str:
    """List PROTECTED Vanilla WoW APIs (movement, hardware-gated, Blizzard-only)."""
    hits = search_apis("", protected_only=True, max_results=max_results)
    return _dumps(
        {
            "count": len(hits),
            "apis": [summarize_api(api) for api in hits],
        }
    )


@mcp.tool()
def vanilla_addon_stub(
    addon_name: str,
    description: str = "Vanilla 1.12 addon generated via wow-vanilla-mcp",
) -> str:
    """Generate a minimal Vanilla/Classic 1.12 addon skeleton (.toc + Lua).

    Uses Vanilla-safe event patterns (arg1..arg9, not varargs).
    """
    safe = "".join(ch if ch.isalnum() or ch == "_" else "" for ch in addon_name)
    if not safe:
        return _dumps({"error": "addon_name must contain letters or numbers"})
    toc = f"""## Interface: 11200
## Title: {safe}
## Notes: {description}
## Author: You
## Version: 0.1.0
{safe}.lua
"""
    lua = f'''-- {safe}.lua — Vanilla/Classic 1.12 style
local ADDON_NAME = "{safe}"

local frame = CreateFrame("Frame", ADDON_NAME .. "Frame")
frame:RegisterEvent("ADDON_LOADED")
frame:RegisterEvent("PLAYER_LOGIN")

frame:SetScript("OnEvent", function()
    -- Vanilla: use globals self/event/arg1..arg9 (not function(...) varargs)
    if event == "ADDON_LOADED" and arg1 == ADDON_NAME then
        DEFAULT_CHAT_FRAME:AddMessage("|cff00ff00" .. ADDON_NAME .. " loaded|r")
    elseif event == "PLAYER_LOGIN" then
        local money = GetMoney() or 0
        DEFAULT_CHAT_FRAME:AddMessage(
            string.format("%s: you have %d copper", ADDON_NAME, money)
        )
    end
end)
'''
    return _dumps(
        {
            "addon_name": safe,
            "files": {
                f"{safe}.toc": toc,
                f"{safe}.lua": lua,
            },
            "install_path_hint": (
                "Copy both files into Interface/AddOns/"
                + safe
                + "/ inside your WoW folder, then restart the client."
            ),
        }
    )

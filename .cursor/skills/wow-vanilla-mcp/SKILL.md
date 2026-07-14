---
name: wow-vanilla-mcp
description: Look up Vanilla/Classic 1.12 World of Warcraft Lua AddOn APIs. Use when writing WoW addons, macros, FrameXML, or asking about protected WoW APIs.
---

# Vanilla WoW API MCP

Documentation MCP for the [Vanilla WoW Archive API](https://vanilla-wow-archive.fandom.com/wiki/World_of_Warcraft_API).

## Use for

- Looking up function signatures (`UnitBuff`, `GetContainerItemInfo`, …)
- Checking whether an API is `PROTECTED`
- Browsing categories (Unit, Spell, Quest, Auction, …)
- Scaffolding a 1.12 addon stub

## Do not use for

- Controlling a live WoW client / botting
- Retail-only `C_*` namespaces (this index is Vanilla-focused)

## Typical flow

1. `search_wow_api("bag")` or `list_apis_by_category("Container/Bag")`
2. `get_wow_api("GetContainerItemInfo")`
3. `check_protected("Jump")` before suggesting movement APIs
4. `vanilla_addon_stub("MyAddon")` for a starting `.toc` + `.lua`

#!/usr/bin/env python3
"""Parse the Vanilla WoW API wiki dump into a structured JSON index."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "wiki_raw.txt"
OUT = ROOT / "data" / "api_index.json"

CATEGORY_RE = re.compile(r"^### (.+?)(?:\[\])?\s*$")
# Match tags + name + optional args + dash description
ENTRY_RE = re.compile(
    r"(?P<tags>(?:(?:UI|PROTECTED|REMOVED)\s+)*)"
    r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"(?P<args>\([^)]*\))?"
    r"(?:\s*[-–—]\s*(?P<summary>[^.]*?\.?))?"
    r"(?=\s+(?:UI|PROTECTED|REMOVED)\s+[A-Za-z_]|"
    r"\s+[A-Za-z_][A-Za-z0-9_]*\s*\(|"
    r"$)",
)

WIKI_BASE = "https://vanilla-wow-archive.fandom.com/wiki"

# Real lowercase APIs that exist in Vanilla Lua / FrameXML
LOWERCASE_ALLOWLIST = {
    "debugprofilestart",
    "debugprofilestop",
    "debugstack",
    "debuginfo",
    "getglobal",
    "setglobal",
    "geterrorhandler",
    "seterrorhandler",
    "message",
}

STOPWORDS = {
    "see", "also", "these", "events", "globals", "dont", "don't", "spellid",
    "new", "defunct", "unknown", "retrieve", "action", "auction", "between",
    "do", "duration", "files", "hardware", "item", "localization", "log",
    "longer", "manage", "nbsp", "non", "objects", "out", "player", "slot",
    "using", "with", "wtf", "the", "and", "for", "from", "that", "this",
    "your", "when", "into", "over", "under", "about", "after", "before",
}


def slugify_api(name: str) -> str:
    return f"API_{name}"


def parse_tags(tag_str: str) -> list[str]:
    return [t for t in tag_str.split() if t]


def is_valid_api_name(name: str) -> bool:
    if not name or name.lower() in STOPWORDS:
        return False
    if name[0].isupper():
        return True
    return name.lower() in LOWERCASE_ALLOWLIST


def parse_body(text: str) -> tuple[list[dict], list[str]]:
    categories: list[str] = []
    apis: list[dict] = []
    current_category = "Uncategorized"
    collecting = False

    for line in text.splitlines():
        cat_match = CATEGORY_RE.match(line.strip())
        if cat_match:
            raw = cat_match.group(1).strip()
            # Strip trailing "Functions" suffix for a clean category key
            current_category = re.sub(r"\s+Functions$", "", raw).strip()
            if current_category == "Widget Specific":
                # Points to another page — skip body
                collecting = False
                continue
            if current_category not in categories:
                categories.append(current_category)
            collecting = True
            continue

        if line.startswith("## ") and collecting:
            collecting = False
            continue

        if not collecting or not line.strip():
            continue

        # Skip section prose / meta lines without function signatures
        if "(" not in line and not re.search(r"\b[A-Za-z_][A-Za-z0-9_]*\s*[-–—]", line):
            continue

        pos = 0
        while pos < len(line):
            m = ENTRY_RE.search(line, pos)
            if not m:
                break
            name = m.group("name")
            if not is_valid_api_name(name):
                pos = m.end()
                continue

            tags = parse_tags(m.group("tags") or "")
            args = (m.group("args") or "()").strip()
            summary = (m.group("summary") or "").strip().rstrip(".")
            if summary:
                summary = summary + "."

            apis.append(
                {
                    "name": name,
                    "signature": f"{name}{args}",
                    "args": args[1:-1] if args.startswith("(") else "",
                    "summary": summary,
                    "category": current_category,
                    "tags": tags,
                    "protected": "PROTECTED" in tags,
                    "ui": "UI" in tags,
                    "removed": "REMOVED" in tags,
                    "wiki_url": f"{WIKI_BASE}/{slugify_api(name)}",
                }
            )
            pos = m.end()

    # Dedupe by name, prefer richer summaries / more tags
    by_name: dict[str, dict] = {}
    for api in apis:
        existing = by_name.get(api["name"])
        if existing is None:
            by_name[api["name"]] = api
            continue
        # Merge tags / prefer longer summary / non-empty args
        merged_tags = sorted(set(existing["tags"]) | set(api["tags"]))
        summary = existing["summary"] if len(existing["summary"]) >= len(api["summary"]) else api["summary"]
        args = existing["args"] if len(existing["args"]) >= len(api["args"]) else api["args"]
        by_name[api["name"]] = {
            **existing,
            **api,
            "tags": merged_tags,
            "summary": summary,
            "args": args,
            "signature": f"{api['name']}({args})",
            "protected": "PROTECTED" in merged_tags,
            "ui": "UI" in merged_tags,
            "removed": "REMOVED" in merged_tags,
        }

    ordered = sorted(by_name.values(), key=lambda a: a["name"].lower())
    return ordered, categories


def main() -> None:
    text = RAW.read_text(encoding="utf-8")
    apis, categories = parse_body(text)

    # Ensure category list includes those found on APIs even if headers differed
    seen = set(categories)
    for api in apis:
        if api["category"] not in seen:
            categories.append(api["category"])
            seen.add(api["category"])

    index = {
        "source": "https://vanilla-wow-archive.fandom.com/wiki/World_of_Warcraft_API",
        "flavor": "vanilla",
        "client": "1.12.x Classic / Vanilla",
        "api_count": len(apis),
        "categories": categories,
        "apis": apis,
    }
    OUT.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(apis)} APIs across {len(categories)} categories → {OUT}")


if __name__ == "__main__":
    main()

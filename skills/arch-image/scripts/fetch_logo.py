#!/usr/bin/env python3
"""
fetch_logo.py - Fetch official technology logos in SVG format.

Data Sources:
1. SVGL (https://svgl.app) - Modern web, cloud, and developer tooling logos.
2. Gilbarbara Logos (https://github.com/gilbarbara/logos) - Extensive collection of 1,400+ tech logos.

Usage:
    python fetch_logo.py --search <query>
    python fetch_logo.py <name> --dest arch/svgs/<name>.svg
    python fetch_logo.py --batch react hono postgresql bun --dest-dir arch/svgs/
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# API and repository endpoints
GILBARBARA_INDEX_URL = "https://raw.githubusercontent.com/gilbarbara/logos/master/logos.json"
GILBARBARA_RAW_BASE = "https://raw.githubusercontent.com/gilbarbara/logos/master/logos/"
SVGL_DATA_URL = "https://raw.githubusercontent.com/pheralb/svgl/main/src/data/svgs.ts"
SVGL_RAW_BASE = "https://raw.githubusercontent.com/pheralb/svgl/main/static/library/"
SVGL_APP_BASE = "https://svgl.app/library/"

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"


def fetch_url(url: str, timeout: int = 10) -> bytes:
    """Fetch binary content from a URL with proper User-Agent header and timeout."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        if response.status != 200:
            raise urllib.error.HTTPError(url, response.status, "Non-200 status code", response.headers, None)
        return response.read()


def load_gilbarbara_index() -> List[Dict[str, any]]:
    """Load the Gilbarbara logos index (JSON format)."""
    try:
        content = fetch_url(GILBARBARA_INDEX_URL).decode("utf-8")
        return json.loads(content)
    except Exception as err:
        print(f"[Warning] Failed to fetch Gilbarbara index: {err}", file=sys.stderr)
        return []


def _clean_svgl_file(route: str) -> str:
    return route.replace("/library/", "").lstrip("/")


def _route_file_from_svgl_block(block: str) -> Optional[str]:
    """
    Read the icon `route` from one SVGL catalog object.
    Many entries use `route: { light, dark }` instead of a single string;
    a greedy title→route regex would skip those and steal the next logo's file.
    Ignore `wordmark` (wide wordmarks in 32×32 slots).
    """
    head = re.split(r"\bwordmark\s*:", block, maxsplit=1)[0]
    simple = re.search(r"\broute:\s*['\"]([^'\"]+)['\"]", head)
    if simple:
        return _clean_svgl_file(simple.group(1))
    nested = re.search(r"\broute:\s*\{([^}]*)\}", head, re.DOTALL)
    if nested:
        inner = nested.group(1)
        light = re.search(r"\blight:\s*['\"]([^'\"]+)['\"]", inner)
        if light:
            return _clean_svgl_file(light.group(1))
        any_svg = re.search(r"['\"]([^'\"]+\.svg)['\"]", inner)
        if any_svg:
            return _clean_svgl_file(any_svg.group(1))
    return None


def load_svgl_index() -> List[Dict[str, str]]:
    """Parse the SVGL TypeScript catalog into title + icon filename entries."""
    try:
        raw_ts = fetch_url(SVGL_DATA_URL).decode("utf-8")
        items = []
        object_pattern = re.compile(
            r"\{\s*title:\s*['\"]([^'\"]+)['\"](.*?)(?=\n\s*\{|\n\];)",
            re.DOTALL,
        )
        for match in object_pattern.finditer(raw_ts):
            title, body = match.group(1), match.group(2)
            filename = _route_file_from_svgl_block(body)
            if not filename:
                continue
            items.append({
                "title": title,
                "file": filename,
                "source": "svgl",
            })
        return items
    except Exception as err:
        print(f"[Warning] Failed to fetch SVGL catalog: {err}", file=sys.stderr)
        return []


def resolve_svgl_file(query: str, items: List[Dict[str, str]]) -> Optional[str]:
    """Map a download name (tanstack, polar) to the catalog icon filename."""
    q = query.strip().lower()
    if q.endswith(".svg"):
        q = q[:-4]
    exact = [item for item in items if item["title"].lower() == q]
    if exact:
        return exact[0]["file"]
    compact = [
        item for item in items
        if item["title"].lower().replace(" ", "") == q
    ]
    if compact:
        return compact[0]["file"]
    contains = [item for item in items if q in item["title"].lower()]
    if contains:
        contains.sort(key=lambda item: (len(item["title"]), item["title"]))
        prefixed = [
            item for item in contains
            if item["title"].lower() == q or item["title"].lower().startswith(q)
        ]
        return (prefixed or contains)[0]["file"]
    stem = [item for item in items if q in item["file"].lower()]
    if stem:
        return stem[0]["file"]
    return None


def search_logos(query: str) -> None:
    """Search for logos matching a query string across SVGL and Gilbarbara databases."""
    query_lower = query.lower()
    print(f"Searching for '{query}' in SVGL and Gilbarbara logos...")

    # Query SVGL
    svgl_items = load_svgl_index()
    svgl_matches = [
        item for item in svgl_items
        if query_lower in item["title"].lower() or query_lower in item["file"].lower()
    ]

    # Query Gilbarbara
    gb_items = load_gilbarbara_index()
    gb_matches = []
    for item in gb_items:
        name = item.get("name", "")
        shortname = item.get("shortname", "")
        if query_lower in name.lower() or query_lower in shortname.lower():
            files = item.get("files", [])
            for f in files:
                gb_matches.append({"title": name, "file": f, "source": "gilbarbara"})

    # Print results
    total = len(svgl_matches) + len(gb_matches)
    if total == 0:
        print(f"No logos found matching '{query}'.")
        return

    print(f"\nFound {total} match(es):\n")
    if svgl_matches:
        print("  [SVGL - https://svgl.app]")
        for m in svgl_matches[:15]:
            print(f"    - Name: {m['title']:<24} Identifier: {m['file']}")
    if gb_matches:
        print("\n  [Gilbarbara Logos]")
        for m in gb_matches[:15]:
            print(f"    - Name: {m['title']:<24} Identifier: {m['file']}")
    print("")


def download_svg(identifier: str, dest_path: Path) -> bool:
    """
    Attempt to download a logo by name or filename from available sources.
    Resolve SVGL catalog titles (including light/dark route objects) first,
    then fall through filename URL patterns.
    """
    clean_name = identifier.strip().lower()
    if not clean_name.endswith(".svg"):
        file_candidates = [f"{clean_name}.svg", clean_name]
    else:
        file_candidates = [clean_name, clean_name[:-4]]

    resolved = resolve_svgl_file(identifier, load_svgl_index())
    if resolved and resolved not in file_candidates:
        file_candidates.insert(0, resolved)

    candidate_urls: List[str] = []
    for candidate in file_candidates:
        svg_name = candidate if candidate.endswith(".svg") else f"{candidate}.svg"
        candidate_urls.extend([
            f"{SVGL_APP_BASE}{svg_name}",
            f"{SVGL_RAW_BASE}{svg_name}",
            f"{GILBARBARA_RAW_BASE}{svg_name}",
        ])

    for url in candidate_urls:
        try:
            content = fetch_url(url)
            # Basic validation: ensure it looks like valid SVG XML
            text = content.decode("utf-8", errors="ignore")
            if "<svg" in text and ("</svg>" in text or "/>" in text):
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                dest_path.write_bytes(content)
                print(f"[Success] Downloaded {dest_path.name} from {url}")
                return True
        except (urllib.error.HTTPError, urllib.error.URLError):
            continue

    print(f"[Error] Could not find logo for '{identifier}'. Try running with --search {identifier}", file=sys.stderr)
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch official technology SVG logos from SVGL and Gilbarbara.")
    parser.add_argument("name", nargs="?", help="Name or filename of the logo to download")
    parser.add_argument("--dest", type=Path, help="Destination path for single file download")
    parser.add_argument("--batch", nargs="+", help="Batch download multiple logo names")
    parser.add_argument("--dest-dir", type=Path, default=Path("arch/svgs"), help="Destination directory for batch download")
    parser.add_argument("--search", type=str, help="Search for logos matching a keyword")

    args = parser.parse_args()

    if args.search:
        search_logos(args.search)
        return

    if args.batch:
        dest_dir = args.dest_dir
        dest_dir.mkdir(parents=True, exist_ok=True)
        success_count = 0
        missing_logos = []
        for logo_name in args.batch:
            target_path = dest_dir / (logo_name if logo_name.endswith(".svg") else f"{logo_name}.svg")
            if download_svg(logo_name, target_path):
                success_count += 1
            else:
                missing_logos.append(logo_name)
                # Create an empty placeholder SVG so the card slot remains cleanly blank
                target_path.write_text(
                    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">\n'
                    f'  <!-- Placeholder for {logo_name}: Waiting for user-provided official SVG -->\n'
                    '</svg>\n',
                    encoding="utf-8"
                )

        print(f"\nBatch download complete: {success_count}/{len(args.batch)} logos saved to {dest_dir}/")
        if missing_logos:
            print("\n" + "=" * 76)
            print("[ACTION REQUIRED] The following logo(s) were not found in public databases:")
            for name in missing_logos:
                clean_file = name if name.endswith('.svg') else f'{name}.svg'
                print(f"  - arch/svgs/{clean_file}")
            print("\nCRITICAL INSTRUCTION FOR AI ASSISTANTS:")
            print("  1. DO NOT fabricate, hallucinate, or hand-draw fake mock SVG logos!")
            print("  2. Leave the logo area empty (an empty placeholder SVG has been generated).")
            print("  3. Prompt the user in your final response to provide the official SVG file at the above path(s).")
            print("=" * 76 + "\n")
        return

    if args.name:
        if args.dest:
            dest_file = args.dest
        else:
            dest_file = Path("arch/svgs") / (args.name if args.name.endswith(".svg") else f"{args.name}.svg")
        if not download_svg(args.name, dest_file):
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            dest_file.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">\n'
                f'  <!-- Placeholder for {args.name}: Waiting for user-provided official SVG -->\n'
                '</svg>\n',
                encoding="utf-8"
            )
            print(f"[Placeholder Created] Empty SVG slot created at {dest_file}")
            print(f"[ACTION REQUIRED] Please request the user to provide the official SVG for '{args.name}'.")
        return

    parser.print_help()


if __name__ == "__main__":
    main()

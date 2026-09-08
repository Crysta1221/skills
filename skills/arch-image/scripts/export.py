#!/usr/bin/env python3
"""
export.py - Export architecture HTML diagrams to standalone SVG or high-resolution PNG.

Modes:
1. SVG Export: Reads the diagram HTML, inlines all referenced local SVGs (as data URIs)
   so the resulting SVG is 100% self-contained and can be embedded anywhere without external dependencies.
2. PNG Export: Renders the diagram to a high-resolution (2x Retina) PNG using headless Edge or Chrome.

Usage:
    python export.py --format svg --input arch/index.html --output arch/architecture.svg
    python export.py --format png --input arch/index.html --output arch/architecture.png
"""

import argparse
import base64
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional


def find_browser_executable() -> Optional[str]:
    """Find installed Edge or Chrome executable for headless screenshot rendering."""
    # Standard candidate paths on Windows
    candidate_paths = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge SxS\Application\msedge.exe")),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")),
    ]
    for path in candidate_paths:
        if path.is_file():
            return str(path)

    # Check PATH
    for name in ["msedge", "chrome", "google-chrome", "chromium"]:
        found = shutil.which(name)
        if found:
            return found

    return None


def export_standalone_svg(html_path: Path, output_path: Path) -> bool:
    """
    Extract the root <svg> element from the HTML and inline all local
    <image href="svgs/..."> assets as base64 data URIs.
    """
    if not html_path.exists():
        print(f"[Error] Input HTML not found: {html_path}", file=sys.stderr)
        return False

    content = html_path.read_text(encoding="utf-8", errors="replace")
    base_dir = html_path.parent

    # Extract the SVG element
    svg_match = re.search(r'(<svg\b[^>]*>.*?</svg>)', content, re.DOTALL | re.IGNORECASE)
    if not svg_match:
        print("[Error] No <svg> element found in input file.", file=sys.stderr)
        return False

    svg_content = svg_match.group(1)

    # Helper function to inline local images as data-URIs
    def inline_image(match: re.Match) -> str:
        full_tag = match.group(0)
        rel_href = match.group(1)

        # Skip remote URLs or existing data URIs
        if rel_href.startswith(("http://", "https://", "data:")):
            return full_tag

        asset_path = base_dir / rel_href
        if not asset_path.exists():
            print(f"[Warning] Asset not found for inlining: {asset_path}", file=sys.stderr)
            return full_tag

        asset_bytes = asset_path.read_bytes()
        b64_encoded = base64.b64encode(asset_bytes).decode("ascii")
        data_uri = f"data:image/svg+xml;base64,{b64_encoded}"

        return full_tag.replace(rel_href, data_uri)

    inlined_svg = re.sub(
        r'<image\s+[^>]*?href=["\']([^"\']+)["\'][^>]*?>',
        inline_image,
        svg_content,
        flags=re.IGNORECASE
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(inlined_svg, encoding="utf-8")
    print(f"[Success] Standalone SVG generated: {output_path} ({len(inlined_svg)} bytes)")
    return True


def export_png(html_path: Path, output_path: Path, width: int = 1200, height: int = 850) -> bool:
    """
    Render high-resolution PNG using a headless Chromium browser.
    """
    if not html_path.exists():
        print(f"[Error] Input HTML not found: {html_path}", file=sys.stderr)
        return False

    browser_bin = find_browser_executable()
    if not browser_bin:
        print("[Error] No Chrome or Edge executable found for headless PNG rendering.", file=sys.stderr)
        return False

    output_path.parent.mkdir(parents=True, exist_ok=True)
    abs_html_uri = html_path.resolve().as_uri()
    abs_output = str(output_path.resolve())

    cmd = [
        browser_bin,
        "--headless",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--window-size={width},{height}",
        "--force-device-scale-factor=2",
        f"--screenshot={abs_output}",
        abs_html_uri
    ]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
        if output_path.exists() and output_path.stat().st_size > 0:
            print(f"[Success] High-resolution PNG generated: {output_path} ({output_path.stat().st_size} bytes)")
            return True
        else:
            print("[Error] Browser executed but output file was not created.", file=sys.stderr)
            return False
    except subprocess.TimeoutExpired:
        print("[Error] Headless browser timed out during screenshot.", file=sys.stderr)
        return False
    except Exception as err:
        print(f"[Error] Failed to execute headless browser: {err}", file=sys.stderr)
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Export architecture diagram to standalone SVG or PNG.")
    parser.add_argument("--format", choices=["svg", "png"], required=True, help="Target export format")
    parser.add_argument("--input", type=Path, default=Path("arch/index.html"), help="Input HTML diagram path")
    parser.add_argument("--output", type=Path, help="Output file path (default: arch/architecture.<format>)")
    parser.add_argument("--width", type=int, default=1200, help="Viewport width for PNG export (default: 1200)")
    parser.add_argument("--height", type=int, default=850, help="Viewport height for PNG export (default: 850)")

    args = parser.parse_args()

    default_output = Path(f"arch/architecture.{args.format}")
    target_output = args.output if args.output else default_output

    if args.format == "svg":
        success = export_standalone_svg(args.input, target_output)
    else:
        success = export_png(args.input, target_output, width=args.width, height=args.height)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
self_check.py - Linter for editorial architecture HTML diagrams.

Validates:
1. Well-formed HTML/SVG and local <image href="svgs/..."> assets.
2. DOM order: container fills before connectors.
3. Even row fill, zone L/R pads, short-bar T/B, supporting cards even in the leftover below a dashed frame.
4. Inner dashed frames: dashed pill, min width from the pill, pill centered, ≥16px to tiles, inner T/B L/R.
5. Solid connector vs border-gap-mask (dashed exempt); T-junctions not filleted.
6. Card title/subtitle relative to the 60px tile; stacked pitch; vertical connectors miss the label band.
7. Arrowheads: one per side → midpoint; several on the same card → even spacing from the card midpoint; zone-level one-arrow landing on the zone-edge midpoint.
8. Supporting arrow shaft ≥ 24px; header pills snug.

Usage:
    python self_check.py arch/index.html
    python self_check.py --report arch/index.html
"""

import argparse
import html
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Optional, Tuple

# Layout contract: relative alignment and visual centering — not canvas coordinates.
# Fail only when something is clearly off, not when it is a few pixels from the template.
CARD_TILE = 60
TITLE_DY_FROM_TILE = 18
SUBTITLE_DY_FROM_TITLE = 18
CARD_TITLE_Y_MIN = 72  # title must sit below the 60px tile with a little air
CARD_TITLE_Y_MAX = 88  # further than this looks disconnected from the icon
CARD_LABEL_BAND_TOP = 66
CARD_LABEL_BAND_BOT = 102
ZONE_CENTER_MAX_PAD_DIFF = 16  # equal side/top pads — not a tight cluster in the middle
INNER_CENTER_MAX_PAD_DIFF = 12
MIN_BOTTOM_PAD = 14
ROW_SIDE_PAD_MAX = 56  # 2+ cards in a row must span the box; leftover sides look empty
ROW_GAP_UNEVEN = 28  # adjacent gaps in a row should look even
INNER_ROW_SIDE_PAD_MAX = 32
INNER_PILL_INSET = 16  # dashed frame must be wider than its pill
INNER_PILL_CENTER_SLACK = 10
INNER_PILL_CARD_GAP = 16  # air between pill bottom and the tiles below
HEADER_CHAR_ADVANCE = 5.94
PILL_WIDTH_SLACK = 24  # obvious empty pill only


def _attr_float(attrs: str, name: str, default: Optional[float] = None) -> Optional[float]:
    m = re.search(rf'{name}=["\']([\d.]+)["\']', attrs, re.IGNORECASE)
    if not m:
        return default
    return float(m.group(1))


def _card_label_metrics(body: str) -> Tuple[Optional[float], Optional[float], float]:
    """Title baseline, subtitle baseline, and content bottom relative to the card group origin."""
    title_y: Optional[float] = None
    sub_y: Optional[float] = None
    content_bottom = float(CARD_TILE)
    for tm in re.finditer(r"<text\s+([^>]*?)>(.*?)</text>", body, re.DOTALL | re.IGNORECASE):
        attrs, inner = tm.group(1), tm.group(2)
        y0 = _attr_float(attrs, "y", 0.0) or 0.0
        parent_fs = _attr_float(attrs, "font-size", 13.0) or 13.0
        tspans = list(re.finditer(r"<tspan\s+([^>]*?)>", inner, re.IGNORECASE))
        if tspans:
            y = y0
            for ts in tspans:
                ta = ts.group(1)
                y += _attr_float(ta, "dy", 0.0) or 0.0
                fs = _attr_float(ta, "font-size", parent_fs) or parent_fs
                if fs >= 12:
                    title_y = y
                else:
                    sub_y = y
                content_bottom = max(content_bottom, y + fs * 0.35)
        else:
            fs = parent_fs
            if fs >= 12:
                title_y = y0
            else:
                sub_y = y0
            content_bottom = max(content_bottom, y0 + fs * 0.35)
    return title_y, sub_y, content_bottom


def check_file_existence(html_path: Path) -> Tuple[bool, str]:
    """Verify that the target HTML file exists."""
    if not html_path.exists():
        return False, f"File not found: {html_path}"
    if not html_path.is_file():
        return False, f"Path is not a regular file: {html_path}"
    return True, ""


def check_svg_references(html_text: str, base_dir: Path) -> List[str]:
    """Verify that all <image href="svgs/..."> references point to existing files."""
    errors = []
    # Pattern to match image href attributes
    image_pattern = re.compile(r'<image\s+[^>]*?href=["\']([^"\']+)["\']', re.IGNORECASE)
    for match in image_pattern.finditer(html_text):
        rel_path = match.group(1)
        # Skip external http/https/data URLs
        if rel_path.startswith(("http://", "https://", "data:")):
            continue
        full_path = base_dir / rel_path
        if not full_path.exists():
            errors.append(f"Missing referenced asset: '{rel_path}' (expected at {full_path})")
    return errors


def check_dom_order(html_text: str) -> List[str]:
    """
    Ensure container rectangles do not cover earlier connector lines.
    If a semi-transparent container rect is drawn after a connector that passes through it,
    it washes out the connector line.
    """
    errors = []

    # Locate all container rects with partial fill-opacity and their bounding box attributes
    container_pattern = re.compile(
        r'<rect\s+[^>]*?x=["\'](\d+)["\'][^>]*?y=["\'](\d+)["\'][^>]*?width=["\'](\d+)["\'][^>]*?height=["\'](\d+)["\'][^>]*?fill-opacity=["\'](?!1(?:\.0+)?["\'])',
        re.IGNORECASE
    )
    # Locate all line and path elements with their positions
    line_pattern = re.compile(r'<line\s+[^>]*?x1=["\'](\d+)["\'][^>]*?y1=["\'](\d+)["\'][^>]*?x2=["\'](\d+)["\'][^>]*?y2=["\'](\d+)["\']', re.IGNORECASE)

    containers = []
    for match in container_pattern.finditer(html_text):
        x, y, w, h = map(int, match.groups())
        containers.append({
            "start": match.start(),
            "x1": x, "y1": y, "x2": x + w, "y2": y + h
        })

    lines = []
    for match in line_pattern.finditer(html_text):
        x1, y1, x2, y2 = map(int, match.groups())
        lines.append({
            "start": match.start(),
            "x1": min(x1, x2), "y1": min(y1, y2),
            "x2": max(x1, x2), "y2": max(y1, y2)
        })

    for c in containers:
        for l in lines:
            # If line is drawn BEFORE container in DOM, but line intersects container bounds:
            if l["start"] < c["start"]:
                # Check bounding box overlap
                overlap_x = max(c["x1"], l["x1"]) < min(c["x2"], l["x2"])
                overlap_y = max(c["y1"], l["y1"]) < min(c["y2"], l["y2"])
                if overlap_x and overlap_y:
                    errors.append(
                        f"Container rect at ({c['x1']}, {c['y1']}) is rendered after a connector line that enters its bounds. "
                        "Move the container background rect before the connector line in DOM order to prevent fill opacity from washing out the line."
                    )
                    break

    return errors


def _iter_outer_zones(html_text: str) -> List[dict]:
    """Filled outer containers (rx != 12), unique by box."""
    seen = set()
    zones = []
    for m in re.finditer(
        r'<rect\s+[^>]*?x=["\'](\d+)["\'][^>]*?y=["\'](\d+)["\'][^>]*?width=["\'](\d+)["\'][^>]*?height=["\'](\d+)["\'][^>]*?rx=["\'](?!12["\'])\d+["\']',
        html_text,
        re.IGNORECASE,
    ):
        x, y, w, h = map(int, m.groups())
        box = (x, y, w, h)
        if w < 120 or h < 80 or box in seen:
            continue
        seen.add(box)
        zones.append({"x": x, "y": y, "w": w, "h": h})
    return zones


def _iter_node_cards(html_text: str) -> List[dict]:
    cards = []
    for m in re.finditer(
        r'<g\s+[^>]*?transform=["\']translate\((\d+),\s*(\d+)\)["\']\s*>(.*?)</g>',
        html_text,
        re.DOTALL | re.IGNORECASE,
    ):
        body = m.group(3)
        if 'width="60"' not in body or 'height="60"' not in body:
            continue
        cards.append({
            "x": int(m.group(1)),
            "y": int(m.group(2)),
            "content_h": _card_label_metrics(body)[2],
        })
    return cards


def _cluster_pads(box: dict, cards: List[dict]) -> Optional[dict]:
    inside = [
        card
        for card in cards
        if box["x"] <= card["x"] <= box["x"] + box["w"]
        and box["y"] <= card["y"] <= box["y"] + box["h"]
    ]
    if not inside:
        return None
    content_left = min(card["x"] for card in inside)
    content_right = max(card["x"] + 60 for card in inside)
    content_top = min(card["y"] for card in inside)
    content_bottom = max(card["y"] + card["content_h"] for card in inside)
    return {
        "left": content_left - box["x"],
        "right": box["x"] + box["w"] - content_right,
        "top": content_top - box["y"],
        "bottom": box["y"] + box["h"] - content_bottom,
        "content_h": max(c["content_h"] for c in inside),
    }


def _padding_balance_errors(
    box: dict,
    cards: List[dict],
    *,
    max_diff: int,
    label: str,
    min_bottom: Optional[float] = None,
    check_vertical: bool = True,
) -> List[str]:
    pads = _cluster_pads(box, cards)
    if not pads:
        return []
    errors = []
    if min_bottom is not None and pads["bottom"] < min_bottom:
        errors.append(
            f"{label} at ({box['x']}, {box['y']}) has insufficient bottom padding "
            f"({pads['bottom']:.1f}px < {min_bottom}px). Subtitles collide with the border. "
            "Grow the box or raise the cards."
        )
        return errors
    h_diff = abs(pads["left"] - pads["right"])
    v_diff = abs(pads["top"] - pads["bottom"])
    if h_diff > max_diff:
        errors.append(
            f"{label} at ({box['x']}, {box['y']}) is not horizontally centered: "
            f"left pad={pads['left']:.1f}px vs right pad={pads['right']:.1f}px "
            f"(diff={h_diff:.1f}px > {max_diff}px). Nudge the card cluster so left ≈ right."
        )
    if check_vertical and v_diff > max_diff:
        errors.append(
            f"{label} at ({box['x']}, {box['y']}) is not vertically centered: "
            f"top pad={pads['top']:.1f}px vs bottom pad={pads['bottom']:.1f}px "
            f"(diff={v_diff:.1f}px > {max_diff}px). Nudge so space above the tiles matches "
            "space below the labels."
        )
    return errors


def _cards_in_box(box: dict, cards: List[dict]) -> List[dict]:
    return [
        card
        for card in cards
        if box["x"] <= card["x"] <= box["x"] + box["w"]
        and box["y"] <= card["y"] <= box["y"] + box["h"]
    ]


def _card_rows(cards: List[dict]) -> List[List[dict]]:
    rows: List[List[dict]] = []
    for card in sorted(cards, key=lambda c: (c["y"], c["x"])):
        if rows and abs(card["y"] - rows[-1][0]["y"]) <= 8:
            rows[-1].append(card)
        else:
            rows.append([card])
    return rows


def _row_even_fill_errors(box: dict, cards: List[dict], *, side_max: int, label: str) -> List[str]:
    errors = []
    for row in _card_rows(cards):
        if len(row) < 2:
            continue
        xs = sorted(c["x"] for c in row)
        left = xs[0] - box["x"]
        right = box["x"] + box["w"] - (xs[-1] + 60)
        if max(left, right) > side_max:
            errors.append(
                f"{label} at ({box['x']}, {box['y']}) row y={row[0]['y']} leaves empty side space "
                f"(left={left:.0f}px right={right:.0f}px > {side_max}px). "
                "Spread the cards across the box with even gaps (do not pack them as a centered cluster)."
            )
        gaps = [xs[i + 1] - xs[i] - 60 for i in range(len(xs) - 1)]
        if gaps and max(gaps) - min(gaps) > ROW_GAP_UNEVEN:
            errors.append(
                f"{label} at ({box['x']}, {box['y']}) row y={row[0]['y']} has uneven gaps "
                f"({min(gaps):.0f}–{max(gaps):.0f}px). Equalize spacing between cards."
            )
    return errors


def check_row_even_fill(html_text: str) -> List[str]:
    """Rows of 2+ cards must span their box instead of sitting as a tight centered group."""
    errors = []
    cards = _iter_node_cards(html_text)
    for zone in _iter_outer_zones(html_text):
        errors.extend(
            _row_even_fill_errors(
                zone,
                _cards_in_box(zone, cards),
                side_max=ROW_SIDE_PAD_MAX,
                label="Zone",
            )
        )
    for m in re.finditer(r"<rect\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        if "stroke-dasharray" not in attrs or not re.search(r'rx=["\']12["\']', attrs):
            continue
        x, y, w, h = (
            _attr_int(attrs, "x"),
            _attr_int(attrs, "y"),
            _attr_int(attrs, "width"),
            _attr_int(attrs, "height"),
        )
        if None in (x, y, w, h):
            continue
        box = {"x": x, "y": y, "w": w, "h": h}
        errors.extend(
            _row_even_fill_errors(
                box,
                _cards_in_box(box, cards),
                side_max=INNER_ROW_SIDE_PAD_MAX,
                label="Inner dashed frame",
            )
        )
    return errors


def check_inner_frame_pills(html_text: str) -> List[str]:
    """Every dashed rx=12 frame needs a dashed pill, min width from that pill, pill centered on the top edge."""
    errors = []
    pills = []
    for m in re.finditer(
        r'<g\s+[^>]*?transform=["\']translate\((\d+),\s*(\d+)\)["\']\s*>(.*?)</g>',
        html_text,
        re.DOTALL | re.IGNORECASE,
    ):
        gx, gy = int(m.group(1)), int(m.group(2))
        body = m.group(3)
        if 'height="22"' not in body or 'rx="11"' not in body:
            continue
        if 'width="60"' in body and 'height="60"' in body:
            continue
        wm = re.search(r'<rect\s+[^>]*?width=["\'](\d+(?:\.\d+)?)["\']', body, re.IGNORECASE)
        pills.append({
            "x": gx,
            "y": gy,
            "w": float(wm.group(1)) if wm else 0.0,
            "dashed": "stroke-dasharray" in body,
        })

    for m in re.finditer(r"<rect\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        if "stroke-dasharray" not in attrs or not re.search(r'rx=["\']12["\']', attrs):
            continue
        x, y, w, h = (
            _attr_int(attrs, "x"),
            _attr_int(attrs, "y"),
            _attr_int(attrs, "width"),
            _attr_int(attrs, "height"),
        )
        if None in (x, y, w, h):
            continue
        expected_y = y - 10
        match = next(
            (
                p
                for p in pills
                if p["dashed"]
                and abs(p["y"] - expected_y) <= 8
                and x - 8 <= p["x"] <= x + w
            ),
            None,
        )
        if not match:
            errors.append(
                f"Inner dashed frame at ({x}, {y}) has no dashed header pill. "
                "Add a zone-style pill on the top edge (stroke-dasharray, 14×14 logo + uppercase name) "
                "so the dashed box has a reason (runtime, spa, queue, …)."
            )
            continue
        min_w = match["w"] + 2 * INNER_PILL_INSET
        if w < min_w:
            errors.append(
                f"Inner dashed frame at ({x}, {y}) width={w}px is narrower than its pill "
                f"({match['w']:.0f}px) + {INNER_PILL_INSET}px side inset (need ≥ {min_w:.0f}px). "
                "Grow the frame so the dashed pill sits on the top edge with air on both sides."
            )
        pill_cx = match["x"] + match["w"] / 2
        frame_cx = x + w / 2
        if abs(pill_cx - frame_cx) > INNER_PILL_CENTER_SLACK:
            errors.append(
                f"Inner dashed pill at translate({match['x']}, {match['y']}) is not centered "
                f"on the frame (pill center={pill_cx:.0f} vs frame center={frame_cx:.0f}). "
                "Sit the dashed pill on the top-center of the frame."
            )
        cards = _iter_node_cards(html_text)
        inside = _cards_in_box({"x": x, "y": y, "w": w, "h": h}, cards)
        if inside:
            pill_bottom = match["y"] + 22
            card_top = min(c["y"] for c in inside)
            gap = card_top - pill_bottom
            if gap < INNER_PILL_CARD_GAP:
                errors.append(
                    f"Inner dashed frame at ({x}, {y}) leaves only {gap:.0f}px between the pill "
                    f"and the cards (need ≥ {INNER_PILL_CARD_GAP}px). Drop the tiles and grow the frame."
                )
    return errors


def check_inner_frame_centering(html_text: str) -> List[str]:
    """Cards inside a dashed rx=12 runtime frame must be centered (not down/left)."""
    errors = []
    cards = _iter_node_cards(html_text)
    for m in re.finditer(r"<rect\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        if "stroke-dasharray" not in attrs:
            continue
        if not re.search(r'rx=["\']12["\']', attrs):
            continue
        x, y, w, h = (
            _attr_int(attrs, "x"),
            _attr_int(attrs, "y"),
            _attr_int(attrs, "width"),
            _attr_int(attrs, "height"),
        )
        if None in (x, y, w, h):
            continue
        errors.extend(
            _padding_balance_errors(
                {"x": x, "y": y, "w": w, "h": h},
                cards,
                max_diff=INNER_CENTER_MAX_PAD_DIFF,
                label="Inner dashed frame",
                min_bottom=8,
            )
        )
    return errors


def _iter_dashed_frames(html_text: str) -> List[dict]:
    frames = []
    for m in re.finditer(r"<rect\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        if "stroke-dasharray" not in attrs or not re.search(r'rx=["\']12["\']', attrs):
            continue
        x, y, w, h = (
            _attr_int(attrs, "x"),
            _attr_int(attrs, "y"),
            _attr_int(attrs, "width"),
            _attr_int(attrs, "height"),
        )
        if None in (x, y, w, h):
            continue
        frames.append({"x": x, "y": y, "w": w, "h": h})
    return frames


def check_zone_centering(html_text: str) -> List[str]:
    """Outer zones: even L/R. Short bars even T/B. Supporting cards sit in the leftover below an inner frame."""
    errors = []
    cards = _iter_node_cards(html_text)
    frames = _iter_dashed_frames(html_text)
    for zone in _iter_outer_zones(html_text):
        inside = _cards_in_box(zone, cards)
        zone_frames = [
            f
            for f in frames
            if zone["x"] <= f["x"] <= zone["x"] + zone["w"]
            and zone["y"] <= f["y"] <= zone["y"] + zone["h"]
        ]
        supporting: List[dict] = []
        frame_bot = 0.0
        if zone_frames:
            frame_bot = max(f["y"] + f["h"] for f in zone_frames)
            supporting = [c for c in inside if c["y"] >= frame_bot]
        errors.extend(
            _padding_balance_errors(
                zone,
                cards,
                max_diff=ZONE_CENTER_MAX_PAD_DIFF,
                label="Zone",
                min_bottom=MIN_BOTTOM_PAD,
                check_vertical=not supporting,
            )
        )
        if not supporting:
            continue
        content_top = min(c["y"] for c in supporting)
        content_bottom = max(c["y"] + c["content_h"] for c in supporting)
        above = content_top - frame_bot
        below = zone["y"] + zone["h"] - content_bottom
        if below < MIN_BOTTOM_PAD:
            errors.append(
                f"Zone at ({zone['x']}, {zone['y']}) supporting cards have only {below:.1f}px "
                f"below the labels (< {MIN_BOTTOM_PAD}px)."
            )
            continue
        if abs(above - below) > ZONE_CENTER_MAX_PAD_DIFF:
            errors.append(
                f"Zone at ({zone['x']}, {zone['y']}) supporting cards are not vertically even "
                f"in the leftover below the inner frame: gap above={above:.1f}px vs below={below:.1f}px "
                f"(diff={abs(above - below):.1f}px > {ZONE_CENTER_MAX_PAD_DIFF}px). "
                "Drop or raise Tailwind/Zod-style nodes so the shaft and the bottom pad match."
            )
    return errors


def check_fill_stroke_mask_separation(html_text: str) -> List[str]:
    """
    Ensure container surfaces do NOT apply a mask directly to their semi-transparent fill.
    Masks must ONLY be applied to stroked border rectangles (fill="none"), never to fill surfaces,
    to prevent holes and discoloration in container backgrounds.
    """
    errors = []
    rect_pattern = re.compile(r'<rect\s+([^>]*?)>', re.IGNORECASE)
    for m in rect_pattern.finditer(html_text):
        tag = m.group(1)
        if 'mask="url(' in tag and 'fill-opacity=' in tag and 'fill="none"' not in tag:
            x_m = re.search(r'x=["\'](\d+)["\']', tag)
            y_m = re.search(r'y=["\'](\d+)["\']', tag)
            pos = f"({x_m.group(1)}, {y_m.group(1)})" if x_m and y_m else ""
            errors.append(
                f"Container <rect> {pos} has both fill-opacity and mask applied directly. "
                'Separate fill and stroke: render continuous fill <rect fill="..." fill-opacity="..." stroke="none"/> without mask, '
                'and apply border-gap-mask only to stroked border <rect fill="none" stroke="..."/> inside <g mask="...">.'
            )
    return errors


def check_toolchain_vertical_gap(html_text: str) -> List[str]:
    """
    Verify that the vertical gap between top runtime containers and the bottom toolchain container
    is at least 50px (recommended 60-80px) to allow deployment arrows and labels to float with 24px+ clearance.
    """
    errors = []
    container_pattern = re.compile(
        r'<rect\s+[^>]*?x=["\'](\d+)["\'][^>]*?y=["\'](\d+)["\'][^>]*?width=["\'](\d+)["\'][^>]*?height=["\'](\d+)["\'][^>]*?rx=["\'](?!12["\'])\d+["\']',
        re.IGNORECASE
    )
    top_bottoms = []
    toolchain_tops = []

    seen = set()
    for m in container_pattern.finditer(html_text):
        x, y, w, h = map(int, m.groups())
        box = (x, y, w, h)
        if box in seen or w < 120 or h < 80:
            continue
        seen.add(box)
        if y >= 480:  # Bottom toolchain container
            toolchain_tops.append(y)
        else:  # Top runtime containers
            top_bottoms.append(y + h)

    if top_bottoms and toolchain_tops:
        max_top_bottom = max(top_bottoms)
        min_toolchain_top = min(toolchain_tops)
        gap = min_toolchain_top - max_top_bottom
        if gap < 45:
            errors.append(
                f"Insufficient vertical gap ({gap}px < 45px) between top containers (bottom at y={max_top_bottom}) "
                f"and toolchain container (top at y={min_toolchain_top}). Increase gap to 60-80px so deployment arrow and label float with 24px+ clearance."
            )
    return errors


def check_text_collisions(html_text: str) -> List[str]:
    """
    Detect overlapping text labels across the diagram (e.g. bus label colliding with card subtitle or title).
    """
    errors = []
    text_pattern = re.compile(r'<text\s+([^>]*?)>(.*?)</text>', re.DOTALL | re.IGNORECASE)
    texts = []

    for m in text_pattern.finditer(html_text):
        attrs = m.group(1)
        content = re.sub(r'<[^>]+>', '', m.group(2)).strip()
        if not content or len(content) > 60 or "<tspan" in m.group(2).lower():
            continue

        x_m = re.search(r'x=["\']([\d.]+)["\']', attrs)
        y_m = re.search(r'y=["\']([\d.]+)["\']', attrs)
        if not x_m or not y_m:
            continue
        tx, ty = float(x_m.group(1)), float(y_m.group(1))

        # Add translation from parent <g transform="translate(...)"> if present
        preceding = html_text[:m.start()]
        last_g = preceding.rfind('<g transform="translate(')
        last_g_close = preceding.rfind('</g>')
        if last_g > last_g_close:
            g_match = re.search(r'translate\((\d+),\s*(\d+)\)', preceding[last_g:])
            if g_match:
                gx, gy = float(g_match.group(1)), float(g_match.group(2))
                tx += gx
                ty += gy

        fs_m = re.search(r'font-size=["\']([\d.]+)["\']', attrs)
        fs = float(fs_m.group(1)) if fs_m else 9.5
        char_w = fs * 0.62
        tw = max(len(content) * char_w, 20)
        th = fs * 0.9

        anchor = 'middle' if 'text-anchor="middle"' in attrs else ('end' if 'text-anchor="end"' in attrs else 'start')
        if anchor == 'middle':
            x1, x2 = tx - tw/2, tx + tw/2
        elif anchor == 'end':
            x1, x2 = tx - tw, tx
        else:
            x1, x2 = tx, tx + tw

        y1 = ty - th
        y2 = ty + 2

        texts.append({'text': content, 'x1': x1, 'x2': x2, 'y1': y1, 'y2': y2, 'tx': int(tx), 'ty': int(ty)})

    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            t1, t2 = texts[i], texts[j]
            # Vertical overlap check
            if max(t1['y1'], t2['y1']) < min(t1['y2'], t2['y2']):
                # Horizontal overlap check
                if max(t1['x1'], t2['x1']) < min(t1['x2'], t2['x2']):
                    errors.append(
                        f"Text label '{t1['text']}' at ({t1['tx']}, {t1['ty']}) overlaps with '{t2['text']}' at ({t2['tx']}, {t2['ty']}). "
                        "Reposition labels to maintain at least 16px clearance."
                    )

    return errors


def check_label_boundary_collisions(html_text: str) -> List[str]:
    """
    Detect connector text labels that cross container vertical borders
    without a protective backing rect or stroke halo, which causes borders to bleed through text.
    """
    errors = []

    # Find all container rects (width >= 120, height >= 80) and their vertical border segments
    container_pattern = re.compile(
        r'<rect\s+[^>]*?x=["\'](\d+)["\'][^>]*?y=["\'](\d+)["\'][^>]*?width=["\'](\d+)["\'][^>]*?height=["\'](\d+)["\'][^>]*?rx=["\'](?!12["\'])\d+["\']',
        re.IGNORECASE
    )
    v_borders = []
    for m in container_pattern.finditer(html_text):
        x, y, w, h = map(int, m.groups())
        if w >= 120 and h >= 80:
            v_borders.append({"x": x, "y1": y, "y2": y + h})
            v_borders.append({"x": x + w, "y1": y, "y2": y + h})

    # Find mask cutout rects (black rects inside <mask id="..."> that cut clean gaps in container borders)
    mask_cutouts = []
    mask_pattern = re.compile(
        r'<mask\s+[^>]*?id=["\'](.*?)["\'][^>]*?>(.*?)</mask>',
        re.DOTALL | re.IGNORECASE
    )
    for mask_m in mask_pattern.finditer(html_text):
        mask_body = mask_m.group(2)
        cutout_rect_pattern = re.compile(
            r'<rect\s+[^>]*?x=["\'](\d+)["\'][^>]*?y=["\'](\d+)["\'][^>]*?width=["\'](\d+)["\'][^>]*?height=["\'](\d+)["\'][^>]*?fill=["\'](?:black|#000|#000000)["\']',
            re.IGNORECASE
        )
        for rm in cutout_rect_pattern.finditer(mask_body):
            mx, my, mw, mh = map(int, rm.groups())
            mask_cutouts.append({"x1": mx, "y1": my, "x2": mx + mw, "y2": my + mh})

    # Find backing rects (small rects height <= 24, width <= 200)
    backing_rect_pattern = re.compile(
        r'<rect\s+[^>]*?x=["\'](\d+)["\'][^>]*?y=["\'](\d+)["\'][^>]*?width=["\'](\d+)["\'][^>]*?height=["\'](\d+)["\']',
        re.IGNORECASE
    )
    backing_rects = []
    for m in backing_rect_pattern.finditer(html_text):
        x, y, w, h = map(int, m.groups())
        if h <= 24 and w <= 200:
            backing_rects.append({"x1": x, "y1": y, "x2": x + w, "y2": y + h})

    # Find text elements
    text_pattern = re.compile(
        r'<text\s+[^>]*?x=["\'](\d+)["\'][^>]*?y=["\'](\d+)["\'][^>]*?>(.*?)</text>',
        re.DOTALL | re.IGNORECASE
    )
    for m in text_pattern.finditer(html_text):
        tx, ty = int(m.group(1)), int(m.group(2))
        tag_str = m.group(0)
        text_content = re.sub(r'<[^>]+>', '', m.group(3)).strip()

        if (
            not text_content
            or "<tspan" in m.group(3).lower()
            or ty in (60, 78, 80, 82, 84, 86, 96, 98, 100, 104, 106)
            or len(text_content) > 40
        ):
            continue

        # Approximate text width based on font-size
        fs_m = re.search(r'font-size=["\']([\d.]+)["\']', tag_str)
        font_size = float(fs_m.group(1)) if fs_m else 9.5
        char_w = font_size * 0.62
        text_w = max(len(text_content) * char_w, 24)

        if 'text-anchor="middle"' in tag_str:
            text_left = tx - text_w / 2
            text_right = tx + text_w / 2
        elif 'text-anchor="end"' in tag_str:
            text_left = tx - text_w
            text_right = tx
        else:
            text_left = tx
            text_right = tx + text_w

        # Check if text has a stroke halo
        has_halo = 'paint-order="stroke fill"' in tag_str or 'stroke="#f8fafc"' in tag_str

        # Check if text has a backing rect
        has_backing_rect = any(
            r["x1"] <= tx <= r["x2"] and abs(r["y1"] - (ty - 14)) <= 10
            for r in backing_rects
        )

        # Check if text has a mask cutout gap on intersecting borders
        has_mask_gap = any(
            r["x1"] <= tx <= r["x2"] and r["y1"] <= ty <= r["y2"]
            for r in mask_cutouts
        )

        if has_halo or has_backing_rect or has_mask_gap:
            continue

        # Check if any container vertical border intersects this text
        for b in v_borders:
            if b["y1"] <= ty <= b["y2"] and text_left < b["x"] < text_right:
                errors.append(
                    f"Text label '{text_content}' at ({tx}, {ty}) crosses container border at x={b['x']} without border masking or clearance. "
                    'Apply a container <mask id="..."> with black cutout rects (recommended, breaks border line cleanly above text without covering arrows) '
                    'so container borders do not bleed through the label.'
                )
                break

    return errors


def _attr_int(attrs: str, name: str) -> Optional[int]:
    m = re.search(rf'{name}=["\'](-?[\d.]+)["\']', attrs, re.IGNORECASE)
    return int(float(m.group(1))) if m else None


def _path_axis_segments(d: str) -> List[Tuple[float, float, float, float]]:
    """Walk M/H/V/L/Q and emit axis-aligned segments (Q uses the end point)."""
    segs: List[Tuple[float, float, float, float]] = []
    x = y = 0.0
    for cmd, raw in re.findall(r"([MLHVCSQTAZmlhvcsqtaz])([^MLHVCSQTAZmlhvcsqtaz]*)", d):
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", raw)]
        c = cmd.upper()
        if c == "M" and len(nums) >= 2:
            x, y = nums[0], nums[1]
        elif c == "H" and nums:
            nx = nums[0]
            segs.append((x, y, nx, y))
            x = nx
        elif c == "V" and nums:
            ny = nums[0]
            segs.append((x, y, x, ny))
            y = ny
        elif c == "L" and len(nums) >= 2:
            nx, ny = nums[0], nums[1]
            segs.append((x, y, nx, ny))
            x, y = nx, ny
        elif c == "Q" and len(nums) >= 4:
            nx, ny = nums[2], nums[3]
            segs.append((x, y, nx, ny))
            x, y = nx, ny
    return segs


def _solid_connector_segments(html_text: str) -> List[Tuple[float, float, float, float]]:
    segs: List[Tuple[float, float, float, float]] = []
    for m in re.finditer(r"<line\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        if "stroke-dasharray" in attrs:
            continue
        x1, y1, x2, y2 = (
            _attr_int(attrs, "x1"),
            _attr_int(attrs, "y1"),
            _attr_int(attrs, "x2"),
            _attr_int(attrs, "y2"),
        )
        if None not in (x1, y1, x2, y2):
            segs.append((float(x1), float(y1), float(x2), float(y2)))
    for m in re.finditer(r"<path\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        if "stroke-dasharray" in attrs:
            continue
        d_m = re.search(r'd=["\']([^"\']+)["\']', attrs)
        if d_m:
            segs.extend(_path_axis_segments(d_m.group(1)))
    return segs


def _segment_crosses_vertical(
    seg: Tuple[float, float, float, float], bx: float, y1: float, y2: float
) -> List[float]:
    sx1, sy1, sx2, sy2 = seg
    xs, xe = min(sx1, sx2), max(sx1, sx2)
    if xe - xs < 1:
        return []
    if not (xs < bx < xe):
        return []
    t = (bx - sx1) / (sx2 - sx1) if sx2 != sx1 else 0.0
    iy = sy1 + t * (sy2 - sy1)
    if y1 - 1 <= iy <= y2 + 1:
        return [iy]
    return []


def check_solid_border_gaps(html_text: str) -> List[str]:
    """
    Solid connectors that cross a container vertical border need a mask cutout.
    Cutouts with no solid crossing are orphan gaps.
    Dashed / dotted strokes are exempt and must not justify a cutout.
    """
    errors = []
    container_pattern = re.compile(
        r'<rect\s+[^>]*?x=["\'](\d+)["\'][^>]*?y=["\'](\d+)["\'][^>]*?width=["\'](\d+)["\'][^>]*?height=["\'](\d+)["\'][^>]*?rx=["\'](?!12["\'])\d+["\']',
        re.IGNORECASE,
    )
    v_borders = []
    for m in container_pattern.finditer(html_text):
        x, y, w, h = map(int, m.groups())
        if w >= 120 and h >= 80:
            v_borders.append({"x": x, "y1": y, "y2": y + h})
            v_borders.append({"x": x + w, "y1": y, "y2": y + h})

    mask_cutouts = []
    for mask_m in re.finditer(
        r'<mask\s+[^>]*?id=["\'](.*?)["\'][^>]*?>(.*?)</mask>',
        html_text,
        re.DOTALL | re.IGNORECASE,
    ):
        for rm in re.finditer(
            r'<rect\s+[^>]*?x=["\'](\d+)["\'][^>]*?y=["\'](\d+)["\'][^>]*?width=["\'](\d+)["\'][^>]*?height=["\'](\d+)["\'][^>]*?fill=["\'](?:black|#000|#000000)["\']',
            mask_m.group(2),
            re.IGNORECASE,
        ):
            mx, my, mw, mh = map(int, rm.groups())
            mask_cutouts.append({"x1": mx, "y1": my, "x2": mx + mw, "y2": my + mh})

    hits = []
    for seg in _solid_connector_segments(html_text):
        for b in v_borders:
            for iy in _segment_crosses_vertical(seg, b["x"], b["y1"], b["y2"]):
                hits.append({"bx": b["x"], "iy": iy})

    def covered(bx: float, iy: float) -> bool:
        return any(c["x1"] <= bx <= c["x2"] and c["y1"] <= iy <= c["y2"] for c in mask_cutouts)

    seen_missing = set()
    for hit in hits:
        key = (int(hit["bx"]), int(round(hit["iy"] / 2) * 2))
        if key in seen_missing:
            continue
        if not covered(hit["bx"], hit["iy"]):
            seen_missing.add(key)
            errors.append(
                f"Solid connector crosses container border at x={int(hit['bx'])}, y={int(hit['iy'])} "
                "without a border-gap-mask cutout. Add a black cutout (~20x16) on that crossing. "
                "Dashed connectors are exempt and should not get cutouts."
            )

    for c in mask_cutouts:
        cy = (c["y1"] + c["y2"]) / 2
        cx = (c["x1"] + c["x2"]) / 2
        near_border = [b for b in v_borders if abs(b["x"] - cx) <= 16 and b["y1"] <= cy <= b["y2"]]
        if not near_border:
            continue
        justified = any(
            abs(h["bx"] - b["x"]) < 1 and c["y1"] <= h["iy"] <= c["y2"]
            for b in near_border
            for h in hits
        )
        if not justified:
            errors.append(
                f"Border-gap-mask cutout at ({c['x1']}, {c['y1']}) does not sit on a solid connector "
                "crossing (dashed lines do not count). Remove the orphan gap so the border stays continuous."
            )

    return errors


def _path_q_controls(d: str) -> List[Tuple[float, float]]:
    controls: List[Tuple[float, float]] = []
    for cmd, raw in re.findall(r"([MLHVCSQTAZmlhvcsqtaz])([^MLHVCSQTAZmlhvcsqtaz]*)", d):
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", raw)]
        if cmd.upper() == "Q" and len(nums) >= 2:
            controls.append((nums[0], nums[1]))
    return controls


def _point_to_segment(
    px: float, py: float, seg: Tuple[float, float, float, float]
) -> Tuple[float, bool]:
    x1, y1, x2, y2 = seg
    dx, dy = x2 - x1, y2 - y1
    length_sq = dx * dx + dy * dy
    if length_sq < 1.0:
        dist = ((px - x1) ** 2 + (py - y1) ** 2) ** 0.5
        return dist, True
    t = ((px - x1) * dx + (py - y1) * dy) / length_sq
    t_clamped = max(0.0, min(1.0, t))
    qx, qy = x1 + t_clamped * dx, y1 + t_clamped * dy
    dist = ((px - qx) ** 2 + (py - qy) ** 2) ** 0.5
    near_end = t_clamped < 0.05 or t_clamped > 0.95
    return dist, near_end


def check_filleted_t_junctions(html_text: str) -> List[str]:
    """A Q control point on a T-junction means the confluence was rounded."""
    errors = []
    elements = []
    for m in re.finditer(r"<line\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        x1, y1, x2, y2 = (
            _attr_int(attrs, "x1"),
            _attr_int(attrs, "y1"),
            _attr_int(attrs, "x2"),
            _attr_int(attrs, "y2"),
        )
        if None in (x1, y1, x2, y2):
            continue
        elements.append({
            "dashed": "stroke-dasharray" in attrs,
            "segs": [(float(x1), float(y1), float(x2), float(y2))],
            "q": [],
        })
    for m in re.finditer(r"<path\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        d_m = re.search(r'd=["\']([^"\']+)["\']', attrs)
        if not d_m:
            continue
        d = d_m.group(1)
        elements.append({
            "dashed": "stroke-dasharray" in attrs,
            "segs": _path_axis_segments(d),
            "q": _path_q_controls(d),
        })

    t_pts: List[Tuple[float, float]] = []
    for i, src in enumerate(elements):
        if src["dashed"]:
            continue
        for x1, y1, x2, y2 in src["segs"]:
            for ep in ((x1, y1), (x2, y2)):
                for j, other in enumerate(elements):
                    if i == j or other["dashed"]:
                        continue
                    for seg in other["segs"]:
                        dist, near_end = _point_to_segment(ep[0], ep[1], seg)
                        if dist <= 2.5 and not near_end:
                            t_pts.append(ep)

    seen = set()
    for el in elements:
        for cx, cy in el["q"]:
            for tx, ty in t_pts:
                if (cx - tx) ** 2 + (cy - ty) ** 2 <= 144:
                    key = (int(round(cx)), int(round(cy)))
                    if key in seen:
                        continue
                    seen.add(key)
                    errors.append(
                        f"Rounded Q at ({key[0]}, {key[1]}) sits on a T-junction. "
                        "Keep confluence corners sharp (H/V); use r=8 Q only on solo turns."
                    )
    return errors


def check_mask_user_space(html_text: str) -> List[str]:
    if "border-gap-mask" not in html_text:
        return []
    if 'maskUnits="userSpaceOnUse"' not in html_text:
        return [
            'border-gap-mask must set maskUnits="userSpaceOnUse" and maskContentUnits="userSpaceOnUse" '
            "with a viewBox-sized white rect so cutouts align with connector coordinates."
        ]
    return []


def _all_vertical_segments(html_text: str) -> List[Tuple[float, float, float]]:
    """(x, y_min, y_max) for vertical <line> and path V/L segments, including dashed."""
    segs: List[Tuple[float, float, float]] = []
    for m in re.finditer(r"<line\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        x1, y1, x2, y2 = (
            _attr_int(attrs, "x1"),
            _attr_int(attrs, "y1"),
            _attr_int(attrs, "x2"),
            _attr_int(attrs, "y2"),
        )
        if None in (x1, y1, x2, y2):
            continue
        if abs(x1 - x2) <= 2 and abs(y1 - y2) >= 8:
            segs.append((float((x1 + x2) / 2), float(min(y1, y2)), float(max(y1, y2))))
    for m in re.finditer(r"<path\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        d_m = re.search(r'd=["\']([^"\']+)["\']', attrs)
        if not d_m:
            continue
        for x1, y1, x2, y2 in _path_axis_segments(d_m.group(1)):
            if abs(x1 - x2) <= 2 and abs(y1 - y2) >= 8:
                segs.append(((x1 + x2) / 2, min(y1, y2), max(y1, y2)))
    return segs


def _marker_end_points(html_text: str) -> List[Tuple[float, float]]:
    """Arrowhead tips: line x2/y2 or the last point of a path, only when marker-end is set."""
    points: List[Tuple[float, float]] = []
    for m in re.finditer(r"<line\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        if "marker-end=" not in attrs:
            continue
        x2, y2 = _attr_float(attrs, "x2"), _attr_float(attrs, "y2")
        if x2 is not None and y2 is not None:
            points.append((x2, y2))
    for m in re.finditer(r"<path\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        if "marker-end=" not in attrs:
            continue
        d_m = re.search(r'd=["\']([^"\']+)["\']', attrs)
        if not d_m:
            continue
        segs = _path_axis_segments(d_m.group(1))
        if segs:
            points.append((segs[-1][2], segs[-1][3]))
    return points


def _card_side_for_point(
    px: float, py: float, cx: float, cy: float
) -> Optional[str]:
    """Return 'left'|'right'|'top'|'bottom'|'corner' if the point sits on the tile, else None."""
    on_left = abs(px - cx) <= 4
    on_right = abs(px - (cx + CARD_TILE)) <= 4
    on_top = abs(py - cy) <= 4
    on_bottom = abs(py - (cy + CARD_TILE)) <= 4
    on_x = cx - 4 <= px <= cx + CARD_TILE + 4
    on_y = cy - 4 <= py <= cy + CARD_TILE + 4
    if (on_left or on_right) and (on_top or on_bottom):
        return "corner"
    if on_left and on_y:
        return "left"
    if on_right and on_y:
        return "right"
    if on_top and on_x:
        return "top"
    if on_bottom and on_x:
        return "bottom"
    return None


def _even_from_midpoint(values: List[float], mid: float, slack: float) -> Optional[str]:
    """N>=2 positions must be equally spaced with centroid on mid. None means OK."""
    pts = sorted(values)
    n = len(pts)
    centroid = sum(pts) / n
    if abs(centroid - mid) > slack:
        return f"centroid {centroid:.0f} is off the midpoint {mid:.0f}"
    if pts[-1] - pts[0] < 12:
        return "heads are stacked on the midpoint; space them evenly from the center"
    if n == 2:
        return None
    gaps = [pts[i + 1] - pts[i] for i in range(n - 1)]
    span = max(gaps) - min(gaps)
    if span > slack:
        return f"gaps {', '.join(f'{g:.0f}' for g in gaps)} are not even"
    return None


def check_arrowhead_tile_center(html_text: str) -> List[str]:
    """One head per card side hits the midpoint; several share the side evenly from that midpoint."""
    errors = []
    cards = _iter_node_cards(html_text)
    mid_slack = 10.0
    grouped: dict = {}
    assigned = set()

    for px, py in _marker_end_points(html_text):
        hit = None
        for i, card in enumerate(cards):
            cx, cy = float(card["x"]), float(card["y"])
            side = _card_side_for_point(px, py, cx, cy)
            if side is None:
                continue
            hit = (i, side, cx, cy, px, py)
            break
        if hit is None:
            continue
        i, side, cx, cy, px, py = hit
        assigned.add((round(px, 1), round(py, 1)))
        if side == "corner":
            errors.append(
                f"Arrowhead at ({px:.0f}, {py:.0f}) sits on a card corner at "
                f"translate({int(cx)}, {int(cy)}). Aim at the midpoint of the "
                f"approached side (from above: x={int(cx + 30)}; from the side: y={int(cy + 30)})."
            )
            continue
        grouped.setdefault((i, side, cx, cy), []).append((px, py))

    for (i, side, cx, cy), pts in grouped.items():
        if side == "bottom":
            continue
        along = [p[0] if side == "top" else p[1] for p in pts]
        mid = (cx + CARD_TILE / 2) if side == "top" else (cy + CARD_TILE / 2)
        n = len(along)
        if n == 1:
            if abs(along[0] - mid) > mid_slack:
                axis = "x" if side == "top" else "y"
                errors.append(
                    f"Arrowhead at ({pts[0][0]:.0f}, {pts[0][1]:.0f}) hits the {side} of the card at "
                    f"translate({int(cx)}, {int(cy)}) off-center. Use {axis}={int(mid)} "
                    "(one arrow lands on the side midpoint)."
                )
            continue
        problem = _even_from_midpoint(along, mid, mid_slack)
        if problem:
            errors.append(
                f"{n} arrowheads on the {side} of the card at translate({int(cx)}, {int(cy)}) "
                f"are not evenly spaced from the card midpoint ({problem}). "
                "Keep equal gaps, centered on the side midpoint; do not stack every head on the center."
            )

    errors.extend(_check_zone_edge_landings(html_text, assigned))
    return errors


def _check_zone_edge_landings(html_text: str, card_assigned: set) -> List[str]:
    """A single arrowhead on an outer-zone edge must hit that edge's midpoint."""
    errors = []
    mid_slack = 12.0
    edge_slack = 4.0
    grouped: dict = {}
    for px, py in _marker_end_points(html_text):
        if (round(px, 1), round(py, 1)) in card_assigned:
            continue
        for zi, zone in enumerate(_iter_outer_zones(html_text)):
            zx, zy, zw, zh = float(zone["x"]), float(zone["y"]), float(zone["w"]), float(zone["h"])
            on_left = abs(px - zx) <= edge_slack and zy - edge_slack <= py <= zy + zh + edge_slack
            on_right = abs(px - (zx + zw)) <= edge_slack and zy - edge_slack <= py <= zy + zh + edge_slack
            on_top = abs(py - zy) <= edge_slack and zx - edge_slack <= px <= zx + zw + edge_slack
            on_bottom = abs(py - (zy + zh)) <= edge_slack and zx - edge_slack <= px <= zx + zw + edge_slack
            side = None
            if on_bottom:
                side = "bottom"
            elif on_top:
                side = "top"
            elif on_left:
                side = "left"
            elif on_right:
                side = "right"
            if side is None:
                continue
            grouped.setdefault((zi, side, zx, zy, zw, zh), []).append((px, py))
            break

    for (_zi, side, zx, zy, zw, zh), pts in grouped.items():
        if len(pts) != 1:
            continue
        px, py = pts[0]
        if side in ("top", "bottom"):
            mid = zx + zw / 2
            if abs(px - mid) > mid_slack:
                errors.append(
                    f"Arrowhead at ({px:.0f}, {py:.0f}) hits the {side} of the zone at "
                    f"({int(zx)}, {int(zy)}) {int(zw)}x{int(zh)} off-center. "
                    f"One zone-level arrow lands at x={int(mid)}."
                )
        else:
            mid = zy + zh / 2
            if abs(py - mid) > mid_slack:
                errors.append(
                    f"Arrowhead at ({px:.0f}, {py:.0f}) hits the {side} of the zone at "
                    f"({int(zx)}, {int(zy)}) {int(zw)}x{int(zh)} off-center. "
                    f"One zone-level arrow lands at y={int(mid)}."
                )
    return errors


def check_connector_card_label_overlap(html_text: str) -> List[str]:
    """Vertical connectors must not run through a card's title/subtitle band."""
    errors = []
    cards = _iter_node_cards(html_text)
    seen = set()
    for x, y0, y1 in _all_vertical_segments(html_text):
        for card in cards:
            cx, cy = card["x"], card["y"]
            if not (cx <= x <= cx + 60):
                continue
            band_top = cy + CARD_LABEL_BAND_TOP
            band_bot = cy + CARD_LABEL_BAND_BOT
            if max(y0, band_top) < min(y1, band_bot):
                key = (int(round(x)), cx, cy)
                if key in seen:
                    continue
                seen.add(key)
                errors.append(
                    f"Vertical connector at x={int(round(x))} crosses card labels at "
                    f"translate({cx}, {cy}) (title/subtitle band y={band_top}-{band_bot}). "
                    "Stop the arrow below the subtitle (card_y + 100 + 4), not at the icon tile."
                )
    return errors


def check_supporting_arrow_shaft(html_text: str) -> List[str]:
    """Stacked supporting arrows need a visible shaft in the gap below the parent labels."""
    errors = []
    by_x: dict = {}
    for card in _iter_node_cards(html_text):
        by_x.setdefault(card["x"], []).append(card["y"])
    verts = _all_vertical_segments(html_text)
    seen = set()
    for cx, ys in by_x.items():
        ys = sorted(ys)
        for i in range(len(ys) - 1):
            y_top, y_bot = ys[i], ys[i + 1]
            if y_bot < y_top + 80:
                continue
            gap0, gap1 = y_top + CARD_LABEL_BAND_BOT, float(y_bot)
            for vx, y0, y1 in verts:
                if not (cx <= vx <= cx + 60):
                    continue
                lo, hi = max(y0, gap0), min(y1, gap1)
                if hi - lo < 8:
                    continue
                if hi - lo < 24:
                    key = (int(round(vx)), cx, y_top, y_bot)
                    if key in seen:
                        continue
                    seen.add(key)
                    errors.append(
                        f"Supporting arrow at x={int(round(vx))} between cards y={y_top} and y={y_bot} "
                        f"has only {int(hi - lo)}px of shaft (< 24px). Drop the lower card so the arrow "
                        "sits in the gap below the parent subtitle (and below any inner dashed frame)."
                    )
    return errors


def check_card_label_clearance(html_text: str) -> List[str]:
    """Titles must sit below the 60px icon tile; stacked cards must not overlap subtitles."""
    errors = []
    stacked: List[Tuple[int, int, int]] = []
    for m in re.finditer(
        r'<g\s+[^>]*?transform=["\']translate\((\d+),\s*(\d+)\)["\']\s*>(.*?)</g>',
        html_text,
        re.DOTALL | re.IGNORECASE,
    ):
        gx, gy = int(m.group(1)), int(m.group(2))
        body = m.group(3)
        if 'width="60"' not in body or 'height="60"' not in body:
            continue
        title_y, sub_y, _content_h = _card_label_metrics(body)
        if title_y is not None and title_y < CARD_TITLE_Y_MIN:
            errors.append(
                f"Card at translate({gx}, {gy}) title y={title_y} sits on the icon tile. "
                "Keep the name a little below the 60px card, relative to the group origin."
            )
        if title_y is not None and title_y > CARD_TITLE_Y_MAX:
            errors.append(
                f"Card at translate({gx}, {gy}) title y={title_y} is too far under the icon. "
                "Pull the name up so it still reads as part of the card."
            )
        if title_y is not None and sub_y is not None and sub_y - title_y < 14:
            errors.append(
                f"Card at translate({gx}, {gy}) title/subtitle gap is {sub_y - title_y}px (< 14px)."
            )
        stacked.append((gx, gy, int(sub_y or (CARD_TILE + TITLE_DY_FROM_TILE + SUBTITLE_DY_FROM_TITLE))))

    stacked.sort(key=lambda c: (c[0], c[1]))
    for i in range(len(stacked) - 1):
        x1, y1, sub1 = stacked[i]
        x2, y2, _unused = stacked[i + 1]
        if abs(x1 - x2) > 8:
            continue
        if y2 < y1 + 60 + 12:
            continue
        clearance = y2 - (y1 + sub1)
        if clearance < 8:
            errors.append(
                f"Stacked cards at x={x1} y={y1} and y={y2} overlap labels "
                f"(subtitle clearance {clearance}px < 8px). Increase vertical pitch."
            )
    return errors


def check_tag_balance(html_text: str) -> List[str]:
    """Verify that major SVG tags are properly closed."""
    errors = []
    svg_opens = len(re.findall(r'<svg[\s>]', html_text, re.IGNORECASE))
    svg_closes = len(re.findall(r'</svg>', html_text, re.IGNORECASE))
    if svg_opens != svg_closes:
        errors.append(f"Mismatched <svg> tags: {svg_opens} opened, {svg_closes} closed.")

    symbol_opens = len(re.findall(r'<symbol[\s>]', html_text, re.IGNORECASE))
    symbol_closes = len(re.findall(r'</symbol>', html_text, re.IGNORECASE))
    if symbol_opens != symbol_closes:
        errors.append(f"Mismatched <symbol> tags: {symbol_opens} opened, {symbol_closes} closed.")

    return errors


def check_header_badges(html_text: str) -> List[str]:
    """Zone pills: text y=14, width ≈ 26 + glyph advance + 8."""
    errors = []
    for m in re.finditer(
        r'<g\s+[^>]*?transform=["\']translate\((\d+),\s*(\d+)\)["\']\s*>(.*?)</g>',
        html_text,
        re.DOTALL | re.IGNORECASE,
    ):
        gx, gy = int(m.group(1)), int(m.group(2))
        body = m.group(3)
        if 'height="22"' not in body or 'rx="11"' not in body:
            continue
        if 'width="60"' in body and 'height="60"' in body:
            continue
        wm = re.search(r'<rect\s+[^>]*?width=["\'](\d+(?:\.\d+)?)["\']', body, re.IGNORECASE)
        text_m = re.search(r'<text\s+([^>]*?)>(.*?)</text>', body, re.DOTALL | re.IGNORECASE)
        if not wm or not text_m:
            errors.append(
                f"Header badge at translate({gx}, {gy}) is missing a pill <rect> or <text>."
            )
            continue
        attrs, inner = text_m.group(1), text_m.group(2)
        y = _attr_float(attrs, "y", 0.0) or 0.0
        if abs(y - 14) > 1.6:
            errors.append(
                f"Header badge at translate({gx}, {gy}) text y={y:g} is off the 14×14 icon. "
                "Sit the uppercase on the icon’s vertical center."
            )
        label = html.unescape(re.sub(r"<[^>]+>", "", inner)).strip()
        if not label:
            continue
        estimated = 26 + round(len(label) * HEADER_CHAR_ADVANCE) + 8
        width = float(wm.group(1))
        extra = width - estimated
        if extra > PILL_WIDTH_SLACK:
            errors.append(
                f"Header pill '{label}' width={width:.0f} leaves ~{extra:.0f}px of empty space after the text. "
                "Shrink the pill so the last glyph sits near the right cap."
            )
    return errors


def report_container_padding(html_text: str) -> None:
    """Print measured left/right/top/bottom pads for outer zones and inner dashed frames."""
    cards = _iter_node_cards(html_text)
    print("[REPORT] zone centering (cluster vs box; labels included in bottom):")
    for zone in _iter_outer_zones(html_text):
        pads = _cluster_pads(zone, cards)
        if not pads:
            continue
        print(
            f"  zone ({zone['x']},{zone['y']}) {zone['w']}x{zone['h']}: "
            f"L={pads['left']:.1f} R={pads['right']:.1f} "
            f"h_diff={abs(pads['left'] - pads['right']):.1f}px | "
            f"T={pads['top']:.1f} B={pads['bottom']:.1f} "
            f"v_diff={abs(pads['top'] - pads['bottom']):.1f}px"
        )
    print("[REPORT] inner dashed frames:")
    any_inner = False
    for m in re.finditer(r"<rect\s+([^>]*?)/?>", html_text, re.IGNORECASE):
        attrs = m.group(1)
        if "stroke-dasharray" not in attrs or not re.search(r'rx=["\']12["\']', attrs):
            continue
        x, y, w, h = (
            _attr_int(attrs, "x"),
            _attr_int(attrs, "y"),
            _attr_int(attrs, "width"),
            _attr_int(attrs, "height"),
        )
        if None in (x, y, w, h):
            continue
        pads = _cluster_pads({"x": x, "y": y, "w": w, "h": h}, cards)
        if not pads:
            continue
        any_inner = True
        print(
            f"  inner ({x},{y}) {w}x{h}: "
            f"L={pads['left']:.1f} R={pads['right']:.1f} "
            f"h_diff={abs(pads['left'] - pads['right']):.1f}px | "
            f"T={pads['top']:.1f} B={pads['bottom']:.1f} "
            f"v_diff={abs(pads['top'] - pads['bottom']):.1f}px"
        )
    if not any_inner:
        print("  (none)")


def validate_diagram(html_path: Path, *, report: bool = False) -> int:
    """Run full validation suite on the target architecture diagram."""
    ok, msg = check_file_existence(html_path)
    if not ok:
        print(f"[FAIL] {msg}", file=sys.stderr)
        return 1

    content = html_path.read_text(encoding="utf-8", errors="replace")
    report_container_padding(content)
    base_dir = html_path.parent
    all_errors: List[str] = []

    # 1. Check tag balance
    all_errors.extend(check_tag_balance(content))

    # 2. Check asset references
    all_errors.extend(check_svg_references(content, base_dir))

    # 3. Check DOM ordering (prevent wash-out bug)
    all_errors.extend(check_dom_order(content))

    # 4. Zones: equal pads + even row fill; dashed frames need a dashed pill
    all_errors.extend(check_zone_centering(content))
    all_errors.extend(check_row_even_fill(content))
    all_errors.extend(check_inner_frame_centering(content))
    all_errors.extend(check_inner_frame_pills(content))

    # 5. Check fill/stroke mask separation (prevents holes in container fills)
    all_errors.extend(check_fill_stroke_mask_separation(content))

    # 6. Check toolchain vertical gap (prevents deploy label collisions)
    all_errors.extend(check_toolchain_vertical_gap(content))

    # 7. Check boundary-crossing labels (prevents container borders cutting through text)
    all_errors.extend(check_label_boundary_collisions(content))

    # 8. Check text-to-text collisions (prevents labels overlapping subtitles or arrows)
    all_errors.extend(check_text_collisions(content))

    # 9. Solid connector vs border-gap-mask (dashed strokes are exempt)
    all_errors.extend(check_solid_border_gaps(content))

    # 10. T-junctions must not be filleted
    all_errors.extend(check_filleted_t_junctions(content))

    # 11. Mask coordinate space
    all_errors.extend(check_mask_user_space(content))

    # 12. Card icon vs title spacing and stacked-card subtitle clearance
    all_errors.extend(check_card_label_clearance(content))

    # 12b. Zone header pills: y=14 and no extra right gap
    all_errors.extend(check_header_badges(content))

    # 13. Vertical connectors must not punch through card titles/subtitles
    all_errors.extend(check_connector_card_label_overlap(content))
    all_errors.extend(check_arrowhead_tile_center(content))

    # 14. Supporting arrows need a visible shaft below parent labels
    all_errors.extend(check_supporting_arrow_shaft(content))

    if "object-fit: contain" not in content and "viewBox" not in content:
        all_errors.append("Diagram missing responsive wrapper styling or SVG viewBox.")

    if all_errors:
        print(f"[FAIL] {html_path}: {len(all_errors)} error(s) found:", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"[OK] {html_path} passed all checks.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate editorial architecture diagrams.")
    parser.add_argument("html_file", type=Path, help="Path to architecture HTML file to validate")
    parser.add_argument(
        "--report",
        action="store_true",
        help="Print measured container padding before running checks",
    )
    args = parser.parse_args()

    sys.exit(validate_diagram(args.html_file, report=args.report))


if __name__ == "__main__":
    main()

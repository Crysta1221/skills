---
name: arch-image
description: >-
  Create high-quality architecture diagrams for any project with official SVG logos and clean editorial styling. Use when asked to visualize project architecture, generate a system architecture diagram, or create an arch diagram.
---

# Architecture Diagram Design (`arch-image`)

Publication-grade architecture diagrams. Output `arch/index.html` plus local SVGs in `arch/svgs/`. Optional SVG/PNG export.

**Do not copy [templates/template.html](templates/template.html).** That file is a quality specimen for `self_check` and for your eye — not a starting document. Write `arch/index.html` from scratch: scan this repo, then compose zones, cards, and edges using the grammar below (same idea as drawing a schematic from a type spec, not pasting an example).

---

## Workflow

```
- [ ] 1. Scan manifests **and** source (apps, entries, call paths)
- [ ] 2. mkdir arch/svgs
- [ ] 3. Fetch official logos (`fetch_logo.py`; never fake icons)
- [ ] 4. Write arch/index.html from scratch (grammar + this repo; never paste template.html)
- [ ] 5. python <skill_path>/scripts/self_check.py --report arch/index.html
- [ ] 6. Export SVG/PNG if requested
- [ ] 7. Visual check (pills, even-fill rows, dashed-frame labels, deploy target)
```

---

## Step 1 — Scan

Manifests are **candidates only**. Walk source and draw **caller → protocol → callee** from `invoke(`, `fetch(`, HTTPS, Wrangler, Docker, etc. Drop unused packages. Add a node for a URL the code calls even if it is not in `package.json`.

Layout follows the repo. [architecture-patterns.md](references/architecture-patterns.md) is a menu, not a required topology.

---

## Step 2–3 — Folders and logos

```bash
mkdir -p arch/svgs
python <skill_path>/scripts/fetch_logo.py --batch react hono bun --dest-dir arch/svgs/
```

Open every downloaded SVG. SVGL filenames collide (Trust Wallet as `rust`, Formance as `vite`). Prefer square icon files in 32×32 / 14×14 slots. Do not crop `viewBox`. If no official logo exists, leave the empty placeholder and **ask the user** for the vector file.

---

## Step 4 — Draw from scratch

Create `arch/index.html` yourself. **Never** copy `templates/template.html` (or its `translate` values, zone count, or app names). Fetch logos into `arch/svgs/`.

Page chrome you must include (write it; don’t paste the specimen): Geist + Geist Mono, `.frame` CSS that `object-fit: contain`s a full-viewport SVG, `viewBox` sized to _this_ drawing, `<defs>` for 20px `#grid`, three arrow markers, `#card-shadow`, and `#border-gap-mask` (`userSpaceOnUse`). First SVG children: `<title>` + `<desc>` with `role="img"` / `aria-labelledby`.

DOM order: **fills → masked solid strokes → dashed frames → pills → connectors → cards**.

Tokens, masks, and corners: [design-system.md](references/design-system.md).

### Markup grammar (compose; do not clone coordinates)

**A. Node card** — titles relative to the 60px tile:

```xml
<g transform="translate(x, y)">
  <rect x="0" y="0" width="60" height="60" rx="12" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.2" filter="url(#card-shadow)"/>
  <image href="svgs/{name}.svg" x="14" y="14" width="32" height="32"/>
  <text x="30" y="60" text-anchor="middle">
    <tspan x="30" dy="18" fill="#0f172a" font-size="13" font-weight="600">Name</tspan>
    <tspan x="30" dy="18" fill="#64748b" font-size="9.5" font-family="'Geist Mono', monospace">role</tspan>
  </text>
</g>
```

Focal node: `stroke-width="1.8"` in that node’s brand, matching subtitle color.

**B. Outer zone — solid pill** on a solid `rx="14"` box at `translate(x, container_y - 10)` (**above** the outer fill):

```xml
<g transform="translate(px, py)">
  <rect x="0" y="0" width="W" height="22" rx="11" fill="#ffffff" stroke="{brand}" stroke-width="1"/>
  <image href="svgs/{logo}.svg" x="8" y="4" width="14" height="14"/>
  <text x="26" y="14" fill="{brand}" font-size="9" font-family="'Geist Mono', monospace" font-weight="600" letter-spacing="0.06em" text-anchor="start">ZONE TITLE</text>
</g>
```

Text `y="14"` sits on the 14×14 icon. Size `W` so the last glyph is near the right cap.

**C. Inner grouping — dashed frame + dashed pill** (pill **top-center** at `frame_y - 10`):

```xml
<rect x="fx" y="fy" width="fw" height="fh" rx="12" fill="none" stroke="{brand}" stroke-width="1.2" stroke-dasharray="5,4"/>
<g transform="translate(pill_x, fy - 10)">
  <rect x="0" y="0" width="W" height="22" rx="11" fill="#ffffff" stroke="{brand}" stroke-width="1" stroke-dasharray="4,3"/>
  <image href="svgs/{logo}.svg" x="8" y="4" width="14" height="14"/>
  <text x="26" y="14" fill="{brand}" font-size="9" font-family="'Geist Mono', monospace" font-weight="600" letter-spacing="0.06em" text-anchor="start">GROUPING NAME</text>
</g>
```

A dashed rectangle without this pill is invalid. Frame width ≥ **pill + 16px inset per side**. ≥ **16px** between pill bottom and tiles. Enclose titles/subtitles inside the frame. Supporting libs (styling, schema) stay **outside**.

### Layout contract

- **Even row fill.** 2+ cards on one `y`: span the box. Small equal side pads, even gaps. Do not pack a clump in the middle of a wide bar.
- **Short bars.** Pad above tiles ≈ pad below labels.
- **Supporting cards** sit in the leftover **below** the inner frame. Gap above the tile (arrow shaft) ≈ gap below the labels. Shaft ≥ 24px; end **4px below the inner frame**.
- **Deploy** aims at the **published runtime**, not whichever column sits above the last toolchain card after even-fill. Orthogonal `r=8` through a 60–80px corridor.
- **Brand tints** from the primary tech in that zone. Fills unmasked; only solid border strokes use `#border-gap-mask`. Dashed connectors never cut a border.
- **Connectors — corners:** Do not round a corner when a line **branches and continues** from that point (T / confluence → sharp `H`/`V`). Every other 90° turn is rounded (`r=8` `Q`). Do not extend a trunk past the outer card just to fake a T.
- **Connectors — landing:** One arrow on a target → midpoint of the approached side (tile: from above `x = card_x + 30`, from the side `y = card_y + 30`; a zone-level deploy: midpoint of that zone edge). Several arrows on the **same card** → even spacing along that side, **measured from the card midpoint** (do not stack every head on the center). Labels sit 9px above the stroke (or 8–12px beside a vertical) and must not cover titles, pills, or other labels.

`self_check.py` enforces even-fill, dashed pills, pill–card gap, supporting-pocket evenness, shaft length, masks, and DOM order. Open `templates/template.html` only if you need a **specimen** of those rules passing — then still draw your own file.

---

## Step 5 — Validate

```bash
python <skill_path>/scripts/self_check.py --report arch/index.html
```

Fix every `[FAIL]`. `--report` prints L/R and T/B; for supporting cards, even the leftover under the dashed frame, not the whole-zone cluster.

## Step 6 — Export (optional)

```bash
python <skill_path>/scripts/export.py --format svg --input arch/index.html --output arch/architecture.svg
python <skill_path>/scripts/export.py --format png --input arch/index.html --output arch/architecture.png
```

## Step 7 — Visual pass

- 2+ card rows fill their bar; dashed pills centered on dashed frames; air under those pills.
- Supporting nodes low enough that shafts are long and bottom pad matches the shaft.
- Deploy lands on the runtime you actually publish.
- Logos are the right brand; no fake clip-art.

---

## Anti-patterns

| Anti-pattern | Do this instead |
| --- | --- |
| Paste `templates/template.html` as `arch/index.html` | Write the diagram from this grammar + the scanned repo |
| Invented card/pill markup | Use patterns A/B/C (structure only; you pick x/y/titles) |
| Nodes from `package.json` only | Walk source; every arrow is a call site |
| Fake logos | Empty slot + ask the user |
| Tight 4-pack in a wide toolchain | Even-fill the row |
| Unlabeled dashed box | Dashed pill naming the grouping |
| Solid pill on a dashed frame | `stroke-dasharray` on the inner pill |
| Cards tucked under the inner pill | ≥ 16px below pill bottom |
| Supporting cards glued under the frame | Center them in the leftover (long shaft) |
| Deploy to whatever is above Wrangler | Aim at the published runtime |
| Fill + mask on the same rect | Fill unmasked; mask strokes only |
| `Q` on a T-junction | Sharp `H`/`V` at the join |
| Sharp `H`/`V` on a solo L (outer bus elbows too) | Round it: only a vertex where a line branches and continues stays square |
| Every arrowhead stacked on the card center | One arrow → side midpoint; several on the same card → even spacing from that midpoint |
| Arrowhead on a card corner (top-left stub) | Land on the approached side (`card_x+30` from above, `card_y+30` from the side; N>1: even from midpoint) |
| Cutout on a dashed crossing | Dashed lines never open the border |
| Outer pill `translate` y inside the outer fill | Outer pill stays above `container_y` (inner dashed pills sit on the inner frame) |

---

## References

- [templates/template.html](templates/template.html) — passing specimen (do not copy into `arch/`)
- [templates/svgs/](templates/svgs/) — example logos only; fetch what **this** repo needs
- [references/design-system.md](references/design-system.md) — tokens, mask, buses, corners
- [references/architecture-patterns.md](references/architecture-patterns.md) — inspection + example topologies

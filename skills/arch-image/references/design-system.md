# Architecture Diagram Design System

Editorial specifications for clean, publication-ready technical architecture diagrams. Based on the high-clarity grid system and modular SVG layout.

---

## 1. Canvas & Grid

- **Canvas Background**: Solid `#f8fafc` (Slate 50).
- **Grid Pattern**: 20px x 20px square grid pattern.
  - Pattern stroke: `#e2e8f0` (Slate 200), width `0.75px`.
  - Defined in `<defs>` as `<pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">`.
  - Rendered across the background via `<rect width="100%" height="100%" fill="url(#grid)"/>`.

---

## 2. Card Components (Nodes)

Each technology or service node is represented as a structured, shadow-backed card:

- **Dimensions**: `60px` width x `60px` height.
- **Corner Radius**: `rx="12"`.
- **Card Surface**: Fill `#ffffff`, border `#e2e8f0` (width `1.2px`).
- **Drop Shadow**:
  ```xml
  <filter id="card-shadow" x="-8%" y="-8%" width="120%" height="124%">
    <feDropShadow dx="0" dy="1.5" stdDeviation="2" flood-color="#0f172a" flood-opacity="0.04"/>
  </filter>
  ```
- **Logo Icon**: `32px` x `32px` centered within the card (`x="14" y="14"`):
  ```xml
  <image href="svgs/{name}.svg" x="14" y="14" width="32" height="32"/>
  ```
- **Typography** (relative to the 60px tile, not the canvas):
  ```xml
  <text x="30" y="60" text-anchor="middle">
    <tspan x="30" dy="18" fill="#0f172a" font-size="13" font-weight="600">React 19</tspan>
    <tspan x="30" dy="18" fill="#64748b" font-size="9.5" font-family="'Geist Mono', monospace">client UI</tspan>
  </text>
  ```
  First `dy="18"` is a good default (title just under the tile, subtitle just under the title). The requirement is that relationship — not a specific canvas `y`.

### Focal / Primary Node

Highlight 1–2 focal nodes per diagram to establish visual hierarchy:

- Border: `1.8px` stroke with brand accent color (e.g., `#ea580c`, `#6366f1`, or `#0284c7`).
- Subtitle: Colored with matching accent color and `font-weight="600"`.

### Missing / Custom Logos (The No-Fake-Logos Rule)

When an official logo is not found in public databases (e.g. SVGL, Gilbarbara):

- **STRICT PROHIBITION**: NEVER draw, invent, or hallucinate clip-art or mock icons (e.g., drawing graduation caps, books, gear wheels, or generic buildings). Fake logos look unprofessional, unauthentic, and violate institutional branding.
- **Leave Slot Empty**: Keep the card surface, title, and subtitle intact. The `32x32px` logo area must remain completely empty (an empty SVG `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"/>` is saved at `arch/svgs/<name>.svg`).
- **User Action Prompt**: In your response, explicitly list the missing logo names and request the user to provide official vector SVG files: `Please place the official vector SVG file at arch/svgs/<name>.svg`.

---

## 3. Dynamic Color Theming & Semantic Roles

Colors must not be rigidly hardcoded. Choose palette tokens matching the technologies and brand identity of the project being visualized:

| Semantic Role | Typical Tone | Usage |
| --- | --- | --- |
| **Primary Flow** | `#2563eb` (Blue) or brand primary | Main data path, HTTP requests, client-to-server calls |
| **Accent / Core** | `#ea580c` (Orange), `#e11d48` (Rose), `#f59e0b` (Amber) | Core runtime invoke, primary compute engine, API gateway |
| **Muted / Aux** | `#64748b` (Slate 500) | Secondary styling, parsers, toolchain steps, build pipeline |
| **Zone Host** | `#818cf8` (Indigo 400), `#a5b4fc` | Host container boundary, physical or virtual machine |
| **Zone Cloud** | `#38bdf8` (Sky 400), `#7dd3fc` | Managed cloud, external APIs, SaaS services |
| **Zone Toolchain** | `#38bdf8` or `#cbd5e1` | Repository build pipeline, local development dependencies |

---

## 4. Container Surfaces & Flexible Naming

Containers group related subsystems (e.g., Host, Runtime, Cloud, Pipeline). Container names and counts should be freely adapted to the actual project:

- Examples: `DOCKER COMPOSE`, `KUBERNETES POD`, `CLOUDFLARE WORKERS`, `AWS VPC`, `EXTERNAL SERVICES`, `BUILD & CI/CD`.

### Container Styling

- **Outer Zone Container**: `rx="14"`, fill = primary stack brand at `fill-opacity="0.04"`, `stroke="none"` on the fill rect. Do **not** use a white `0.6` panel.
- **Inner Runtime Container**: `rx="12"`, **no fill** (`fill="none"`), stroke `1.2px`, dashed `stroke-dasharray="5,4"`. Always labeled with a dashed pill. Do not use a white or 0.75-opacity fill. Spread 2+ cards across the inner width.
- **Header Badges**:
  - **Outer solid zone**: pill on the top edge (`translate(x, container_y - 10)`), never inside the fill as a fake card.
  - **Inner dashed grouping**: same capsule on the **top-center** of the dashed frame (`translate` y = `frame_y - 10`), `stroke-dasharray="4,3"`. Frame width ≥ pill width + 16px inset per side. Keep ≥ 16px between the pill bottom and the tiles.
  - Badge height `22`, `rx="11"`, white fill, 1px brand stroke.
  - **14×14 official SVG** at `x="8" y="4"` immediately left of the title.
  - Header text: 9px bold monospace, `letter-spacing="0.06em"`, start-aligned next to the icon. Sit the type on the icon’s vertical center. Size the pill to the text (snug right).
  - Reuse stack logos already in `arch/svgs/`. Never invent header clip-art.

### Zone layout (even fill)

Inside every outer zone and every inner dashed frame:

- **Even row fill** (2+ cards on one `y`): first tile near the left, last near the right, gaps between tiles even. Side leftover > 56px (32px inside a dashed frame) fails — that is a centered clump, not a filled bar.
- **Equal side pads** still apply (`|left − right|` and, on short bars, `|top − bottom|`). This is so the row is not shoved to one wall — not so a tight group sits in the middle of empty space.
- **Dashed frame = named grouping.** Pair every `rx="12"` dashed rect with a dashed pill on the top-center. Width ≥ pill + 16px inset per side. ≥ 16px from pill bottom to tiles. Supporting nodes (styling, schema) sit _outside_ the frame, centered in the leftover (shaft ≈ bottom pad).
- Bottom pad < 14px fails (collision). Inner frames enclose titles and subtitles of the runtime row only; route buses below the inner frame.

### Dynamic Technology Brand Theming (Frosted Glass)

**CRITICAL RULE**: Container border and tint colors must **NEVER be hardcoded by architectural layer** (e.g., "all databases are blue, all backends are orange"). Instead, each container and its accent connectors must **dynamically adopt the official brand color of the primary technology, framework, or platform** residing in that container:

| Technology / Stack | Brand Accent Color | Container Stroke | Frosted Tint (`fill-opacity="0.04"`) |
| --- | --- | --- | --- |
| **React 19 / Modern Frontend** | `#087ea4` (Cyan) | `#087ea4` | `fill="#087ea4" fill-opacity="0.04"` |
| **TanStack (Start / Router / Query)** | `#6366f1` (Indigo) | `#818cf8` | `fill="#6366f1" fill-opacity="0.04"` |
| **Hono** | `#ea580c` (Flame Orange) | `#ea580c` | `fill="#ea580c" fill-opacity="0.04"` |
| **Cloudflare (Workers, R2, D1)** | `#f38020` (Cloudflare Orange) | `#f38020` | `fill="#f38020" fill-opacity="0.04"` |
| **Railway** | `#8b5cf6` (Railway Purple) | `#8b5cf6` | `fill="#8b5cf6" fill-opacity="0.04"` |
| **PostgreSQL** | `#336791` (Postgres Navy) | `#336791` | `fill="#336791" fill-opacity="0.04"` |
| **Supabase** | `#10b981` (Emerald) | `#10b981` | `fill="#10b981" fill-opacity="0.04"` |
| **Redis / Upstash** | `#dc2626` (Crimson) | `#dc2626` | `fill="#dc2626" fill-opacity="0.04"` |
| **Tauri 2** | `#24C8DB` (Tauri Cyan) | `#24C8DB` | `fill="#24C8DB" fill-opacity="0.04"` |
| **Docker** | `#2496ed` (Docker Blue) | `#2496ed` | `fill="#2496ed" fill-opacity="0.04"` |
| **Bun** | `#ca8a04` (Oven Gold) | `#ca8a04` | `fill="#ca8a04" fill-opacity="0.04"` |
| **Project Toolchain / Repo** | `#64748b` (Slate) | `#64748b` | `fill="#64748b" fill-opacity="0.03"` |

### Vertical Container Spacing & Deployment Arrow Clearance

- **Comfortable gap** (about 60–80px) between the top runtime containers and the toolchain bar so the deploy label can sit in the open.
- **Deploy target is the published runtime**, not the column under the last toolchain card after even-fill. Orthogonal `r=8` through the corridor (up, across, up) is the template pattern.
- Keep the label in that corridor with **24px+** clearance from both container borders. Never cut a container border with the deploy stroke.

### Boundary-Crossing Labels (Container Fill/Stroke Separation & Precision Border Gap Mask)

When a connector text label crosses over container border lines (e.g. `gateway / rest` or `fetch / REST` crossing between containers):

- **NEVER** wrap the label inside a bordered pill box (e.g. `<rect rx="4" stroke="..."/>`).
- **NEVER** apply a mask to the container's `fill` (this cuts holes in the container's frosted-glass background, creating visible discoloration/dark spots).
- **The Exact Reproduction Method**:
  1. **Separate Fill and Stroke**:
     - Render container backgrounds as `<rect fill="..." fill-opacity="0.04" stroke="none"/>` with **NO mask**. This guarantees a 100% uniform, unbroken frosted glass color.
     - Render container borders as `<rect fill="none" stroke="..." stroke-width="1.2"/>` grouped inside `<g mask="url(#border-gap-mask)">`.
  2. **Precision Border Gap Mask**:
     - Define a `<mask id="border-gap-mask" maskUnits="userSpaceOnUse" maskContentUnits="userSpaceOnUse" x="0" y="0" width="{viewBoxWidth}" height="{viewBoxHeight}">` with a full-canvas white rect and black cutouts (~20×16) **only** where a **solid** connector crosses a container border (and where a label sits on that same crossing):

     ```xml
     <mask id="border-gap-mask" maskUnits="userSpaceOnUse" maskContentUnits="userSpaceOnUse" x="0" y="0" width="1180" height="810">
       <rect width="1180" height="810" fill="white"/>
       <rect x="850" y="220" width="20" height="16" fill="black"/>
     </mask>
     ```

     - Do **not** use `width="100%"` on the mask without `maskUnits="userSpaceOnUse"` — objectBoundingBox alignment puts gaps in the wrong place.
     - **Dashed / dotted connectors are exempt** (no cutout required, and they must not justify a cutout).
     - Branches that already sit inside the destination zone (e.g. a rail at x=800 when the zone starts at x=764) do **not** cross the outer border — do not cut the border for those stubs.
     - **CRITICAL**: Empty border stretches stay solid. `self_check.py` (`check_solid_border_gaps`) flags missing openings on solid crossings and orphan cutouts.

  3. **Pure Transparent Text**:
     - Render text labels with transparent backgrounds (no `<rect>`, no pill, no stroke halo):
     ```xml
     <text x="375" y="146" fill="#ea580c" font-size="9.5" font-family="'Geist Mono', monospace" font-weight="600" text-anchor="middle">fetch / REST</text>
     ```
     Because the border stroke has a clean gap cut out, the line never bleeds through the text. Because the text background is transparent, the container tint and canvas grid show through naturally!

### Multi-Path Orthogonal Routing (Anti-Overlap Rule)

When two or more distinct paths land on the **same card** (e.g. user read `r2.get()` vs. background ingest `S3 upload`):

- **NEVER** stack every arrowhead on the tile midpoint. **NEVER** run them as parallel strokes only 10–20px apart in a shared corridor (heads and labels collide).
- **NEVER** park bus labels in cramped vertical gutters (e.g. between card subtitles and a supporting `parse HTML` shaft).
- **Even spacing from the card midpoint.** On the approached side, place N heads symmetrically around the side midpoint (`card_x + 30` on the top, `card_y + 30` on the left/right), equal gaps between neighbors. Keep every head on that side, not on a corner.
- Put each label 9px above its own stroke on a **free** horizontal (or 8–12px beside a vertical). Labels must not cover titles, zone pills, or other labels.

---

## 5. Connector Grammar

### Horizontal Connectors

- Continuous lines across cards.
- **Labels**: Position text **9px above** the line (`y = line_y - 9`).
- **Do not use masking rects** that notch or cut the line. Keep lines unbroken.

### Inter-Container Connector Labels

When a connector line travels between two adjacent containers:

- **Tightly Spaced Containers (30px to 50px gap)**:
  - If a text label straddles the container borders (e.g. `fetch / REST`), follow the **Boundary-Crossing Labels** rule in Section 4: Use `#border-gap-mask` to cut a 18-20px gap ONLY in the container border stroke. Render the text with a 100% transparent background (no rect, no pill, no stroke halo).
- **Widely Spaced Containers (80px+ gap)** (preferred for side-by-side runtimes):
  - Center the text label entirely within the open canvas gap between containers, maintaining at least 12px clearance from both container borders.
- **Anti-Patch Rule**:
  - **NEVER** use opaque backing `<rect>` boxes or pill boxes around inter-container labels.
  - **NEVER** apply a mask to the container's `fill` surface.

### Orthogonal Corners: Round Turns, Sharp Joins

**Canonical corner rule.** Do not round a corner when a line **branches and continues** from that point (T / confluence). Every other 90° turn is rounded (`r=8` `Q`). Extending a trunk past the outer card only to manufacture a T is forbidden — those outer elbows are solo L-turns and must fillet.

**Landing.** One arrow on a target hits the midpoint of the approached side. Several arrows on the same card are spaced evenly from that card’s midpoint (see Multi-Path above). Do not park a head on a card corner. A 60×60 tile at `(cx, cy)`:

- one arrow from above: `(cx + 30, cy)`
- one arrow from the side: `(cx, cy + 30)` or `(cx + 60, cy + 30)`
- from below into labels: still the vertical centerline; stop below the subtitle, not on the tile
- zone-level deploy (one arrow): midpoint of the approached zone edge

**Ordinary 90° corners are rounded (`r=8`).** A single path that turns into a card uses the same quadratic, then a long run that hits that landing:

```xml
<!-- from above into tile top-center: card (84, 362) → x=114 -->
<path d="M 358,226 V 300 Q 358,308 350,308 H 122 Q 114,308 114,316 V 362" fill="none" stroke="#24C8DB" stroke-width="1.4" marker-end="url(#arrow-accent)"/>
<!-- from the left into tile mid-height: card y=150 → y=180 -->
<path d="M 840,160 V 188 Q 840,180 848,180 H 980" fill="none" stroke="#2563eb" stroke-width="1.2" marker-end="url(#arrow-primary)"/>
```

**Confluence / T-junctions are square.** That is the same rule: the line still continues through the vertex, so a fillet looks like a broken trunk. Use sharp `H`/`V` at the join:

```xml
<!-- bus owns the rounded L-turn; feeder T-joins with a sharp vertical -->
<path d="M 350,220 V 118 Q 350,110 358,110 H 970" fill="none" stroke="#2563eb" stroke-width="1.2" marker-end="url(#arrow-primary)"/>
<path d="M 610,220 V 110" fill="none" stroke="#2563eb" stroke-width="1.2"/>
<!-- middle branch off a rail: sharp T, then a rounded L only if this path itself turns into a card without sharing the corner -->
<line x1="820" y1="398" x2="970" y2="398" stroke="#2496ed" stroke-width="1.2" marker-end="url(#arrow-docker)"/>
```

- Stop the vertical `8px` before the target `y` on **solo** turns, `Q` with the control point on the would-be sharp corner, then a **long run** into the side or top midpoint of the tile.
- **Never** enter through the card bottom with a short vertical after the curve (`H … Q … V cardBottom`). The arrowhead sits on the bend. **Never** end on the tile’s top-left (or any) corner.

### Connector Labels (No Pills)

Do not wrap flow labels in a bordered badge. Float monospace text 9px above the stroke. If a protocol name must sit on a line, use the same transparent `<text>` as other connectors — never a white `rect` + pill.

Dashed supporting arrows (style, schema, deploy) stay dashed; they do not open container borders.

**Vertical approach from below — stop at labels, not the icon.** The readable unit is the tile plus the two `tspan dy="18"` lines. A dashed line up the card center that ends on the tile bottom (`card_y + 60`) cuts through the title and subtitle. End the marker just below the measured label block (`card_y + content_h + 4`). If the parent sits in an inner dashed runtime frame, end **4px below that frame** so the shaft does not cross the dashed stroke. Drop the supporting card until the visible shaft is **≥ 24px** (about `y_parent + 160`). Place the connector word (`style`, `schema`) **8–12px beside the shaft** (`text-anchor="end"` left of a vertical, `start` right of it). Do not park it in the zone gutter far from the arrow.

### 1-to-N External Distribution Bus

When connecting one service to multiple external cards (e.g. API Gateway to 3 Cloud services):

- Never use messy diagonal fan-out / spider-leg arrows.
- Use an **unbroken vertical distribution trunk**:
  1. Horizontal feeder meets the rail with a **sharp** T (`H` then `V`). The feeder **continues** as the trunk — do not fillet that confluence.
  2. Vertical trunk spans from the top branch to the bottom branch. Stop it on those outer centerlines; do not run it past the outer cards.
  3. A **middle** tap is a T (trunk continues up and down) → sharp `H`/`V`, no `Q` (`line x1="808" y1="256" x2="840" y2="256"`).
  4. The **outer** branches are solo L-turns (the trunk does not continue beyond them) → `r=8` `Q`, then a long run into the card.

### Deploy / Build Arrow

- Connects the final build/bundle node into the **published runtime** (the host zone, not whichever column sits above the last toolchain card).
- Orthogonal dashed path (`stroke-dasharray="4,4"`, `r=8` on solo turns). One arrow: land on the **midpoint of the approached zone edge** (specimen: EDGE RUNTIME bottom-center). Label on a free corridor segment; 9px above a horizontal, or beside a vertical.

# Architecture Topologies & Patterns

How to inspect a repo, plus **example** zone layouts. Examples are not templates to copy.

---

## 1. Project Inspection & Stack Detection

Before drawing, inspect **both** manifests and source. The diagram must match **call paths in the repo**, not the lockfile graph.

1. **Manifests** — stack, package manager, frameworks (see table below). Use these only as _candidates_.
2. **Codebase (required)** — walk apps, entrypoints, domain folders, registered commands, and outbound URLs. Confirm every node and arrow against source:
   - Who imports whom (`apps/website` → Dist API client, desktop `invoke` → `src-tauri`).
   - Native modules that exist on disk (`license`, `connection`, `docker`, `pterodactyl`), not imagined middleware.
   - Hardcoded bases (`https://api.polar.sh`, `https://dist.…`, `api.github.com`). A dependency that is never imported is not a node. A hardcoded API is a node even if it is not in `package.json`.

| Technology / Ecosystem | Key Detection Files | What to Extract |
| --- | --- | --- |
| **Node.js / JS / TS** | `package.json`, `bun.lock`, `pnpm-lock.yaml`, `yarn.lock`, `package-lock.json`, `tsconfig.json` | UI framework (React, Vue, Svelte), router, styling (Tailwind), backend framework (Hono, Express, Fastify, Next.js), package manager |
| **Rust** | `Cargo.toml`, `Cargo.lock`, `src-tauri/Cargo.toml`, `tauri.conf.json` | Desktop engine (Tauri), async runtime (Tokio), HTTP client (Reqwest), serialization (Serde) |
| **Python** | `pyproject.toml`, `poetry.lock`, `requirements.txt`, `Pipfile`, `setup.py` | Web framework (FastAPI, Django, Flask), data tools (Pandas, Pydantic, PyTorch) |
| **Go** | `go.mod`, `go.sum` | Web router (Gin, Echo, Chi), gRPC, ORM (Gorm) |
| **Other Languages** | `build.gradle`, `pom.xml` (Java/Kotlin), `composer.json` (PHP), `Gemfile` (Ruby) | Frameworks, build tool |
| **Source layout** | `apps/*/src`, `src-tauri/src`, Worker `src/index.ts`, `features/`, `core/` | Apps in the monorepo, invoke/HTTP edges, which hosts (SSH, Docker, panel APIs) the native layer actually drives |

---

## 2. Layout Is Free (Examples Only)

Section 3 is a **menu of starting points**, not a required topology.

- Choose zone count, names, and placement from the **codebase** (sibling apps, native hosts, edge workers, SaaS URLs).
- Add, split, merge, or omit zones. A monorepo may need four columns; a single CLI may need one.
- Do not force Pattern A/B/C onto a project that does not match.
- Visual rules in `SKILL.md` / `design-system.md` still apply. Draw from scratch; do not paste `templates/template.html`.

---

## 3. Example Zone Sketches

Use only when they fit; rewrite freely when they do not.

### Example A: Modern Web Application (Client + Edge/Server + Cloud Services)

- **Zone 1 (Left / Client)**: Browser Client / Mobile (`CLIENT APPLICATION`).
  - Cards: React / Vue / Svelte, TanStack / Next router, Tailwind CSS.
- **Zone 2 (Center / Backend)**: API Gateway / Compute Runtime (`EDGE RUNTIME` or `API SERVER`).
  - Cards: Hono / Express / FastAPI (Focal Node), schema validation (Zod / Pydantic).
- **Zone 3 (Right / Services)**: Managed Datastores & SaaS (`DATA & SERVICES` or `EXTERNAL CLOUD`).
  - Cards: PostgreSQL, Redis, Cloudflare, Auth0 / Supabase.
- **Zone 4 (Bottom)**: Build & Developer Toolchain (`PROJECT TOOLCHAIN`).
  - Cards: Bun / pnpm / npm, TypeScript, Vite, Linter.

### Example B: Desktop / Edge Device (Host Container + Embedded Runtime + Cloud)

- **Zone 1 (Main Container)**: Host Machine / Container (e.g. `RASPBERRY PI 5 · CONTAINER` or `DESKTOP WORKSTATION`).
  - Contains an inner **dashed** runtime with a **dashed pill** (e.g. `TAURI 2 RUNTIME`). The frame encloses the runtime row’s titles/subtitles; supporting parsers/styling sit *outside*, even in the leftover below.
  - Zone header pill includes a 14×14 official host/runtime logo immediately left of the title (Windows, Linux, Tauri, etc.).
  - Top row: UI Shell (React) -> Router (TanStack) -> Native Core / Bridge (Tauri/Rust).
  - Bottom row: Supporting parsers, config providers, styling.
- **Zone 2 (Right)**: External APIs & Remote Cloud (`EXTERNAL CLOUD`).
  - Cards: Weather APIs, Public Data, Google Sheets, Discord webhooks.
- **Zone 3 (Bottom)**: Build & Toolchain (`THIS REPOSITORY`).
  - Cards: Package manager -> Linter -> Bundler -> Native Compiler -> Target binary, pointing straight up into host.

### Example C: Backend Microservices & Data Platform

- **Zone 1 (Left)**: Ingress & Client Traffic (Web / Mobile / Webhooks).
- **Zone 2 (Center)**: Microservice Cluster (Auth, Core API, Worker Consumers).
- **Zone 3 (Right)**: Persistent Storage & Message Queues (Kafka, RabbitMQ, PostgreSQL, S3).
- **Zone 4 (Bottom)**: CI/CD Pipeline & Infrastructure as Code (Terraform, Docker, Kubernetes).

---

## 4. Density (Guidance, Not a Cap)

- Prefer **about 6 to 12** labeled nodes so the drawing stays readable.
- If the real system has more boundaries, add nodes or extra zones rather than omit call-path edges.
- Combine only **unused or in-process** libraries into sublabels. Do not hide a deployed app or an outbound HTTP target to stay under 12.
- **Focal Nodes**: Exactly 1 (maximum 2) cards with accent highlight borders.
- **Connectors**: Keep main horizontal flows unbroken. Labels float 9px above lines. Avoid crossing lines wherever possible.

# Crysta1221/skills

Custom Agent Skills published for installation with the `skills` CLI.

## Available Skills

| Skill | Description | Scripts Included |
| --- | --- | :---: |
| [`conv-commits`](#conv-commits) | Create precise gitmoji Conventional Commits from the current Git diff. Inspects changes, splits unrelated work, and generates diff-grounded commit messages. | No (Markdown-only) |
| [`arch-image`](#arch-image) | Create publication-grade architecture diagrams with official SVG logos and clean editorial styling. Supports multi-language stack detection, automated logo fetching, and PNG/SVG export. | Yes (Python standard library) |

---

## Installation

### Install All Skills

```sh
npx skills add Crysta1221/skills --all
```

### Install Individual Skills

**Install `conv-commits`:**
```sh
npx skills add Crysta1221/skills --skill conv-commits
```

**Install `arch-image`:**
```sh
npx skills add Crysta1221/skills --skill arch-image
```

You can also install using the full Git URL:
```sh
npx skills add https://github.com/Crysta1221/skills --skill arch-image
```

---

## Skill Overviews

### `conv-commits`

Transforms dirty working trees into clean, atomic, reviewable commits following Conventional Commits and Gitmoji specifications.

- **Purpose**: Helps agents partition staged and unstaged work into minimal, logical units rather than catch-all commits.
- **Commit Format**: `:gitmoji: <type>[(scope)][!]: <English imperative description>`
- **Key Features**:
  - Automatically inspects `git diff`, active repository rules, and commit history.
  - Groups related changes (features, tests, config, refactoring, docs) into separate commits.
  - Generates honest, diff-grounded descriptions in imperative mood.
- **Contents**: Markdown instructions (`SKILL.md`) and agent metadata (`agents/openai.yaml`).

---

### `arch-image`

Generates responsive, publication-ready technical architecture diagrams on demand in response to requests such as *"visualize the architecture"* or *"create an architecture diagram"*.

![Example architecture diagram generated with arch-image](docs/architecture.png)

- **Output Structure**: Creates a modular `arch/` directory containing `index.html` and local SVG icons in `arch/svgs/`.
- **Key Features**:
  - **Multi-Language Stack Detection**: Inspects `package.json`, lockfiles (`bun.lock`, `pnpm-lock.yaml`), `Cargo.toml`, `pyproject.toml`, `go.mod`, `Dockerfile`, etc., to identify the real tech stack.
  - **Multi-Source Logo Fetching**: Bundles `scripts/fetch_logo.py` to search and batch-download official SVG logos from SVGL (https://svgl.app) and Gilbarbara Logos (1,400+ tech logos).
  - **Editorial Design System**: 20px grid, 60×60 cards, Geist type, even-fill rows, dashed inner frames with dashed pills, floating labels (9px above strokes), orthogonal buses.
  - **Automated Validation**: `scripts/self_check.py --report` checks even-fill, inner dashed pills, supporting-card pockets, DOM order, masks, and local assets.
  - **Multi-Format Export**: Bundles `scripts/export.py` to generate 100% self-contained standalone SVGs (inlined base64 data URIs) or 2x Retina PNGs via headless browser.
- **Included Utilities**:
  ```bash
  # Search & download SVG logos from SVGL and Gilbarbara
  python scripts/fetch_logo.py --search <keyword>
  python scripts/fetch_logo.py --batch react hono postgresql bun --dest-dir arch/svgs/

  # Lint diagram structure and DOM ordering
  python scripts/self_check.py --report arch/index.html

  # Export standalone SVG or high-resolution PNG
  python scripts/export.py --format svg --input arch/index.html --output arch/architecture.svg
  python scripts/export.py --format png --input arch/index.html --output arch/architecture.png
  ```

---

## Repository Structure

```text
skills/
├── conv-commits/
│   ├── SKILL.md
│   └── agents/
│       └── openai.yaml
└── arch-image/
    ├── SKILL.md
    ├── references/
    │   ├── architecture-patterns.md
    │   └── design-system.md
    ├── templates/
    │   ├── template.html
    │   └── svgs/
    └── scripts/
        ├── export.py
        ├── fetch_logo.py
        └── self_check.py
```

## Local Verification

List the skills detected from a local checkout:

```sh
npx skills add . --list
```

## Notes

- All utility scripts in `arch-image` are written in clean, robust Python using standard libraries only—no `pip install` required.
- Each skill directory contains a `SKILL.md` file with YAML frontmatter specifying `name` and `description`.

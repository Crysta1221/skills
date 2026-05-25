# Crysta1221/skills

Custom Agent Skills published for installation with the `skills` CLI.

## Available Skills

| Skill | Description |
| --- | --- |
| `conv-commits` | Create precise gitmoji Conventional Commits from the current Git diff. Use it when you want an agent to inspect local changes, split unrelated work, and commit with diff-grounded messages. |

## Install

Install all skills from this repository:

```sh
npx skills add Crysta1221/skills --all
```

Install only `conv-commits`:

```sh
npx skills add Crysta1221/skills --skill conv-commits
```

You can also install from a full Git URL:

```sh
npx skills add https://github.com/Crysta1221/skills --skill conv-commits
```

## Local Verification

List the skills detected from a local checkout:

```sh
npx skills add . --list
```

This repository is expected to expose:

```text
skills/
└── conv-commits/
    ├── SKILL.md
    └── agents/
        └── openai.yaml
```

Each skill directory must contain a `SKILL.md` file with `name` and `description` frontmatter. The `name` should match the skill directory name.

## Notes

- `conv-commits` is a Markdown-only skill; it does not include executable scripts.
- Review `SKILL.md` before installing any skill from a public repository.
- Add a `LICENSE` file before publishing if you want explicit reuse terms.

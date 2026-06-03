---
name: conv-commits
description: Create high-quality Git commits from current repository changes by splitting related file groups into small reviewable commits, using gitmoji shortcodes, Conventional Commits, and Git commit-message best practices. Use when the user asks Codex to commit, split commits, make conventional commits, use gitmoji, write comprehensive commit messages from git diff, or turn a dirty worktree into one or more precise commits.
---

# Conv Commits

## Objective

Turn the repository's current Git changes into small, clean, reviewable commits by splitting files and commits into the smallest possible logical units. Default to multiple commits when the diff contains distinct related file groups; do not put every changed file into one commit merely because the user asked to commit all files. Preserve the user's rule:

```text
:gitmoji: <type>[(scope)][!]: <English imperative description>
```

Group related files into the same commit and never mix unrelated changes. A single commit is acceptable only when all staged files are required for one coherent change story. Write every commit message from the actual diff.

## Standards Baseline

Use these sources as the baseline when choosing structure:

- Git `git-commit` docs (https://git-scm.com/docs/git-commit#_discussion): start with a single short title, then a blank line and a fuller body when needed; Git treats text before the first blank line as the title.
- Git `SubmittingPatches` docs (https://git-scm.com/docs/SubmittingPatches): explain the problem, justify the solution, mention discarded alternatives when relevant, and write changes in imperative mood.
- Conventional Commits 1.0.0 (https://www.conventionalcommits.org/en/v1.0.0/): use `type`, optional `scope`, optional `!`, required `: `, optional body, and optional footers such as `BREAKING CHANGE:`.
- gitmoji specification (https://gitmoji.dev/specification): use an intention emoji, preferably as a shortcode for this project because the existing rule uses shortcode form.

## Workflow

1. Establish context before staging.
   - Read active repository instructions such as `AGENTS.md`.
   - Inspect `git status --short --branch`.
   - Inspect recent style with `git log --oneline -20` when history exists.
   - Inspect changes with `git diff --stat`, `git diff --name-status`, `git diff --`, and `git diff --cached` if anything is already staged.
   - Inspect untracked files directly before deciding whether they belong in a commit.

2. Partition changes by purpose.
   - Start from the assumption that a dirty worktree may need several commits, not one catch-all commit.
   - Always split both files and commits into the smallest possible logical units of work to isolate changes and minimize the scope of impact.
   - Create one commit per coherent user-facing, build-facing, or maintenance purpose.
   - Split by related file groups such as feature implementation, tests, documentation, dependency/config updates, generated assets, formatting-only changes, and tool metadata.
   - Group files together only when they are necessary to tell one truthful change story.
   - Split unrelated edits even if they are in nearby files.
   - If one file contains unrelated hunks, use `git add -p` or an equivalent precise staging method.
   - If many files changed for one feature, still separate incidental docs/config/assets/formatting into their own commits when they can be reviewed independently.
   - Use one commit for all files only when splitting would make the commits misleading, uncompilable, or harder to review; state that rationale in the final report.
   - Do not stage unrelated pre-existing local changes unless the user explicitly asks.

3. Validate each proposed commit before committing.
   - Check the staged set with `git diff --cached --stat`, `git diff --cached --name-status`, and `git diff --cached`.
   - Run project-required checks before or after the commit set when feasible. If checks are expensive or unavailable, say so.
   - Run `git diff --check` or `git diff --cached --check` to catch whitespace errors when practical.

4. Commit with a comprehensive message.
   - Use `git commit -F <message-file>` or another non-interactive method that preserves multiline messages.
   - Do not use a vague one-line commit when the diff has meaningful context.
   - Keep the title concise. Target a short title; prefer clarity over forcing an unsafe truncation.
   - Body paragraphs explain what changed and why. Mention validation when it matters.
   - Add footers only when true, such as `BREAKING CHANGE: ...`, `Refs: #123`, or `Co-authored-by: ...`.

5. Report the result.
   - List commit hashes and titles.
   - Summarize checks run and any checks not run.
   - Honor host-environment Git reporting instructions, if any.

## Commit Title Rules

Use this exact shape:

```text
:gitmoji: <type>[(scope)][!]: <description>
```

Rules:

- Use gitmoji shortcode form, e.g. `:sparkles:`, not Unicode emoji, unless the project history clearly uses Unicode.
- Use common Conventional Commit types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.
- Use `scope` only when it clarifies the affected area, e.g. `fix(auth):`.
- Use `!` only for a breaking change and include a `BREAKING CHANGE:` footer unless the user says otherwise.
- Write the description in English imperative mood: `Add`, `Fix`, `Update`, `Remove`, `Refactor`.
- Do not end the title with a period.

## Gitmoji Selection

Prefer the most specific truthful intention:

- `:sparkles:` for `feat`
- `:bug:` for `fix`
- `:memo:` for `docs`
- `:recycle:` for `refactor`
- `:zap:` for `perf`
- `:white_check_mark:` for `test`
- `:construction_worker:` for `ci`
- `:green_heart:` for CI fixes
- `:package:` for package or dependency updates
- `:wrench:` for configuration
- `:art:` for formatting or code structure without behavior change
- `:fire:` for removals
- `:lock:` for security
- `:ambulance:` for urgent production fixes
- `:bookmark:` for releases or version tags

When no mapping fits, choose from gitmoji.dev based on the actual intent.

## Message Template

Use a full message like this:

```text
:sparkles: feat(auth): Add password reset flow

Add the reset request and confirmation screens so users can recover
accounts without support intervention.

Wire the forms into the existing auth API client and add coverage for
invalid token handling.

Validation:
- vp check
- vp test

Refs: #123
```

Keep bodies factual and diff-grounded. Do not describe files mechanically if the behavior is clearer. Do not claim tests were run unless they were actually run.

## Safety Rules

- Never run destructive Git commands such as `git reset --hard` or `git checkout --` unless the user explicitly asks.
- Never rewrite public history unless the user explicitly asks and the branch context is understood.
- Never bypass hooks with `--no-verify` unless the user explicitly asks.
- If staged changes already exist, treat them as user intent. Inspect them before modifying the index.
- If the commit grouping is ambiguous and a wrong grouping would be risky, ask one concise question before committing.

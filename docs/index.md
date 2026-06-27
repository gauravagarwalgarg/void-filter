# void-filter Documentation

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  git commit / push / merge / checkout / rebase      │
└───────────────────────┬─────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────┐
│  hooks/              (bash scripts)                  │
│  ├── pre-commit      format → lint → secrets → hdr  │
│  ├── prepare-commit-msg   ticket prefix             │
│  ├── commit-msg      conventional commit validate   │
│  ├── post-commit     summary + webhook              │
│  ├── post-checkout   lockfile change detect         │
│  ├── post-merge      dep sync                       │
│  ├── pre-rebase      protect branches               │
│  └── pre-push        tests + branch policy          │
└───────────────────────┬─────────────────────────────┘
                        │ reads
                        ▼
┌─────────────────────────────────────────────────────┐
│  config/hooks.json         master configuration     │
│  config/license-templates.json   header templates   │
└─────────────────────────────────────────────────────┘
```

## Configuration Reference

Edit `config/hooks.json` to customize all behavior.

| Section | Key Fields | Description |
|---------|-----------|-------------|
| `pre_commit` | `format_on_commit`, `lint_on_commit`, `secrets_detection` | Toggle individual checks |
| `commit_msg` | `style`, `allowed_types`, `max_subject_length` | Commit format rules |
| `prepare_commit_msg` | `branch_prefix_regex`, `prefix_format` | Auto ticket extraction |
| `pre_push` | `test_command`, `protected_branches`, `block_wip_commits` | Push guards |
| `pre_rebase` | `protected_branches` | Rebase protection |
| `post_checkout` / `post_merge` | `auto_install`, `lockfiles` | Dep sync triggers |
| `languages.*` | `formatter`, `linter`, `include_patterns`, `exclude_patterns` | Per-language tools |

## Language Setup

### C/C++
Requires: `clang-format`, `cppcheck`. Config: `.clang-format.yml`, `.clang-tidy`

### Python
Requires: `ruff`. Config: `ruff.toml`

### Go
Requires: `goimports` (or `gofmt`), `golangci-lint`. No extra config needed (uses Go conventions).

### JavaScript/TypeScript
Requires: `prettier`, `eslint`. Config: `.prettierrc`, `.eslintrc.*`

### Shell
Requires: `shfmt`, `shellcheck`. Config: `.shellcheckrc`

## Adding a New Language

1. Add entry to `config/hooks.json` → `languages` section
2. Add file pattern matching in `hooks/pre-commit`
3. Add extensions to `config/license-templates.json` if headers apply
4. Add editor rules to `.editorconfig`
5. Add install steps to `setup.sh`

## License Headers

Configure in `config/license-templates.json`:
- Set `copyright_holder` to your org
- Set `spdx_identifier` to your license (e.g., `MIT`, `Apache-2.0`, `Proprietary`)
- Set `enabled: false` to skip header checks entirely

## Troubleshooting

### Skip hooks temporarily
```bash
git commit --no-verify
git push --no-verify
```

### Debug mode
```bash
VOID_FILTER_DEBUG=1 git commit -m "test"
```

### Reset hooks path
```bash
git config --unset core.hooksPath
```

### Missing tool → graceful skip
Hooks check `command -v <tool>` before running. Missing tools are skipped, not errors.


## Shell Enhancements

void-filter includes an integrated developer shell experience. Installed via `./setup.sh` or manually:

```bash
bash shell/install-shell.sh
```

### What's Included

| Feature | Command | Description |
|---------|---------|-------------|
| Git prompt | (automatic) | Branch, ahead/behind, staged/unstaged/conflicts |
| Git aliases | `gs`, `gd`, `gc`, `gl` | Fast single-letter git workflow |
| AI fix | `vf-ai-fix` | AI explains and fixes hook errors |
| AI commit | `vf-ai-commit` | AI generates conventional commit messages |
| Branch creator | `gbranch feat PROJ-123 "desc"` | Creates properly-named branches |
| Test runner | `test-here` | Auto-detects and runs project tests |
| Project root | `cdroot` | Jump to nearest .git root |
| TODO finder | `todos` | Find all TODOs/FIXMEs in project |
| WIP save | `gwip` / `gunwip` | Quick checkpoint without hooks |

### AI Integration

Configure your AI backend:

```bash
# Option 1: Local (private, free) — requires ollama installed
export VOID_FILTER_AI_BACKEND="ollama"
export VOID_FILTER_AI_MODEL="codellama"

# Option 2: OpenAI (cloud)
export VOID_FILTER_AI_BACKEND="openai"
export OPENAI_API_KEY="sk-..."
```

**Workflow:**
1. You run `git commit`
2. Pre-commit hook catches linting/formatting errors
3. Run `vf-ai-fix` → AI analyzes the error and gives exact fix commands
4. Apply fixes, re-stage, commit again

Or let AI write the commit message: `vf-ai-commit` reads your staged diff and generates a proper conventional commit message.

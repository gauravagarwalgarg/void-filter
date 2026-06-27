#!/bin/bash
set -euo pipefail
# void-filter installer — configures git hooks for any repo
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT="${1:-.}"

if [[ ! -d "$PROJECT/.git" ]]; then
  echo "Error: $PROJECT is not a git repository"
  exit 1
fi

git -C "$PROJECT" config core.hooksPath "$SCRIPT_DIR/hooks"
echo "✓ Git hooks configured: $SCRIPT_DIR/hooks"
echo "  Hooks active: pre-commit, prepare-commit-msg, commit-msg,"
echo "                post-commit, post-checkout, post-merge, pre-rebase, pre-push"
echo ""
echo "  Config: $SCRIPT_DIR/config/hooks.json"
echo "  Customize license: $SCRIPT_DIR/config/license-templates.json"

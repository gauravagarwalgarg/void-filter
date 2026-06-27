#!/bin/bash
# void-filter: Developer Productivity Functions

# ─── Quick project navigation ──────────────────────────────────────────────────
# Jump to project root (nearest .git)
cdroot() {
  local dir="$PWD"
  while [[ "$dir" != "/" ]]; do
    if [[ -d "$dir/.git" ]]; then
      cd "$dir"
      return 0
    fi
    dir="$(dirname "$dir")"
  done
  echo "Not inside a git repository"
  return 1
}

# Create branch from Jira ticket (Google workflow)
# Usage: gbranch feat PROJ-123 "add user auth"
gbranch() {
  local type="${1:-feat}"
  local ticket="${2:-}"
  local desc="${3:-}"

  if [[ -z "$ticket" ]]; then
    echo "Usage: gbranch <type> <TICKET-ID> <description>"
    echo "Types: feat, fix, hotfix, chore, refactor, docs"
    return 1
  fi

  local slug=$(echo "$desc" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | tr -cd 'a-z0-9-')
  local branch="${type}/${ticket}-${slug}"
  git switch -c "$branch"
  echo "Created and switched to: $branch"
}

# Show what's changed since branching off main
gdiff-main() {
  local base="${1:-main}"
  git diff "$base"...HEAD --stat
  echo ""
  echo "Total commits: $(git rev-list --count $base..HEAD)"
}

# Interactive fixup: pick a recent commit to fixup
gfixup() {
  local commit
  commit=$(git log --oneline -20 | fzf --prompt="Fixup which commit? " | awk '{print $1}')
  if [[ -n "$commit" ]]; then
    git commit --fixup="$commit"
    echo "Created fixup for $commit. Run 'git rebase -i --autosquash' to apply."
  fi
}

# ─── Quick test runners ────────────────────────────────────────────────────────
# Detect and run tests for current project
test-here() {
  if [[ -f "Makefile" ]] && grep -q "^test:" Makefile; then
    make test
  elif [[ -f "go.mod" ]]; then
    go test ./... -v -count=1
  elif [[ -f "package.json" ]]; then
    npm test
  elif [[ -f "pytest.ini" ]] || [[ -f "setup.py" ]] || [[ -f "pyproject.toml" ]]; then
    python3 -m pytest -v
  elif [[ -f "Cargo.toml" ]]; then
    cargo test
  elif [[ -f "CMakeLists.txt" ]]; then
    cmake --build build --target test 2>/dev/null || (mkdir -p build && cd build && cmake .. && make test)
  else
    echo "No test runner detected. Supported: make, go, npm, pytest, cargo, cmake"
  fi
}

# ─── File size check (catch large files before commit) ─────────────────────────
check-large-files() {
  local max_kb="${1:-1000}"
  echo "Files larger than ${max_kb}KB in staging:"
  git diff --cached --name-only | while read -r f; do
    if [[ -f "$f" ]]; then
      local size_kb=$(du -k "$f" | cut -f1)
      if [[ $size_kb -gt $max_kb ]]; then
        echo "  ⚠ $f (${size_kb}KB)"
      fi
    fi
  done
}

# ─── TODO/FIXME finder ─────────────────────────────────────────────────────────
todos() {
  echo "═══ TODOs and FIXMEs in staged changes ═══"
  git diff --cached -U0 | grep -n "^+" | grep -iE "(TODO|FIXME|HACK|XXX|BUG)" | head -20
  echo ""
  echo "═══ All TODOs in project ═══"
  grep -rn --include="*.{py,go,cpp,c,h,js,ts,java,rs}" "TODO\|FIXME\|HACK" . 2>/dev/null | grep -v node_modules | grep -v vendor | grep -v .git | head -30
}

# ─── Performance: time command with stats ──────────────────────────────────────
bench() {
  local start=$(date +%s%N)
  "$@"
  local end=$(date +%s%N)
  local elapsed=$(( (end - start) / 1000000 ))
  echo "⏱  ${elapsed}ms"
}

export -f cdroot gbranch gdiff-main gfixup test-here check-large-files todos bench 2>/dev/null || true

#!/bin/bash
# void-filter: AI-Assisted Git Hook Error Resolution
# Uses local LLM (ollama) or OpenAI API to suggest fixes for lint/hook failures
#
# Usage:
#   vf-ai-fix              # Fix last hook failure
#   vf-ai-fix --explain    # Explain why the hook failed
#   vf-ai-commit           # AI generates conventional commit message

VOID_FILTER_DIR="${VOID_FILTER_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"

# ─── Configuration ─────────────────────────────────────────────────────────────
# Set one of these:
#   export VOID_FILTER_AI_BACKEND="ollama"     # Local (private, free)
#   export VOID_FILTER_AI_BACKEND="openai"     # Cloud (requires OPENAI_API_KEY)
#   export VOID_FILTER_AI_MODEL="codellama"    # ollama model name
#   export OPENAI_API_KEY="sk-..."             # for openai backend

VF_AI_BACKEND="${VOID_FILTER_AI_BACKEND:-ollama}"
VF_AI_MODEL="${VOID_FILTER_AI_MODEL:-codellama}"
VF_AI_LAST_ERROR="/tmp/void-filter-last-error.log"

# ─── Capture hook errors ───────────────────────────────────────────────────────
# This function wraps git commit to capture hook failures
vf-commit() {
  local output
  output=$(git commit "$@" 2>&1)
  local exit_code=$?

  echo "$output"

  if [[ $exit_code -ne 0 ]]; then
    echo "$output" > "$VF_AI_LAST_ERROR"
    echo ""
    echo "💡 Hook failed. Run 'vf-ai-fix' for AI-assisted resolution."
  fi

  return $exit_code
}

# ─── AI Fix: Analyze last error and suggest fixes ──────────────────────────────
vf-ai-fix() {
  if [[ ! -f "$VF_AI_LAST_ERROR" ]]; then
    echo "No recent hook errors found. Try committing first."
    return 1
  fi

  local error_content
  error_content=$(cat "$VF_AI_LAST_ERROR")
  local mode="${1:---fix}"

  local prompt="You are a senior developer. A git pre-commit hook failed with the following output.
Provide the EXACT commands to fix each issue. Be concise, no explanations unless --explain is used.

Hook output:
$error_content

$(if [[ "$mode" == "--explain" ]]; then echo "Explain WHY each issue matters and how to prevent it."; else echo "Give me the exact fix commands. One per line."; fi)"

  echo "🤖 Analyzing hook errors with $VF_AI_BACKEND ($VF_AI_MODEL)..."
  echo ""

  if [[ "$VF_AI_BACKEND" == "ollama" ]]; then
    if ! command -v ollama &>/dev/null; then
      echo "Error: ollama not installed. Install from https://ollama.ai"
      echo "Or set: export VOID_FILTER_AI_BACKEND=openai"
      return 1
    fi
    ollama run "$VF_AI_MODEL" "$prompt" 2>/dev/null
  elif [[ "$VF_AI_BACKEND" == "openai" ]]; then
    if [[ -z "${OPENAI_API_KEY:-}" ]]; then
      echo "Error: OPENAI_API_KEY not set"
      return 1
    fi
    curl -s https://api.openai.com/v1/chat/completions \
      -H "Authorization: Bearer $OPENAI_API_KEY" \
      -H "Content-Type: application/json" \
      -d "$(jq -n --arg prompt "$prompt" '{
        model: "gpt-4o-mini",
        messages: [{role: "user", content: $prompt}],
        temperature: 0.2
      }')" | jq -r '.choices[0].message.content'
  else
    echo "Unknown AI backend: $VF_AI_BACKEND"
    echo "Set VOID_FILTER_AI_BACKEND to 'ollama' or 'openai'"
    return 1
  fi
}

# ─── AI Commit Message Generator ───────────────────────────────────────────────
vf-ai-commit() {
  local diff
  diff=$(git diff --staged --stat)

  if [[ -z "$diff" ]]; then
    echo "No staged changes. Run 'git add' first."
    return 1
  fi

  local detailed_diff
  detailed_diff=$(git diff --staged | head -200)

  local prompt="Generate a conventional commit message for these changes.
Format: type(scope): description

Staged files:
$diff

Diff summary (first 200 lines):
$detailed_diff

Rules:
- type: feat|fix|docs|style|refactor|perf|test|build|ci|chore
- scope: the main area affected
- description: imperative mood, max 72 chars
- Add body if changes are complex (blank line between subject and body)

Return ONLY the commit message, nothing else."

  echo "🤖 Generating commit message..."
  local msg

  if [[ "$VF_AI_BACKEND" == "ollama" ]]; then
    msg=$(ollama run "$VF_AI_MODEL" "$prompt" 2>/dev/null)
  elif [[ "$VF_AI_BACKEND" == "openai" ]]; then
    msg=$(curl -s https://api.openai.com/v1/chat/completions \
      -H "Authorization: Bearer $OPENAI_API_KEY" \
      -H "Content-Type: application/json" \
      -d "$(jq -n --arg prompt "$prompt" '{
        model: "gpt-4o-mini",
        messages: [{role: "user", content: $prompt}],
        temperature: 0.3
      }')" | jq -r '.choices[0].message.content')
  fi

  if [[ -n "$msg" ]]; then
    echo ""
    echo "Suggested message:"
    echo "──────────────────"
    echo "$msg"
    echo "──────────────────"
    echo ""
    read -p "Use this message? [Y/n/e(dit)] " choice
    case "$choice" in
      n|N) echo "Aborted."; return 1 ;;
      e|E) git commit -e -m "$msg" ;;
      *) git commit -m "$msg" ;;
    esac
  else
    echo "Failed to generate message. Falling back to editor."
    git commit
  fi
}

# ─── Export functions ──────────────────────────────────────────────────────────
export -f vf-commit vf-ai-fix vf-ai-commit 2>/dev/null || true

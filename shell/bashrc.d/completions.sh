#!/bin/bash
# void-filter: Tab completions for custom commands

# Git completion (if not already loaded)
if [[ -f /usr/share/bash-completion/completions/git ]]; then
  source /usr/share/bash-completion/completions/git
fi

# Complete git aliases with git's own completion
__git_complete g __git_main 2>/dev/null || true
__git_complete gco _git_checkout 2>/dev/null || true
__git_complete gsw _git_switch 2>/dev/null || true
__git_complete gb _git_branch 2>/dev/null || true
__git_complete gcp _git_cherry_pick 2>/dev/null || true

# gbranch completion for types
_gbranch_completions() {
  local types="feat fix hotfix chore refactor docs perf test ci build"
  COMPREPLY=($(compgen -W "$types" -- "${COMP_WORDS[1]}"))
}
complete -F _gbranch_completions gbranch

# vf-ai-fix completion
_vf_ai_fix_completions() {
  COMPREPLY=($(compgen -W "--fix --explain" -- "${COMP_WORDS[1]}"))
}
complete -F _vf_ai_fix_completions vf-ai-fix

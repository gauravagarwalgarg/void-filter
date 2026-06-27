#!/bin/bash
# void-filter: Enhanced Git Prompt (magicmonty/bash-git-prompt)
# Sourced by setup into ~/.bashrc

VOID_FILTER_DIR="${VOID_FILTER_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
GIT_PROMPT_DIR="$VOID_FILTER_DIR/bash-git-prompt"

if [[ -f "$GIT_PROMPT_DIR/gitprompt.sh" ]]; then
  # Show prompt only inside git repos (cleaner non-git dirs)
  GIT_PROMPT_ONLY_IN_REPO=1

  # Theme: informative, compact, colorful
  GIT_PROMPT_THEME=Single_line_Solarized

  # Show upstream tracking
  GIT_PROMPT_SHOW_UPSTREAM=1

  # Show untracked files count
  GIT_PROMPT_SHOW_UNTRACKED_FILES=normal

  # Custom start/end for non-git directories
  GIT_PROMPT_START_USER="\[\033[01;32m\]\u@\h\[\033[00m\]:\[\033[01;34m\]\w\[\033[00m\]"
  GIT_PROMPT_END=" \$ "

  source "$GIT_PROMPT_DIR/gitprompt.sh"
fi

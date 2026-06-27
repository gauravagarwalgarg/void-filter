#!/bin/bash
# void-filter: Developer Productivity Aliases
# Sourced by setup into ~/.bashrc

# ─── Git shortcuts (Google-style workflow) ─────────────────────────────────────
alias g='git'
alias gs='git status -sb'
alias gd='git diff'
alias gds='git diff --staged'
alias ga='git add'
alias gc='git commit'
alias gca='git commit --amend --no-edit'
alias gco='git checkout'
alias gsw='git switch'
alias gp='git push'
alias gpf='git push --force-with-lease'  # safer than --force
alias gl='git log --oneline -20 --graph --decorate'
alias gla='git log --oneline --all --graph --decorate'
alias gb='git branch -vv'
alias gst='git stash'
alias gstp='git stash pop'
alias grb='git rebase -i'
alias gcp='git cherry-pick'
alias gclean='git clean -fd'
alias gwip='git add -A && git commit --no-verify -m "WIP: checkpoint"'
alias gunwip='git log -1 --format="%s" | grep -q "WIP" && git reset HEAD~1'

# ─── Navigation ────────────────────────────────────────────────────────────────
alias ..='cd ..'
alias ...='cd ../..'
alias ....='cd ../../..'
alias ll='ls -alFh --color=auto --group-directories-first'
alias la='ls -A --color=auto'
alias lt='ls -lt --color=auto | head -20'  # recent files
alias tree='tree -C --dirsfirst -I "node_modules|.git|__pycache__|build|dist|vendor"'

# ─── Development ──────────────────────────────────────────────────────────────
alias py='python3'
alias ipy='python3 -m IPython'
alias serve='python3 -m http.server 8000'
alias ports='ss -tlnp'
alias myip='curl -s ifconfig.me'
alias dps='docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"'
alias dc='docker compose'

# ─── Search & Find ─────────────────────────────────────────────────────────────
alias rg='rg --hidden --glob "!.git"'
alias fd='fd --hidden --exclude .git'
alias grep='grep --color=auto'

# ─── Safety ────────────────────────────────────────────────────────────────────
alias rm='rm -I'  # confirm before deleting > 3 files
alias cp='cp -i'
alias mv='mv -i'

# ─── void-filter specific ─────────────────────────────────────────────────────
alias vf-lint='python3 ${VOID_FILTER_DIR}/Tools/Git/Lint/lint_hook.py --all'
alias vf-fix='vf-ai-fix'
alias vf-hooks='cat ${VOID_FILTER_DIR}/config/hooks.json | python3 -m json.tool'

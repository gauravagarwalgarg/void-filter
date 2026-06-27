#!/bin/bash
# setup.sh Install all development tools and configure git hooks for void-filter
#
# Usage:
#   sudo ./setup.sh /absolute/path/to/project
#
# Idempotent: safe to re-run. Skips already-installed tools, updates configs.
#
# What this installs:
#   C/C++:       LLVM toolchain (clang-format, clang-tidy, clang), GCC, cppcheck
#   Python:      ruff (lint + format + security), pylint, pycodestyle, pydocstyle
#   Go:          gofmt, goimports, golangci-lint, go vet (via Go toolchain)
#   JavaScript:  prettier, eslint (via npm)
#   Shell:       shellcheck, shfmt
#   YAML:        yamllint
#   Protobuf:    buf
#   BitBake:     oelint-adv
#   Debug:       valgrind, gdb, strace, ltrace, lcov

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LLVM_VERSION="18"

echo "============================================"
echo " void-filter Development Environment Setup"
echo "============================================"
echo ""

# ─── Validate arguments ────────────────────────────────────────────────────────

if [[ $EUID -ne 0 ]]; then
    echo "ERROR: This script requires sudo. Run: sudo ./setup.sh /path/to/project"
    exit 1
fi

if [[ $# -eq 0 ]]; then
    echo "ERROR: Provide the absolute path of the project."
    echo "Usage: sudo ./setup.sh /absolute/path/to/project"
    exit 1
fi

project_path="$1"

if [[ ! -d "$project_path" ]]; then
    echo "ERROR: Invalid project path: $project_path"
    exit 1
fi

if [[ ! -d "$project_path/.git" ]]; then
    echo "ERROR: $project_path is not a git repository"
    exit 1
fi

echo "Project: $project_path"
echo ""

# ─── Helper: check if command exists ──────────────────────────────────────────

has_cmd() { command -v "$1" &>/dev/null; }

# ─── Add LLVM apt repository (Ubuntu/Debian) ─────────────────────────────────

setup_llvm_repo() {
    echo "--- Adding LLVM $LLVM_VERSION repository ---"

    if [[ -f "/etc/apt/sources.list.d/llvm-${LLVM_VERSION}.list" ]]; then
        echo "  [OK] LLVM $LLVM_VERSION repo already configured"
        return 0
    fi

    apt-get install -y -qq wget gnupg software-properties-common lsb-release 2>/dev/null || true

    local codename
    codename=$(lsb_release -cs 2>/dev/null || echo "jammy")

    wget -qO- https://apt.llvm.org/llvm-snapshot.gpg.key | tee /etc/apt/trusted.gpg.d/llvm-snapshot.asc >/dev/null 2>&1
    echo "deb http://apt.llvm.org/${codename}/ llvm-toolchain-${codename}-${LLVM_VERSION} main" \
        > "/etc/apt/sources.list.d/llvm-${LLVM_VERSION}.list"

    echo "  [OK] LLVM $LLVM_VERSION repo added for $codename"
}

# ─── Install system package ───────────────────────────────────────────────────

install_apt() {
    local pkg="$1"
    local cmd="${2:-$pkg}"

    if has_cmd "$cmd"; then
        echo "  [OK] $cmd ($(which $cmd))"
        return 0
    fi

    echo -n "  [INSTALL] $pkg..."
    if apt-get install -y "$pkg" 2>&1 | tail -5; then
        echo " done"
    else
        echo " FAILED (see error above)"
        return 1
    fi
}

# ─── Install pip package ──────────────────────────────────────────────────────

install_pip() {
    local pkg="$1"
    local version="${2:-}"
    local cmd="${3:-$pkg}"

    if has_cmd "$cmd"; then
        echo "  [OK] $cmd ($(which $cmd))"
        return 0
    fi

    local install_arg="$pkg"
    [[ -n "$version" ]] && install_arg="$pkg==$version"

    echo -n "  [INSTALL] $pkg..."
    if pip3 install --quiet --break-system-packages "$install_arg" 2>/dev/null; then
        echo " done"
    elif pip3 install --quiet "$install_arg" 2>/dev/null; then
        echo " done"
    else
        echo " FAILED"
        return 1
    fi
}

# ─── Create unversioned symlinks for LLVM tools ──────────────────────────────

symlink_llvm() {
    local tool="$1"
    local versioned="${tool}-${LLVM_VERSION}"

    if has_cmd "$tool"; then
        return 0
    fi

    if has_cmd "$versioned"; then
        ln -sf "$(which $versioned)" "/usr/local/bin/$tool"
        echo "  [LINK] $tool -> $versioned"
    fi
}

# ═══════════════════════════════════════════════════════════════════════════════
# INSTALLATION
# ═══════════════════════════════════════════════════════════════════════════════

# ─── LLVM Toolchain ───────────────────────────────────────────────────────────

setup_llvm_repo

echo ""
echo "--- Updating package index ---"
apt-get update -qq 2>/dev/null || echo "  [WARN] apt-get update failed (check network/proxy)"

echo ""
echo "--- LLVM/Clang Toolchain (v$LLVM_VERSION) ---"
install_apt "clang-format-${LLVM_VERSION}" "clang-format-${LLVM_VERSION}"
install_apt "clang-tidy-${LLVM_VERSION}" "clang-tidy-${LLVM_VERSION}"
install_apt "clang-${LLVM_VERSION}" "clang-${LLVM_VERSION}"

symlink_llvm clang-format
symlink_llvm clang-tidy
symlink_llvm clang

echo ""

# ─── GCC Toolchain ────────────────────────────────────────────────────────────

echo "--- GCC Toolchain ---"
install_apt gcc gcc
install_apt g++ g++
install_apt gcov gcov

echo ""

# ─── C/C++ Static Analysis ────────────────────────────────────────────────────

echo "--- C/C++ Static Analysis ---"
install_apt cppcheck cppcheck

echo ""

# ─── Go Toolchain ─────────────────────────────────────────────────────────────

echo "--- Go Toolchain ---"
if has_cmd go; then
    echo "  [OK] go ($(go version))"
else
    echo -n "  [INSTALL] golang..."
    apt-get install -y golang 2>&1 | tail -3
    echo " done"
fi

# Go tools (goimports, golangci-lint)
if has_cmd goimports; then
    echo "  [OK] goimports ($(which goimports))"
else
    echo -n "  [INSTALL] goimports..."
    go install golang.org/x/tools/cmd/goimports@latest 2>/dev/null && echo " done" || echo " FAILED"
fi

if has_cmd golangci-lint; then
    echo "  [OK] golangci-lint ($(which golangci-lint))"
else
    echo -n "  [INSTALL] golangci-lint..."
    curl -sSfL https://raw.githubusercontent.com/golangci/golangci-lint/master/install.sh | sh -s -- -b /usr/local/bin latest 2>/dev/null && echo " done" || echo " FAILED"
fi

echo ""

# ─── Python Tools ─────────────────────────────────────────────────────────────

echo "--- Python Lint, Format & Security ---"
pip3 install --quiet --break-system-packages --upgrade pip 2>/dev/null || \
    pip3 install --quiet --upgrade pip 2>/dev/null || true
install_pip ruff "" ruff
install_pip pylint "3.2.7" pylint
install_pip pycodestyle "2.12.1" pycodestyle
install_pip pydocstyle "6.3.0" pydocstyle

echo ""

# ─── JavaScript/TypeScript Tools ──────────────────────────────────────────────

echo "--- JavaScript/TypeScript ---"
if has_cmd node; then
    echo "  [OK] node ($(node --version))"
else
    echo -n "  [INSTALL] nodejs..."
    apt-get install -y nodejs npm 2>&1 | tail -3
    echo " done"
fi

if has_cmd prettier; then
    echo "  [OK] prettier ($(which prettier))"
else
    echo -n "  [INSTALL] prettier..."
    npm install -g prettier 2>/dev/null && echo " done" || echo " FAILED"
fi

if has_cmd eslint; then
    echo "  [OK] eslint ($(which eslint))"
else
    echo -n "  [INSTALL] eslint..."
    npm install -g eslint 2>/dev/null && echo " done" || echo " FAILED"
fi

echo ""

# ─── Shell Tools ──────────────────────────────────────────────────────────────

echo "--- Shell Script Analysis ---"
install_apt shellcheck shellcheck

if has_cmd shfmt; then
    echo "  [OK] shfmt ($(which shfmt))"
else
    echo -n "  [INSTALL] shfmt..."
    if has_cmd go; then
        go install mvdan.cc/sh/v3/cmd/shfmt@latest 2>/dev/null && echo " done" || echo " FAILED"
    else
        # Try snap or binary download
        snap install shfmt 2>/dev/null && echo " done" || echo " FAILED (install Go first)"
    fi
fi

echo ""

# ─── YAML Tools ───────────────────────────────────────────────────────────────

echo "--- YAML Validation ---"
install_pip yamllint "" yamllint

echo ""

# ─── Protobuf Tools ───────────────────────────────────────────────────────────

echo "--- Protobuf (buf) ---"
if has_cmd buf; then
    echo "  [OK] buf ($(buf --version 2>&1))"
else
    echo -n "  [INSTALL] buf..."
    curl -sSL "https://github.com/bufbuild/buf/releases/latest/download/buf-$(uname -s)-$(uname -m)" -o /usr/local/bin/buf && \
        chmod +x /usr/local/bin/buf && echo " done" || echo " FAILED"
fi

echo ""

# ─── BitBake/Yocto Tools ─────────────────────────────────────────────────────

echo "--- BitBake/Yocto Linting ---"
install_pip oelint-adv "" oelint-adv

echo ""

# ─── Debug & Profiling Tools ──────────────────────────────────────────────────

echo "--- Debug & Profiling ---"
install_apt valgrind valgrind
install_apt gdb gdb
install_apt strace strace
install_apt ltrace ltrace
install_apt lcov lcov

echo ""

# ─── Configure Git Hooks ──────────────────────────────────────────────────────

echo "--- Git Hooks Configuration ---"

hooks_path="$SCRIPT_DIR/hooks"
git -C "$project_path" config core.hooksPath "$hooks_path"
echo "  [OK] core.hooksPath = $hooks_path"

# Ensure hook scripts are executable
chmod +x "$hooks_path"/* 2>/dev/null || true

echo ""

# ─── Verify Installation ──────────────────────────────────────────────────────

echo "--- Verification ---"
PASS=0
FAIL=0

verify() {
    local cmd="$1"
    local desc="$2"
    if has_cmd "$cmd"; then
        echo "  ✓ $desc ($($cmd --version 2>&1 | head -1))"
        PASS=$((PASS + 1))
    else
        echo "  ✗ $desc NOT FOUND"
        FAIL=$((FAIL + 1))
    fi
}

verify clang-format "C/C++ formatter"
verify clang-tidy   "C/C++ static analyzer"
verify clang        "Clang compiler"
verify gcc          "GCC compiler"
verify cppcheck     "C/C++ bug finder"
verify go           "Go compiler"
verify goimports    "Go formatter"
verify golangci-lint "Go linter"
verify ruff         "Python linter/formatter"
verify prettier     "JS/TS formatter"
verify eslint       "JS/TS linter"
verify shellcheck   "Shell linter"
verify shfmt        "Shell formatter"
verify yamllint     "YAML linter"
verify buf          "Protobuf linter"
verify oelint-adv   "BitBake linter"
verify valgrind     "Memory debugger"
verify gdb          "Debugger"
verify lcov         "Coverage reports"

echo ""
echo "  Result: $PASS passed, $FAIL failed"

# ─── Shell Enhancements (non-root, for the invoking user) ─────────────────────

echo "--- Shell Enhancements ---"
# Run shell install as the real user (not root)
REAL_USER="${SUDO_USER:-$USER}"
REAL_HOME=$(eval echo "~$REAL_USER")

if [[ -n "$REAL_USER" && "$REAL_USER" != "root" ]]; then
  su - "$REAL_USER" -c "bash '$SCRIPT_DIR/shell/install-shell.sh'" 2>/dev/null || \
    echo "  [WARN] Shell enhancements skipped (run manually: bash $SCRIPT_DIR/shell/install-shell.sh)"
else
  echo "  [SKIP] Shell enhancements (run as non-root: bash $SCRIPT_DIR/shell/install-shell.sh)"
fi

# ─── Editor Setup: Vim + VSCode ────────────────────────────────────────────────

echo ""
echo "--- Editor Setup (Vim + VSCode) ---"

REAL_USER="${SUDO_USER:-$USER}"
REAL_HOME=$(eval echo "~$REAL_USER")

# Vim: clone dotvim config if not present
DOTVIM_DIR="$REAL_HOME/.vim"
if [[ ! -f "$DOTVIM_DIR/vimrc" ]]; then
    echo -n "  [INSTALL] dotvim (gauravagarwalgarg/dotvim)..."
    install_apt vim vim
    su - "$REAL_USER" -c "
      git clone --depth 1 https://github.com/gauravagarwalgarg/dotvim.git '$DOTVIM_DIR' 2>/dev/null && \
      ln -sf '$DOTVIM_DIR/vimrc' '$REAL_HOME/.vimrc' 2>/dev/null
    " && echo " done" || echo " FAILED"
    # Install vim-plug plugins
    su - "$REAL_USER" -c "vim -es -u '$REAL_HOME/.vimrc' -i NONE -c 'PlugInstall' -c 'qa' 2>/dev/null" || true
else
    echo "  [OK] dotvim already at $DOTVIM_DIR"
fi

# VSCode: install extensions if 'code' is available
if has_cmd code; then
    echo "  [OK] VSCode detected installing workspace extensions..."
    EXTENSIONS=(
        "ms-vscode-remote.remote-wsl"
        "ms-vscode-remote.remote-containers"
        "ms-vscode-remote.remote-ssh"
        "eamodio.gitlens"
        "ms-vscode.cpptools"
        "ms-python.python"
        "golang.go"
        "rust-lang.rust-analyzer"
        "redhat.vscode-yaml"
        "vscodevim.vim"
    )
    for ext in "${EXTENSIONS[@]}"; do
        su - "$REAL_USER" -c "code --install-extension '$ext' --force 2>/dev/null" && \
            echo "    ✓ $ext" || echo "    ✗ $ext (skipped)"
    done
else
    echo "  [SKIP] VSCode not found (install separately, then re-run)"
    echo "         Extensions listed in .vscode/extensions.json"
fi

echo ""
echo ""
echo "============================================"
echo " Setup Complete"
echo "============================================"
echo ""
echo " Git hooks active on every commit:"
echo "   • pre-commit:         format, lint, secrets scan, license headers"
echo "   • prepare-commit-msg: auto ticket prefix from branch name"
echo "   • commit-msg:         conventional commits validation"
echo "   • post-commit:        summary + optional webhook"
echo "   • post-checkout:      lockfile change detection"
echo "   • post-merge:         dependency sync"
echo "   • pre-rebase:         protect published branches"
echo "   • pre-push:           run tests, block WIP pushes"
echo ""
echo " Config: $SCRIPT_DIR/config/hooks.json"
echo " License: $SCRIPT_DIR/config/license-templates.json"
echo ""
echo " Re-run this script anytime to update tools."
echo ""

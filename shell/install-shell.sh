#!/bin/bash
# Install void-filter shell enhancements into user's bashrc
set -euo pipefail

SHELL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VOID_FILTER_DIR="$(dirname "$SHELL_DIR")"
BASHRC="${HOME}/.bashrc"
MARKER="# >>> void-filter shell enhancements >>>"
MARKER_END="# <<< void-filter shell enhancements <<<"

echo "Installing void-filter shell enhancements..."

# Remove old installation if exists
if grep -q "$MARKER" "$BASHRC" 2>/dev/null; then
  sed -i "/$MARKER/,/$MARKER_END/d" "$BASHRC"
  echo "  Removed previous installation"
fi

# Append source block
cat >> "$BASHRC" << EOF

$MARKER
export VOID_FILTER_DIR="$VOID_FILTER_DIR"
for f in "\$VOID_FILTER_DIR/shell/bashrc.d/"*.sh; do
  [[ -f "\$f" ]] && source "\$f"
done
$MARKER_END
EOF

echo "  ✓ Added to $BASHRC"
echo ""
echo "  Shell features installed:"
echo "    • Informative git prompt (branch, status, ahead/behind)"
echo "    • Git aliases (gs, gd, ga, gc, gl, gp, gwip...)"
echo "    • AI-assisted hook fixing (vf-ai-fix, vf-ai-commit)"
echo "    • Developer functions (cdroot, gbranch, test-here, todos)"
echo ""
echo "  Restart your shell or run: source ~/.bashrc"

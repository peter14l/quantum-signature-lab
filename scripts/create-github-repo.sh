#!/usr/bin/env bash
set -euo pipefail

REPO_NAME="${1:-quantum-signature-lab}"
VISIBILITY="${2:-private}"

if [[ "$VISIBILITY" != "private" && "$VISIBILITY" != "public" ]]; then
  echo "Usage: $0 [repo-name] [private|public]" >&2
  exit 2
fi

command -v gh >/dev/null 2>&1 || { echo "GitHub CLI (gh) is required." >&2; exit 1; }
gh auth status >/dev/null

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git init
fi

git branch -M main
git add .
if ! git diff --cached --quiet; then
  git commit -m "chore: initialize Quantum Signature Lab"
fi

gh repo create "$REPO_NAME" "--$VISIBILITY" --source=. --remote=origin --push
echo "Created https://github.com/$(gh api user --jq .login)/$REPO_NAME"
echo "Next: enable branch protection and require the CI checks before merging."

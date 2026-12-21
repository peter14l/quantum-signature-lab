#!/usr/bin/env bash
set -euo pipefail

# Configure GitHub branch protection for `main` using the GitHub CLI (`gh`).
# Usage: bash scripts/setup-branch-protection.sh [owner/repo] [branch]

REPO="${1:-}"
BRANCH="${2:-main}"

command -v gh >/dev/null 2>&1 || { echo "GitHub CLI (gh) is required." >&2; exit 1; }
gh auth status >/dev/null

if [[ -z "$REPO" ]]; then
  REPO="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
fi

echo "Configuring branch protection for ${REPO} (${BRANCH})..."

# Required status check names must match job names in .github/workflows/ci.yml:
#   - backend
#   - frontend
gh api \
  --method PUT \
  -H "Accept: application/vnd.github+json" \
  "/repos/${REPO}/branches/${BRANCH}/protection" \
  --input - <<'EOF'
{
  "required_status_checks": {
    "strict": true,
    "contexts": ["backend", "frontend"]
  },
  "enforce_admins": true,
  "required_pull_request_reviews": {
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": false,
    "required_approving_review_count": 1
  },
  "restrictions": null,
  "required_linear_history": true,
  "allow_force_pushes": false,
  "allow_deletions": false
}
EOF

# Also enable automatic deletion of merged PR branches.
gh api \
  --method PATCH \
  -H "Accept: application/vnd.github+json" \
  "/repos/${REPO}" \
  -f delete_branch_on_merge=true >/dev/null

echo "Branch protection enabled on ${REPO}:${BRANCH}."
echo "Note: If working solo on a private repo without a second reviewer,"
echo "set required_approving_review_count to 0 or use admin bypass only when necessary."

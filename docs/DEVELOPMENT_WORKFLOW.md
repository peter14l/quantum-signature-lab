# Development workflow (CI-first)

## One-time repository setup
```bash
gh auth login
bash scripts/create-github-repo.sh quantum-signature-lab private
```

## Day-to-day
1. Pull latest `main`; create a short feature branch.
2. Work on one micro-task.
3. Commit with a Conventional Commit message.
4. Push branch and open PR with `gh pr create`.
5. Let GitHub Actions run the full checks.
6. Inspect CI using `gh pr checks` and `gh run view`.
7. Fix failures in a focused commit; merge only after required checks and review.

## Remote CI commands
```bash
gh workflow list
gh workflow run ci.yml
gh run list --limit 5
gh run watch
```

## Resource policy
- Do not run large quantum simulations on developer laptops.
- Keep local checks limited to focused unit tests and static inspection.
- Use manual workflow dispatch for bounded benchmarks.
- Store benchmark JSON/CSV as Actions artifacts, not committed files.
- Do not use GPU acceleration in MVP; small NumPy state simulations are CPU-oriented.

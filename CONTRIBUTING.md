# Contributing to PackTally

Pick a topic in [ISSUES.md](ISSUES.md) or propose your own use case. Search open issues and pull requests first. Mention the proposal number and explain your approach so others can coordinate.

1. Fork the repository and create a branch from the default branch.
2. Run `python -m unittest -v` from the repository root.
3. Add a failing example to test_app.py and implement the change in packtally.py. Use synthetic data and avoid committing personal records.
4. Test the acceptance case and at least one edge case. Preserve existing output by default where possible.
5. Update README.md for new options and open a focused pull request with a reproducible example.

Maintainers review correctness, usefulness, compatibility and test coverage. A proposal is open for discussion and carries no promise of a merge.

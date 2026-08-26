# FraudOps v1.0.0 Release Checklist

Run these commands from the repository root immediately before creating the release tag.

## 1. Confirm a clean dependency install

```bash
rm -rf .venv venv
uv sync --frozen
```

## 2. Run automated checks

```bash
uv run pytest -q
uv run ruff check src tests app.py
uv run ruff format --check src tests app.py
```

Expected test result: **10 passed**.

## 3. Smoke-test the dashboard

```bash
uv run streamlit run app.py
```

Check that:

- the app opens without missing-file errors;
- Team 1 and the capacity selector are visible;
- 100%, 75%, 50%, 25%, and 10% scenarios load;
- the 100% scenario shows 4,051 human reviews and total decision cost 150.332;
- strategy comparison reports Smart Analyst Routing as the lowest-cost strategy.

Stop Streamlit after the check.

## 4. Mark the final roadmap items

After the clean-install smoke test succeeds, mark `Verify clean installation from repository` as complete in `docs/ROADMAP.md`.

## 5. Commit the v1.0 finalisation

```bash
git add .
git status
git commit -m "release: finalize FraudOps v1.0.0"
git push origin main
```

## 6. Create and push the release tag

```bash
git tag -a v1.0.0 -m "FraudOps v1.0.0"
git push origin v1.0.0
```

Then mark the `Tag v1.0.0` roadmap task complete in a small follow-up documentation commit if you want the roadmap itself to reflect the published tag.

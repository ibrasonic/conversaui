# Contributing

Thank you for helping build ConversaUI.

1. Open an issue before large architectural work.
2. Keep the core UI-only and framework-independent.
3. Add focused tests for every behavior change.
4. Include keyboard and screen-reader implications in UI pull requests.
5. Run Python, frontend, browser, and accessibility checks before submitting.

Code should favor explicit types, small modules, actionable errors, and public API
documentation. Do not add dependencies on agent frameworks, model providers,
transcription engines, text-to-speech engines, vector databases, or orchestration
libraries. Applications integrate those systems behind ConversaUI's backend contract.

## Development checks

```bash
python -m pip install -e ".[dev]"
ruff check .
mypy
pytest
python -m build
python -m twine check dist/*

cd frontend
npm ci
npm run check
npm run format:check
npm run test
npm run build
npm run test:e2e
```

Generated frontend assets in `src/conversaui/static` must be committed with the
source changes that produced them.


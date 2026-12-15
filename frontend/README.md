# ConversaUI frontend

The bundled Svelte frontend for ConversaUI. It is compiled into
`src/conversaui/static` and is not published as a separate npm package.

## Development

```bash
npm ci
npm run check
npm run format:check
npm run test
npm run build
npm run test:e2e
```

The browser tests start the Python example application. Install the root Python
package before running them:

```bash
python -m pip install -e ".[dev]"
```

Do not edit generated files under `src/conversaui/static`; change `frontend/src`
and rebuild instead.

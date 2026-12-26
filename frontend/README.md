# Warden frontend

A small React + TypeScript + Tailwind dashboard for Warden: paste a source
file (and optionally a `requirements.txt`), run it through the
review/test-gen/security pipeline, and see the results — severity-sorted
findings, dependency CVEs, and generated tests.

## Development

```bash
npm install
npm run dev
```

The dev server proxies `/api` and `/healthz` to `http://localhost:9000`
(see `vite.config.ts`) — run the backend separately on that port.

## Production

```bash
npm run build
```

Outputs to `dist/`. The Warden FastAPI app (`warden/api/main.py`) serves
`dist/` directly at `/` when it exists, so the built frontend and the API
are one deployed app, same origin — no separate hosting or CORS
configuration needed.

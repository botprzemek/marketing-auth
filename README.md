# Marketing Auth — RBAC on FastAPI (Cloudflare Workers)

RBAC API with roles, permissions and access-check. Runs on Cloudflare Python Workers with D1 (source of truth) and KV (permissions cache).

## Project Layout

- `src/` — app modules (`app.py`, routes, repo, cache, adapters)
- `migrations/` — D1 schema (`0001_seed.sql`)
- `wrangler.jsonc` — Workers config (bindings: `D1`, `RBAC`)
- `tests/` — pytest E2E tests using in-memory SQLite

## Local Tests (pytest)

```powershell
python -m pip install -U pip ;
python -m pip install fastapi jinja2 markupsafe webtypy pytest httpx pytest-asyncio anyio ;
pytest -q
```

## Cloudflare D1 — Apply Migrations

```powershell
wrangler d1 migrations apply marketing-auth --local
# or against remote (production env)
wrangler d1 migrations apply marketing-auth --env production
```

## Run Locally (Workers dev)

```powershell
wrangler dev
```

When running under Workers, the app uses:

- D1 via binding `D1` (wired in `src/worker.py` through `adapters.D1DB`)
- KV via binding `RBAC` (wired in `src/worker.py` through `adapters.KVStore`)

## Quick API Smoke (PowerShell curl)

```powershell
curl -X POST http://127.0.0.1:8787/roles -H "content-type: application/json" -d '{"name":"admin","description":"System administrator"}'
curl -X POST http://127.0.0.1:8787/permissions -H "content-type: application/json" -d '{"name":"article:publish","description":"Publish"}'
curl -X POST http://127.0.0.1:8787/roles/1/permissions -H "content-type: application/json" -d '{"permission_ids":[1]}'
curl -X POST http://127.0.0.1:8787/users/10/roles -H "content-type: application/json" -d '{"role_ids":[1]}'
curl -X GET  http://127.0.0.1:8787/users/10/permissions
curl -X POST http://127.0.0.1:8787/access/check -H "content-type: application/json" -d '{"user_id":10,"permission":"article:publish"}'
```

## Notes

- D1 is the source of truth. KV caches `user_perms:{user_id}` JSON list for faster `/users/{id}/permissions` and `/access/check`.
- Cache invalidates on role-permission changes, user-role changes, and when roles/permissions are deleted.

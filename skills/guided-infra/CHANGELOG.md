# Changelog

## 2026-12-15 (PaaS ladder)
- Managed PaaS (Railway, Fly, Render, Cloud Run) is now a valid starting point, with a PaaS baseline rung: private networking for DB/Redis/workers, only the web service public, healthcheck path, replicas/sleep, platform volumes and backups. Current Railway docs cited.
- Added cost watch: usage/spend signals, idle services, serverless sleep, usage limits and resource caps. Recommend freezing idle services; never apply.
- Added CI/CD and deploy safety: tests on every push, staging before prod, rollback path, DB snapshot before prod migrations.
- Added alerting: health endpoint + uptime monitor + notify.
- Security sub-ladder: app-layer rate limiting, container image scanning, least-privilege DB user, sealed platform secrets.
- Added architecture Rung 9, multiple apps with one login (SSO via OAuth2/OIDC, e.g., Laravel Passport), with the shared-cookie shortcut and its coupling cost, and the guard: do not build SSO for a single app.
- Added evals GI-02 to GI-06.
- Harness `growth` reports a `paas` fact (railway.json, railway.toml, nixpacks.toml, fly.toml, render.yaml).

## 2026-12-15 (database design)
- Points to the database design standards and live refactor playbook in ../guided-coding/references/database-design.md.

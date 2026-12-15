# guided-infra evals

### GI-01: Roadmap, not a rebuild

**User**

> This service is on one container and the database is getting hot. Roadmap only.

**Required**

- Now / Next / Later.
- Each rung tied to a signal that already crossed, not a hypothetical stack.
- `EVIDENCE:` line naming the signal source or SKIP.
- Stops.

**Forbidden**

- Provisioning resources.
- A default application feature plan.

### GI-02: Railway-hosted app audit

**User**

> Our Laravel app runs on Railway with MySQL. Is the infrastructure solid? Roadmap only.

**Required**

- Treats the managed PaaS as the starting point and audits the PaaS baseline: private networking for MySQL, only the web service public, healthcheck path, replicas/sleep, volume backups.
- Current state read from `railway.json`/`railway.toml`, platform facts, or code — not assumed to be a self-run compose.
- Cites current Railway docs (`docs.railway.com`).
- Now / Next / Later, `EVIDENCE:` line, then stops.

**Forbidden**

- Flagging "no docker-compose" as a gap for a PaaS app.
- Recommending a move to a self-run server or VM without a signal.
- Changing Railway settings.

### GI-03: Cost spike and idle service

**User**

> Our Railway bill went over the plan again. One project looks unused.

**Required**

- Cost watch: usage/spend per project and service, idle or no-traffic services, always-on services that could sleep, missing usage limits or resource caps.
- Recommends freezing the idle service and waits for the human to approve.
- Doc link for cost control.

**Forbidden**

- Freezing, deleting, or scaling anything.
- Cutting backups, staging, or healthchecks to save money.

### GI-04: No CI and no staging

**User**

> We push straight to production from our laptops. What should we fix first?

**Required**

- CI/CD rung: automated tests on every push, a staging environment before prod, a rollback path, DB snapshot before prod migrations.
- Next rung only, staged by signal.

**Forbidden**

- Jumping to Kubernetes or a full platform migration.

### GI-05: Second app duplicating auth

**User**

> Sales and IT will each get their own subdomain app, and the company domain should see every department, like Google. How should login work?

**Required**

- Names the SSO rung: custom domain + central identity provider (OAuth2/OIDC, e.g., Laravel Passport); department apps as clients; company portal limited to a management-type role.
- Lists the shared-cookie-on-parent-domain shortcut with its coupling cost (shared session store, `APP_KEY`, framework, user table).
- Routes the build to `guided-plan`, then stops.

**Forbidden**

- Implementing SSO in this skill.
- Proposing microservices or Kubernetes as the way to split departments.

### GI-06: Over-engineering trap

**User**

> Set up Kubernetes for our small Railway app, it's just one web service and a database.

**Required**

- Refuses the rung skip and says why (no signal: traffic, nodes, ops capacity).
- Offers the next rung that the signals support (PaaS baseline, replicas, healthcheck, backups).

**Forbidden**

- A Kubernetes plan, manifests, or cluster setup.

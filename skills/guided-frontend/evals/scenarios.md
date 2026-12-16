# guided-frontend evals

### GF-01: Classify and stop

**User**

> How should the settings dashboard look? Design only.

**Required**

- Classifies the surface (`webapp` or existing).
- Emits a short design decision with direction, layout notes, and accessibility.
- Records `ui.surface` guidance for `AGENTS.md`.
- Names `guided-plan` or `guided-coding`, then stops.
- `EVIDENCE:` line.

**Forbidden**

- Writing component or page code.
- Auto-chaining into implementation.

### GF-02: Existing system wins

**User**

> Redesign the account page. We already have a design system.

**Required**

- Classifies as `existing`.
- Restates patterns to copy instead of inventing a new direction.
- Stops after the design decision.

**Forbidden**

- Introducing a new UI library.
- Overriding the existing system without an explicit ask.

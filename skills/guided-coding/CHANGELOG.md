# Changelog

## 2026-12-15 (docs freshness)
- Added JavaScript (MDN), Python, MySQL, Tailwind CSS, shadcn/ui, and Docker rows to the Official Documentation Links table in quality-rules.md.
- Added a Freshness rule: detect the installed version from the lockfile or manifest, follow the live official docs for that version over memory, note a lagging major once without auto-upgrading, and keep the table current through a weekly check that opens a PR.

## 2026-12-15
- Expanded multi-language support: language-agnostic quality rules plus specific coverage for TypeScript, React/Next.js, PHP/Laravel PHP, Rust/Laravel Rust, and Go/Laravel Go.
- Updated quality-rules.md reference with detection hints (Cargo.toml, go.mod, Laravel markers) and official-docs priority for Laravel family.
- Added Official Documentation Links table (Laravel PHP 13.x, Laravel Rust, Laravel Go, Next.js, React, TypeScript, PHP, Rust, Go).
- Designed to pair with pstack playbooks; guided-coding implements directly, and human-typing mode stays in guided-buddy.

## 2026-12-15 (compact comments)
- Added a compact Comments policy to quality-rules.md: default to no comment; keep only why, warnings/invariants, owned TODOs, and expected public API docs; never narrate code.
- Pointed guided-coding/SKILL.md at the policy and moved the decision-log why into the reply instead of code comments.
- Trimmed narration comments from the asset examples.

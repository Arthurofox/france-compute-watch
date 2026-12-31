# Security Policy

## Security model

France Compute Watch is designed around explicit quarantine and bounded network reads:

- Discovery, administrative, satellite, and monitoring collectors write only to local quarantine
  directories (`data/discovery/`, `data/administrative/`, `data/satellite/`) and refuse overwrite
  collisions.
- Collectors never create or modify canonical projects, sources, or claims automatically.
- Outgoing collector requests enforce HTTPS, explicit host allowlists, timeouts, and response size
  limits (`src/france_compute_watch/safe_http.py`).
- No credentials or API keys are stored in the repository. Optional shadow Jev triage reads
  `TYPESAFE_API_KEY` from the process environment only when invoked without `--prepare-only`.

## Reporting a vulnerability

If you find a security issue (for example, path traversal in snapshot/quarantine handling, SSRF or
host-allowlist bypasses in HTTP collectors, or unsafe SQL/HTML generation in exports and dashboard
builds), please report it privately through GitHub Security Advisories:

https://github.com/Arthurofox/france-compute-watch/security/advisories/new

Include reproduction steps, the affected file or CLI command, and the expected versus actual
behavior. Please avoid opening a public issue for unpatched security vulnerabilities.

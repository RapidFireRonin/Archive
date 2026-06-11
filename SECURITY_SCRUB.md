# Security Scrub

Publication staging was scanned on June 11, 2026.

- Original sensitive-file audit: 101 populated values in excluded environment
  files.
- Gitleaks findings removed from the final staging copy: 326 findings across
  25 files.
- Additional conservative pattern matches removed: 55 matches across 28 files.
- Final Gitleaks 8.30.1 result: zero findings.

No secret values are recorded in this repository or its manifests. Findings are
represented only by paths, rule names, counts, and redacted fingerprints in the
local audit records.

Any old credential that may have been used by these projects should be treated
as exposed and revoked at its provider, even though it is excluded here.

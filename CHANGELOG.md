# Changelog

## v1.0.0 — 2026-05-31
- Synced factor registry to Cascade Evidence Base (CEB) v8.5.12: 303 factors, 253 wired into the cascade graph.
- Added LinkEpistemicBasis [F/E/M] edge syntax.
- Renamed Modality member DIS -> DSP (wire value "M.DIS" preserved) to free bare DIS for factor Social Discrimination.
- Dropped retired factor LAW; reinstated ARC as a live factor (Antimicrobial Resistance Systems).
- Test suite: 264 tests passing.

## Pre-1.0 history (v0.5–v0.9.1)
Earlier development history (213/216-factor registries, CEB v7.9.0–v8.3.1 integration, S&T→STI rename, AIF/ARC legacy-map changes) is retained here for provenance:

```
CREF-Lang Reference Parser v1.0
Synced to CEB v8.5.12 (303 factors, 251 wired). Single canonical registry.

A rule-based deterministic parser for CREF cascade pathway expressions,
implementing the grammar specified as a Parsing Expression Grammar (PEG)
in the CREF-Lang language specification. The parser uses ordered-choice
matching with velocity-marker lookahead for context-sensitive disambiguation
of dual-role operators (× and ⊣).

v0.9.1 NEW features (over v0.9):
  - CEB v8.0.1 integration: 4 new factors (CCR, NHZ, MPR, IMF) → 216 total
  - ARC retired → merged into AMR (confirmed CEB v8.1.0 decision)
  - Factor Name Registry (CREF_FACTOR_NAMES): 216 corrected names per
    Naming Protocol v3.0 descriptor-matching principle
  - Cross-domain factor registry (AMR: HEA primary, STI secondary)
  - Cascade Topology classifier: monad–hexad scale (Bennett/Hodgson)
  - Sub-domain updates: CCR→STI.SPA, IMF→STI.INF, NHZ→ENV.CLI, MPR→ECO.RES

v0.9 features (retained):
  - CRITICAL FIX: AIF removed from LEGACY_CODE_MAP — distinct factor #213
  - 37 sub-domain registry (CREF_SUBDOMAINS) from CEB v7.9.2
  - WHEN/OTHERWISE conditional branching syntax
  - NodeState dataclass with P[0-1] edge probability
  - PROC codes (ProcessAnnotation) for ISO 31000/NIST RMF/Sendai mapping
  - Standard library: 5 canonical pathway templates

v0.8 features (retained):
  - 213-factor registry (212 from CEB v7.9.0 + AIF restored)
  - Legacy backward compatibility: 20+ digit-suffixed codes silently mapped
  - Domain extension registry: register_domain_codes()
  - Comparison operators: pathway severity ranking (>, <, ==, >=, <=)
  - validate_cref_compliance() for taxonomy integrity checking

v0.7 features (retained):
  - Temporal operators (delay, duration, simultaneity, sequence)
  - Cascade weights (ICLV composite scoring)
  - Path mapping utilities (extract_causal_chains, find_hidden_influentials)

v0.6 features (retained):
  - Multi-pathway expressions, named variables, jurisdictional scope,
    negation, improved error messages

v0.5 features (retained):
  - 5 cascade functions, 6-tier confidence, 5-point actor/actant intent,
    5 causal grammar extensions, all legacy notation
```

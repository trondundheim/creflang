# CREF-Lang

A domain-specific language and reference compiler for **cross-domain cascade-risk notation**. CREF-Lang expresses how risk propagates across societal domains — science & technology, governance, economy, society, environment, health — as composable, parseable, machine-checkable pathway expressions.

**Version 1.0.0** — synced to the Cascade Evidence Base (CEB) v8.5.12.

## Canonical status

| Item | Value |
|---|---|
| CREF-Lang version | 1.0.0 |
| CEB version | 8.5.12 |
| Factors | 303 |
| Wired factors | 253 |
| Documented edges | 1,371 |
| Feedback loops | 173 |
| Tests | 264 passing |
| License | MIT (software); CC BY 4.0 (CEB data) |

## What it does

Risk registers, fault trees, bow-tie diagrams, and STPA describe failures within a system. None provides a composable text notation for expressing *cross-domain* cascade pathways and validating them against an evidence base. CREF-Lang fills that gap: a grammar for cascade expressions, a parser that checks them against a canonical 303-factor taxonomy, and a compiler that builds the directed cascade graph and analyses it.

## Install

```bash
python -m pip install -e .
```

Single runtime dependency: NetworkX ≥ 3.0.

## Parse an expression

```python
from creflang.parser import parse_cref_multi

doc = parse_cref_multi("[T]MPR ->(f) LIQ => BAN x FIN")
print([n for pw in doc.pathways for n in pw.nodes])
# ['MPR', 'LIQ', 'BAN', 'FIN']
```

Reads: a monetary-policy/rate shock (`MPR`), acting as a **trigger** `[T]`, propagates **fast** `(f)` to bank illiquidity (`LIQ`), transmits with **strong coupling** `=>` to the banking system (`BAN`), and **amplifies** `x` into financial contagion (`FIN`). Every token is validated against the 303-factor registry; an unknown code fails to parse.

## Compile against the evidence base

```python
from creflang.compiler import load_ceb_edges

edges, unmapped = load_ceb_edges("data/ceb.json")
print(len(edges), "edges loaded;", unmapped, "with unresolved epistemic basis")
# 1371 edges loaded; 2 with unresolved epistemic basis
```

Each edge carries a propagation mechanism and an epistemic basis normalised to **F** (empirical-historical), **E** (established theory / regulatory), or **M** (modelled / projected).

## Open the interactive explorer

Open `cref_shell_v3_11_12.html` in any modern browser. It hydrates from `data/ceb.json` at load time and lets you browse the factor index, inspect documented cascade pathways and historical cases, and read per-edge mechanism and provenance. The explorer is a browsing layer over the same data contract; it is not required for parsing or compilation.

## Run the tests

```bash
python tests/test_creflang.py   # direct runner, prints pass/fail counts
pytest -q                       # standard pytest collection
```

Both report 264 passing tests.

## Grammar

The full grammar is in [`grammar.ebnf`](grammar.ebnf). Key design rule: **factor codes and modalities are namespace-disjoint.** A leading `M.` marks a modality (`M.DIS` = Displacement); an unprefixed code resolves to a factor (`DIS` = Social Discrimination). This separation is enforced lexically.

## Limitations

Version 1.0.0 is a notation and an evidence-checked substrate, not a calibrated predictive model. Of 303 factors, 253 are wired into the cascade graph; the remainder are defined but not yet connected. The 88 factors added in the most recent CEB expansion carry entity-class assignments derived by rule and flagged provisional pending coder review. Two of 1,371 edges carry an epistemic-basis label the normaliser could not resolve and are flagged rather than imputed. See the manuscript for full discussion.

## Repository structure

```
src/creflang/          parser + compiler
tests/                 test suite (264 tests)
data/ceb.json          CEB v8.5.12 evidence base
grammar.ebnf           EBNF grammar specification
examples/              worked cascade expressions
cref_shell_*.html      interactive explorer
.github/workflows/     CI (installs, runs both test runners)
CHANGELOG.md           version history
```

## Citation

See [`CITATION.cff`](CITATION.cff).

## License

MIT (software) — see [`LICENSE`](LICENSE). The Cascade Evidence Base (`data/ceb.json`) is released under CC BY 4.0.

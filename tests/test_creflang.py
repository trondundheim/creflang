"""CREF-Lang v1.0.0 — Full Test Suite (264 tests). Run: `python tests/test_creflang.py` or `pytest`."""
import sys, json
from creflang.parser import (
    LinkEpistemicBasis,
    CREFParser, CREFPathway, CREFDocument, CREFNode, CREFEdge,
    CascadeFunction, ConfidenceTier, FactorType, IntentLevel,
    ValueAtStake, InterventionCost, CouplingStrength, Velocity,
    Jurisdiction, ComparisonOp, PathwayComparison,
    NodeState, EdgeProbability, ConditionalBranch, ProcessCode,
    ProcessAnnotation, SubDomain, CascadeTopology,
    EntityClass, Modality, ModalityVector,
    parse_cref, parse_cref_multi, compare_pathways,
    find_hidden_influentials, extract_causal_chains,
    validate_cref_compliance, instantiate_template, list_templates,
    get_template, set_node_states, set_edge_probabilities,
    get_factor_name, classify_topology, topology_cross_domain_links,
    get_entity_class, get_modality_vector, factors_sharing_modality,
    modality_similarity,
    CREF_FACTOR_CODES, LEGACY_CODE_MAP, CREF_SUBDOMAINS,
    CREF_DIMENSIONS, STANDARD_LIBRARY, CREF_FACTOR_NAMES,
    CREF_ENTITY_CLASSES, CREF_MODALITY_VECTORS,
    CROSS_DOMAIN_FACTORS,
    register_domain_codes, get_domain_codes, list_domains,
    get_subdomain_for_factor, get_subdomains_for_domain, list_subdomains,
    _resolve_legacy_code, _is_valid_code, PROC_DEFAULTS,
)

passed = 0; failed = 0; errors = []

def _check(name, condition, detail=""):
    global passed, failed, errors
    if condition: passed += 1
    else:
        failed += 1; msg = f"FAIL: {name}"
        if detail: msg += f" — {detail}"
        errors.append(msg); print(msg)

# ════════════════════════════════════════════════════════════════
# SECTION 1: Basic parsing (10 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("⊤ CYB → NET → SUP")
_check("basic_3node", len(pw.nodes) == 3); _check("basic_2edge", len(pw.edges) == 2)
_check("basic_valid", pw.is_valid); _check("basic_codes", set(pw.nodes.keys()) == {"CYB","NET","SUP"})
pw = parse_cref("CYB"); _check("single_node", len(pw.nodes) == 1); _check("single_no_edges", len(pw.edges) == 0)
pw = parse_cref("⊤ FIN → BAN")
_check("two_node", len(pw.nodes) == 2); _check("two_edge", len(pw.edges) == 1)
_check("two_edge_source", pw.edges[0].source == "FIN"); _check("two_edge_target", pw.edges[0].target == "BAN")

# ════════════════════════════════════════════════════════════════
# SECTION 2: Cascade functions (6 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("⊤ CYB → × NET → ⊣ SUP → ⊢ TRN → ⊞ ENE")
_check("fn_trigger", pw.nodes["CYB"].function == CascadeFunction.TRIGGER)
_check("fn_amplifier", pw.nodes["NET"].function == CascadeFunction.AMPLIFIER)
_check("fn_dampener", pw.nodes["SUP"].function == CascadeFunction.DAMPENER)
_check("fn_constraint", pw.nodes["TRN"].function == CascadeFunction.CONSTRAINT)
_check("fn_absorber", pw.nodes["ENE"].function == CascadeFunction.ABSORBER)
pw = parse_cref("[T] CYB → NET"); _check("fn_trigger_legacy", pw.nodes["CYB"].function == CascadeFunction.TRIGGER)

# ════════════════════════════════════════════════════════════════
# SECTION 3: Confidence tiers (12 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("Ⓕ CYB → Ⓜ NET → Ⓔ SUP")
_check("conf_factual", pw.nodes["CYB"].confidence == ConfidenceTier.FACTUAL)
_check("conf_modelled", pw.nodes["NET"].confidence == ConfidenceTier.MODELLED)
_check("conf_estimated", pw.nodes["SUP"].confidence == ConfidenceTier.ESTIMATED)
pw = parse_cref("Ⓘ FIN → Ⓢ BAN → Ⓗ DEB")
_check("conf_illustrative", pw.nodes["FIN"].confidence == ConfidenceTier.ILLUSTRATIVE)
_check("conf_speculative", pw.nodes["BAN"].confidence == ConfidenceTier.SPECULATIVE)
_check("conf_hypothetical", pw.nodes["DEB"].confidence == ConfidenceTier.HYPOTHETICAL)
pw = parse_cref("(F) CYB → (Mod) NET → (Est) SUP")
_check("conf_legacy_F", pw.nodes["CYB"].confidence == ConfidenceTier.FACTUAL)
_check("conf_legacy_Mod", pw.nodes["NET"].confidence == ConfidenceTier.MODELLED)
_check("conf_legacy_Est", pw.nodes["SUP"].confidence == ConfidenceTier.ESTIMATED)
pw = parse_cref("(I) FIN → (S) BAN → (H) DEB")
_check("conf_legacy_I", pw.nodes["FIN"].confidence == ConfidenceTier.ILLUSTRATIVE)
_check("conf_legacy_S", pw.nodes["BAN"].confidence == ConfidenceTier.SPECULATIVE)
_check("conf_legacy_H", pw.nodes["DEB"].confidence == ConfidenceTier.HYPOTHETICAL)

# ════════════════════════════════════════════════════════════════
# SECTION 4: Factor types (4 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("◆ CYB → ◇ NET")
_check("type_material", pw.nodes["CYB"].factor_type == FactorType.MATERIAL)
_check("type_epistemic", pw.nodes["NET"].factor_type == FactorType.EPISTEMIC)
pw = parse_cref("(M) CYB → (E) NET")
_check("type_material_legacy", pw.nodes["CYB"].factor_type == FactorType.MATERIAL_LEGACY)
_check("type_epistemic_legacy", pw.nodes["NET"].factor_type == FactorType.EPISTEMIC_LEGACY)

# ════════════════════════════════════════════════════════════════
# SECTION 5: Velocity (3 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("CYB →(f) NET →(s) SUP →(t) TRN")
_check("vel_fast", pw.edges[0].velocity == Velocity.FAST)
_check("vel_slow", pw.edges[1].velocity == Velocity.SLOW)
_check("vel_threshold", pw.edges[2].velocity == Velocity.THRESHOLD)

# ════════════════════════════════════════════════════════════════
# SECTION 6: Coupling strengths (6 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("CYB → NET ⇒ SUP ~> TRN")
_check("coupling_standard", pw.edges[0].strength == CouplingStrength.STANDARD)
_check("coupling_strong", pw.edges[1].strength == CouplingStrength.STRONG)
_check("coupling_weak", pw.edges[2].strength == CouplingStrength.WEAK)
pw = parse_cref("CYB ×(f) NET"); _check("coupling_amplifier", pw.edges[0].strength == CouplingStrength.AMPLIFIER)
_check("coupling_amp_vel", pw.edges[0].velocity == Velocity.FAST)
pw = parse_cref("CYB ⊣(s) NET"); _check("coupling_dampener", pw.edges[0].strength == CouplingStrength.DAMPENER)

# ════════════════════════════════════════════════════════════════
# SECTION 7: Feedback (4 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("CYB → NET → SUP; CYB ⟲ SUP")
_check("feedback_pair", len(pw.feedback_pairs) == 1); _check("feedback_pair_src", pw.feedback_pairs[0] == ("CYB","SUP"))
pw = parse_cref("CYB → NET; CYB ⟺ NET")
_check("bidir_pair", len(pw.feedback_pairs) == 1); _check("bidir_has_bidir", any(e.bidirectional for e in pw.edges))

# ════════════════════════════════════════════════════════════════
# SECTION 8: Actor constellations (5 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("⊤ CYB {StateA⟨D⟩} → NET")
_check("actor_present", pw.nodes["CYB"].actor_constellation is not None)
_check("actor_name", pw.nodes["CYB"].actor_constellation[0][0] == "StateA")
_check("actor_intent", pw.nodes["CYB"].actor_constellation[0][1] == IntentLevel.DELIBERATE)
pw = parse_cref("CYB {ActorX⟨I⟩, ActorY⟨N⟩} → NET")
_check("multi_actor", len(pw.nodes["CYB"].actor_constellation) == 2)
_check("actor_instrumental", pw.nodes["CYB"].actor_constellation[0][1] == IntentLevel.INSTRUMENTAL)

# ════════════════════════════════════════════════════════════════
# SECTION 9: Coordination (2 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("CYB ‡[WHO, NATO] → NET")
_check("coordination", pw.nodes["CYB"].coordination is not None)
_check("coordination_actors", set(pw.nodes["CYB"].coordination) == {"WHO","NATO"})

# ════════════════════════════════════════════════════════════════
# SECTION 10: Jurisdiction (4 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("CYB @[EU] → NET @[US]")
_check("juris_eu", pw.nodes["CYB"].jurisdiction == Jurisdiction.EU)
_check("juris_us", pw.nodes["NET"].jurisdiction == Jurisdiction.US)
pw = parse_cref("WAR @[NATO] → GEC @[Global]")
_check("juris_nato", pw.nodes["WAR"].jurisdiction == Jurisdiction.NATO)
_check("juris_global", pw.nodes["GEC"].jurisdiction == Jurisdiction.GLOBAL)

# ════════════════════════════════════════════════════════════════
# SECTION 11: Negation (1 test)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("CYB → ¬NET"); _check("negation", pw.nodes["NET"].negated is True)

# ════════════════════════════════════════════════════════════════
# SECTION 12: Value & Cost (6 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("◼ CYB → ◻ NET → ◼◻ SUP")
_check("val_tangible", pw.nodes["CYB"].value == ValueAtStake.TANGIBLE)
_check("val_intangible", pw.nodes["NET"].value == ValueAtStake.INTANGIBLE)
_check("val_dual", pw.nodes["SUP"].value == ValueAtStake.DUAL)
pw = parse_cref("₁ CYB → ₂ NET → ₃ SUP")
_check("cost_low", pw.nodes["CYB"].cost == InterventionCost.LOW)
_check("cost_medium", pw.nodes["NET"].cost == InterventionCost.MEDIUM)
_check("cost_high", pw.nodes["SUP"].cost == InterventionCost.HIGH)

# ════════════════════════════════════════════════════════════════
# SECTION 13: Mediated amp / threshold (4 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("CYB →(DAT+) NET"); _check("mediator", pw.edges[0].mediator == "DAT")
pw = parse_cref("CYB →(t > 0.8) NET")
_check("threshold_param", pw.edges[0].threshold_param is not None)
_check("threshold_val", "0.8" in pw.edges[0].threshold_param)
# Dampening-induced
pw = parse_cref("CYB → NET → [REG -]")
_check("dampening_target", "REG" in pw.nodes)

# ════════════════════════════════════════════════════════════════
# SECTION 14: Conditional edges (1 test)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("CYB → NET | REG"); _check("conditional", any(e.condition == "REG" for e in pw.edges))

# ════════════════════════════════════════════════════════════════
# SECTION 15: Multi-pathway / variables (5 tests)
# ════════════════════════════════════════════════════════════════
doc = parse_cref_multi("$p1 = ⊤ CYB → NET; $p2 = ⊤ FIN → BAN")
_check("multi_2pathways", len(doc.pathways) == 2); _check("multi_var_p1", "p1" in doc.variables)
_check("multi_var_p2", "p2" in doc.variables); _check("multi_p1_name", doc.variables["p1"].name == "p1")
doc = parse_cref_multi("$base = CYB → NET; $extended = $base → SUP")
_check("var_expansion", "SUP" in doc.variables["extended"].nodes)

# ════════════════════════════════════════════════════════════════
# SECTION 16: Comparison operators (3 tests)
# ════════════════════════════════════════════════════════════════
doc = parse_cref_multi("$p1 = ⊤ CYB → NET → SUP → TRN; $p2 = ⊤ FIN → BAN; $p1 > $p2")
_check("cmp_parsed", len(doc.comparisons) == 1)
_check("cmp_result_true", doc.comparisons[0].result is True)
doc = parse_cref_multi("$p1 = CYB → NET; $p2 = CYB → NET; $p1 == $p2")
_check("cmp_equal", doc.comparisons[0].result is True)

# ════════════════════════════════════════════════════════════════
# SECTION 17: Temporal operators (6 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("CYB →(d: 3d) NET")
_check("temporal_delay", pw.edges[0].temporal is not None); _check("temporal_delay_val", pw.edges[0].temporal.delay == "3d")
pw = parse_cref("CYB →(dur: 2w) NET")
_check("temporal_duration", pw.edges[0].temporal is not None); _check("temporal_dur_val", pw.edges[0].temporal.duration == "2w")
pw = parse_cref("CYB →(||) NET")
_check("temporal_simul", pw.edges[0].temporal is not None); _check("temporal_simul_val", pw.edges[0].temporal.simultaneous is True)

# ════════════════════════════════════════════════════════════════
# SECTION 18: Cascade weights (5 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("CYB W[I:0.9, C:0.8, L:0.7, V:0.6] → NET")
_check("weight_full", pw.nodes["CYB"].weight is not None)
_check("weight_impact", pw.nodes["CYB"].weight.impact == 0.9)
_check("weight_composite", pw.nodes["CYB"].weight.composite is not None)
pw = parse_cref("CYB W[7.5] → NET")
_check("weight_short", pw.nodes["CYB"].weight is not None)
_check("weight_short_composite", pw.nodes["CYB"].weight.composite == 7.5)

# ════════════════════════════════════════════════════════════════
# SECTION 19: Legacy codes (8 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("⊤ INE2 → SEC2 → INS2", strict=False)
_check("legacy_INE2", "EWC" in pw.nodes)
_check("legacy_SEC2", "SCD" in pw.nodes)
_check("legacy_ISC", "ISC" in pw.nodes)
_check("legacy_warnings", len(pw.warnings) > 0)
resolved, warn = _resolve_legacy_code("COL2"); _check("resolve_COL2", resolved == "CAF")
resolved, warn = _resolve_legacy_code("CYB"); _check("resolve_current", resolved == "CYB"); _check("resolve_current_no_warn", warn is None)
resolved, warn = _resolve_legacy_code("ENV"); _check("resolve_removed", warn is not None and "removed" in warn.lower())

# ════════════════════════════════════════════════════════════════
# SECTION 20: Domain extension registry (4 tests)
# ════════════════════════════════════════════════════════════════
register_domain_codes("FINSERV", {"CDS": "Credit Default Swaps", "CLO": "Collateralized Loans"}, domain_name="Financial Services")
_check("ext_registered", "CDS" in get_domain_codes("FINSERV"))
_check("ext_valid", _is_valid_code("CDS")); _check("ext_listed", "FINSERV" in list_domains())
try: register_domain_codes("OTHER", {"CYB": "Collision"}); _check("ext_collision_caught", False)
except ValueError: _check("ext_collision_caught", True)

# ════════════════════════════════════════════════════════════════
# SECTION 21: Compliance validation (3 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("⊤ CYB → NET → SUP")
report = validate_cref_compliance(pathways=[pw])
_check("compliance_valid", report["compliant"]); _check("compliance_core", len(report["core_codes_used"]) == 3)
_check("compliance_subdomain", len(report["subdomain_coverage"]) > 0)

# ════════════════════════════════════════════════════════════════
# SECTION 22: Sub-domains (12 tests)
# ════════════════════════════════════════════════════════════════
_check("subdomain_count", len(CREF_SUBDOMAINS) == 37)
_check("subdomain_ai_exists", "STI.AI" in CREF_SUBDOMAINS)
_check("subdomain_ai_factors", "AIF" in CREF_SUBDOMAINS["STI.AI"].factors)
_check("subdomain_ai_llm", "LLM" in CREF_SUBDOMAINS["STI.AI"].factors)
_check("subdomain_fin_exists", "ECO.FIN" in CREF_SUBDOMAINS)
_check("subdomain_fin_grade", CREF_SUBDOMAINS["ECO.FIN"].grade == "A")
_check("subdomain_cli_merged", "ENV.CLI" in CREF_SUBDOMAINS)
_check("subdomain_no_arc", "ENV.ARC" not in CREF_SUBDOMAINS)
sd = get_subdomain_for_factor("CYB"); _check("subdomain_lookup", sd == "STI.CYB")
sd = get_subdomain_for_factor("AIF"); _check("subdomain_aif_lookup", sd == "STI.AI")
sds = get_subdomains_for_domain("ECO"); _check("subdomain_eco_count", len(sds) >= 5)
all_sds = list_subdomains(); _check("subdomain_list_all", len(all_sds) == 37)

# ════════════════════════════════════════════════════════════════
# SECTION 23: NodeState / EdgeProbability (11 tests)
# ════════════════════════════════════════════════════════════════
ns = NodeState(activation=0.8, probability=0.9, severity=0.7, resilience=0.3)
_check("nodestate_create", ns.activation == 0.8); _check("nodestate_dict", "activation" in ns.to_dict())
try: NodeState(activation=1.5); _check("nodestate_bounds", False)
except ValueError: _check("nodestate_bounds", True)
ep = EdgeProbability(probability=0.85)
_check("edgeprob_create", ep.probability == 0.85); _check("edgeprob_dict", ep.to_dict()["probability"] == 0.85)
try: EdgeProbability(probability=1.5); _check("edgeprob_bounds", False)
except ValueError: _check("edgeprob_bounds", True)
pw = parse_cref("⊤ CYB → NET → SUP")
set_node_states(pw, {"CYB": {"activation": 0.9, "probability": 0.8, "severity": 0.7, "resilience": 0.2}, "NET": {"activation": 0.5, "probability": 0.6}})
_check("set_states_cyb", pw.nodes["CYB"].state.activation == 0.9)
_check("set_states_net", pw.nodes["NET"].state.probability == 0.6)
set_edge_probabilities(pw, {("CYB","NET"): 0.85, ("NET","SUP"): 0.6})
_check("set_edgeprob_1", pw.edges[0].edge_probability.probability == 0.85)
_check("set_edgeprob_2", pw.edges[1].edge_probability.probability == 0.6)

# ════════════════════════════════════════════════════════════════
# SECTION 24: WHEN/OTHERWISE (5 tests)
# ════════════════════════════════════════════════════════════════
doc = parse_cref_multi("WHEN CYB:\n  CYB → NET → SUP\nOTHERWISE:\n  FIN → BAN;")
_check("when_parsed", len(doc.conditionals) >= 1)
if doc.conditionals:
    _check("when_condition", doc.conditionals[0].condition == "CYB")
    _check("when_type", doc.conditionals[0].condition_type == "factor")
    _check("when_has_otherwise", doc.conditionals[0].otherwise_pathway is not None)
    _check("when_parsed_when", doc.conditionals[0].parsed_when is not None)

# ════════════════════════════════════════════════════════════════
# SECTION 25: PROC codes (4 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("PROC.ANA ⊤ CYB → NET")
_check("proc_parsed", pw.process_phase is not None)
if pw.process_phase:
    _check("proc_code", pw.process_phase.code == ProcessCode.ANA)
    _check("proc_iso", pw.process_phase.iso31000_section == "Sec.6.4.3")
    _check("proc_sendai", pw.process_phase.sendai_priority == 2)
_check("proc_defaults", len(PROC_DEFAULTS) == 6)

# ════════════════════════════════════════════════════════════════
# SECTION 26: Standard library (11 tests)
# ════════════════════════════════════════════════════════════════
templates = list_templates()
_check("stdlib_count", len(templates) == 5); _check("stdlib_svb", "svb_collapse" in templates)
_check("stdlib_notpetya", "notpetya" in templates); _check("stdlib_covid", "covid_pandemic" in templates)
svb = instantiate_template("svb_collapse")
_check("stdlib_svb_valid", svb is not None and svb.is_valid)
_check("stdlib_svb_nodes", len(svb.nodes) >= 5 if svb else False)
notpetya = instantiate_template("notpetya")
_check("stdlib_notpetya_valid", notpetya is not None and notpetya.is_valid)
covid = get_template("covid_pandemic")
_check("stdlib_covid_desc", "COVID" in covid["description"] if covid else False)
_check("stdlib_covid_year", covid["historical_year"] == 2020 if covid else False)
ukraine = instantiate_template("ukraine_energy")
_check("stdlib_ukraine_valid", ukraine is not None and ukraine.is_valid)
if ukraine: _check("stdlib_ukraine_juris", any(n.jurisdiction == Jurisdiction.EU for n in ukraine.nodes.values()))

# ════════════════════════════════════════════════════════════════
# SECTION 27: AIF fix (7 tests)
# ════════════════════════════════════════════════════════════════
_check("aif_in_codes", "AIF" in CREF_FACTOR_CODES)
_check("aif_not_legacy", "AIF" not in LEGACY_CODE_MAP)
pw = parse_cref("⊤ AIF → LLM → CYB")
_check("aif_parsed_distinct", "AIF" in pw.nodes and "LLM" in pw.nodes)
_check("aif_not_remapped", pw.nodes.get("AIF") is not None)
sd = get_subdomain_for_factor("AIF"); _check("aif_subdomain", sd == "STI.AI")
sd_llm = get_subdomain_for_factor("LLM"); _check("llm_subdomain", sd_llm == "STI.AI")
pw = parse_cref("⊤ AIF → NET")
_check("aif_no_legacy_warn", not any("legacy" in w.lower() and "AIF" in w for w in pw.warnings))

# ════════════════════════════════════════════════════════════════
# SECTION 28: Path analysis (5 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("⊤ CYB →(DAT+) NET → SUP | REG")
hidden = find_hidden_influentials(pw); _check("hidden_has_dat", "DAT" in hidden or "REG" in hidden)
pw = parse_cref("⊤ CYB → NET → SUP → TRN")
chains = extract_causal_chains(pw); _check("chain_extracted", len(chains) >= 1)
_check("chain_length", len(chains[0]) == 4 if chains else False)
pw1 = parse_cref("⊤ CYB → NET → SUP → TRN → ENE")
pw2 = parse_cref("⊤ FIN → BAN")
cmp = compare_pathways(pw1, pw2, ">"); _check("compare_gt", cmp.result is True)
_check("compare_method", cmp.method == "structural")

# ════════════════════════════════════════════════════════════════
# SECTION 29: Error handling (6 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("⊤ XYZ → NET", strict=True); _check("error_unknown_code", len(pw.errors) > 0)
pw = parse_cref("CYB → NET", strict=True); _check("warning_no_trigger", any("Trigger" in w for w in pw.warnings))
pw = parse_cref("⊤ CYB ⇒(s) NET", strict=True)
_check("warning_strong_slow", any("Strong coupling" in w or "verify intentional" in w.lower() for w in pw.warnings))
pw = parse_cref(""); _check("empty_expr", len(pw.nodes) == 0)
doc = parse_cref_multi("$p1 = ⊤ CYB → NET; $p2 = ⊤ FIN → BAN; $p1 > $p2")
j = doc.to_json(); _check("json_serializable", json.loads(j) is not None)
pw = parse_cref("⊤ CYB → NET → SUP"); s = pw.summary(); _check("summary_nonempty", len(s) > 0)

# ════════════════════════════════════════════════════════════════
# SECTION 30: Combined annotations (8 tests)
# ════════════════════════════════════════════════════════════════
pw = parse_cref("⊤ Ⓕ ◆ ◼ ₁ CYB → ⇒(f) Ⓜ ◇ ◻ ₂ NET")
_check("combined_trigger", pw.nodes["CYB"].function == CascadeFunction.TRIGGER)
_check("combined_factual", pw.nodes["CYB"].confidence == ConfidenceTier.FACTUAL)
_check("combined_material", pw.nodes["CYB"].factor_type == FactorType.MATERIAL)
_check("combined_tangible", pw.nodes["CYB"].value == ValueAtStake.TANGIBLE)
_check("combined_low_cost", pw.nodes["CYB"].cost == InterventionCost.LOW)
_check("combined_net_mod", pw.nodes["NET"].confidence == ConfidenceTier.MODELLED)
pw = parse_cref("⊤ CYB → NET → SUP → TRN → ENE → FIN → BAN → DEB → REC → POV")
_check("long_pathway", len(pw.nodes) == 10); _check("long_edges", len(pw.edges) == 9)

# ════════════════════════════════════════════════════════════════
# SECTION 31: CEB v8.0.1 new factors (12 tests)
# ════════════════════════════════════════════════════════════════
_check("new_CCR", "CCR" in CREF_FACTOR_CODES); _check("new_NHZ", "NHZ" in CREF_FACTOR_CODES)
_check("new_MPR", "MPR" in CREF_FACTOR_CODES); _check("new_IMF", "IMF" in CREF_FACTOR_CODES)
pw = parse_cref("⊤ CCR → CLI → TIP"); _check("new_CCR_parses", pw.is_valid)
pw = parse_cref("⊤ NHZ → FLO → URF"); _check("new_NHZ_parses", pw.is_valid)
pw = parse_cref("⊤ MPR → SUP → ENE"); _check("new_MPR_parses", pw.is_valid)
pw = parse_cref("⊤ IMF → GRD → CYB"); _check("new_IMF_parses", pw.is_valid)
_check("new_CCR_subdomain", get_subdomain_for_factor("CCR") == "STI.SPA")
_check("new_IMF_subdomain", get_subdomain_for_factor("IMF") == "STI.INF")
_check("new_NHZ_subdomain", get_subdomain_for_factor("NHZ") == "ENV.CLI")
_check("new_MPR_subdomain", get_subdomain_for_factor("MPR") == "ECO.RES")

# ════════════════════════════════════════════════════════════════
# SECTION 32: ARC retirement (8 tests)
# ════════════════════════════════════════════════════════════════
_check("arc_live_v1", "ARC" in CREF_FACTOR_CODES and get_factor_name("ARC") == "Antimicrobial Resistance Systems")
_check("arc_not_in_legacy_v1", "ARC" not in LEGACY_CODE_MAP)
_check("arc_self_resolves_v1", LEGACY_CODE_MAP.get("ARC") is None)
pw = parse_cref("⊤ ARC → PAN", strict=False)
_check("arc_parses_as_self", "ARC" in pw.nodes)
_check("arc_no_legacy_warning", not any("ARC" in w and "AMR" in w for w in pw.warnings))
_check("amr_valid", "AMR" in CREF_FACTOR_CODES)
_check("amr_subdomain", get_subdomain_for_factor("AMR") == "HEA.AMR")
_check("amr_cross_domain", "AMR" in CROSS_DOMAIN_FACTORS)

# ════════════════════════════════════════════════════════════════
# SECTION 33: Factor Name Registry (14 tests)
# ════════════════════════════════════════════════════════════════
_check("name_registry_count", len(CREF_FACTOR_NAMES) == 303)
_check("name_aif", get_factor_name("AIF") == "AI Systems")
_check("name_bio", get_factor_name("BIO") == "Biodiversity")
_check("name_scd", get_factor_name("SCD") == "Semiconductor")
_check("name_ndp", get_factor_name("NDP") == "Nuclear Doctrine")
_check("name_rul", get_factor_name("RUL") == "Rule of Law")
_check("name_pan", get_factor_name("PAN") == "Pandemic Event")
_check("name_war", get_factor_name("WAR") == "Warfare Escalation")
_check("name_gec", get_factor_name("GEC") == "Geopolitical Conflict")
_check("name_mis", get_factor_name("MIS") == "Manufactured")
_check("name_dro", get_factor_name("DRO") == "Drought Systems")
_check("name_ccr", get_factor_name("CCR") == "Carbon Capture & Removal")
_check("name_nhz", get_factor_name("NHZ") == "Natural Hazard Triggers")
_check("name_imf", get_factor_name("IMF") == "Built Infrastructure Maintenance")

# ════════════════════════════════════════════════════════════════
# SECTION 34: Topology (4 tests)
# ════════════════════════════════════════════════════════════════
_check("dim_count_total", sum(d["count"] for d in CREF_DIMENSIONS.values()) == 216)
_check("factor_code_count", len(CREF_FACTOR_CODES) == 303)
pw = parse_cref("⊤ CYB → NET → FIN → BAN → PAN → HEA")
topo = classify_topology(pw); _check("topo_multi_domain", topo.value >= 3)
_check("topo_cross_links", topology_cross_domain_links(CascadeTopology.HEXAD) == 15)

# ════════════════════════════════════════════════════════════════
# ║  v0.9.2 NEW TESTS (30 tests)  ║
# ════════════════════════════════════════════════════════════════

# ════════════════════════════════════════════════════════════════
# SECTION 35: EntityClass enum (6 tests)
# ════════════════════════════════════════════════════════════════
_check("ec_enum_system", EntityClass.SYSTEM.value == "system")
_check("ec_enum_phenomenon", EntityClass.PHENOMENON.value == "phenomenon")
_check("ec_enum_domain", EntityClass.DOMAIN.value == "domain")
_check("ec_enum_infrastructure", EntityClass.INFRASTRUCTURE.value == "infrastructure")
_check("ec_enum_order", EntityClass.ORDER.value == "order")
_check("ec_enum_technology", EntityClass.TECHNOLOGY.value == "technology")

# ════════════════════════════════════════════════════════════════
# SECTION 36: CREF_ENTITY_CLASSES registry (6 tests)
# ════════════════════════════════════════════════════════════════
# Count per class
ec_counts = {}
for c, ec in CREF_ENTITY_CLASSES.items():
    ec_counts[ec] = ec_counts.get(ec, 0) + 1
_check("ec_registry_size", len(CREF_ENTITY_CLASSES) == 303, f"Got {len(CREF_ENTITY_CLASSES)}")
_check("ec_coverage_check", len(CREF_FACTOR_CODES) - len(CREF_ENTITY_CLASSES) == 0, 
     f"Unassigned: {[c for c in CREF_FACTOR_CODES if c not in CREF_ENTITY_CLASSES]}")
# Spot checks
_check("ec_fin_system", CREF_ENTITY_CLASSES.get("FIN") == EntityClass.SYSTEM)
_check("ec_pan_phenomenon", CREF_ENTITY_CLASSES.get("PAN") == EntityClass.PHENOMENON)
_check("ec_cyb_infrastructure", CREF_ENTITY_CLASSES.get("CYB") == EntityClass.INFRASTRUCTURE)
_check("ec_nuc_technology", CREF_ENTITY_CLASSES.get("NUC") == EntityClass.TECHNOLOGY)

# ════════════════════════════════════════════════════════════════
# SECTION 37: get_entity_class() (4 tests)
# ════════════════════════════════════════════════════════════════
_check("get_ec_rul", get_entity_class("RUL") == EntityClass.ORDER)
_check("get_ec_gec", get_entity_class("GEC") == EntityClass.DOMAIN)
_check("get_ec_llm", get_entity_class("LLM") == EntityClass.TECHNOLOGY)
_check("get_ec_missing", get_entity_class("XXXX") is None)

# ════════════════════════════════════════════════════════════════
# SECTION 38: Modality enum (3 tests)
# ════════════════════════════════════════════════════════════════
_check("mod_enum_count", len(Modality) == 8)
_check("mod_brk_value", Modality.BRK.value == "M.BRK")
_check("mod_all_values", set(m.value for m in Modality) == {"M.BRK","M.DEG","M.FRG","M.OVR","M.ESC","M.SPR","M.DIS","M.CMP"})

# ════════════════════════════════════════════════════════════════
# SECTION 39: ModalityVector dataclass (3 tests)
# ════════════════════════════════════════════════════════════════
mv = CREF_MODALITY_VECTORS["FIN"]
_check("mv_codes", mv.codes() == ["M.SPR","M.BRK","M.OVR","M.ESC"])
_check("mv_primary", mv.primary_code() == "M.SPR")
_check("mv_to_dict", mv.to_dict() == {"modalities": ["M.SPR","M.BRK","M.OVR","M.ESC"], "primary": "M.SPR", "entity_class": "system"})

# ════════════════════════════════════════════════════════════════
# SECTION 40: Modality vectors registry (2 tests)
# ════════════════════════════════════════════════════════════════
_check("mv_registry_count", len(CREF_MODALITY_VECTORS) == 30)
_check("mv_all_valid_codes", all(c in CREF_FACTOR_CODES for c in CREF_MODALITY_VECTORS))

# ════════════════════════════════════════════════════════════════
# SECTION 41: get_modality_vector() (2 tests)
# ════════════════════════════════════════════════════════════════
_check("get_mv_fin", get_modality_vector("FIN") is not None)
_check("get_mv_missing", get_modality_vector("XXXX") is None)

# ════════════════════════════════════════════════════════════════
# SECTION 42: factors_sharing_modality() (2 tests)
# ════════════════════════════════════════════════════════════════
brk_factors = factors_sharing_modality("M.BRK")
_check("fsm_brk_has_cyb", "CYB" in brk_factors)
_check("fsm_brk_count", len(brk_factors) >= 5, f"Got {len(brk_factors)}: {brk_factors}")

# ════════════════════════════════════════════════════════════════
# SECTION 43: modality_similarity() Jaccard (5 tests)
# ════════════════════════════════════════════════════════════════
_check("ms_identical", modality_similarity("FIN", "FIN") == 1.0)
_check("ms_fin_ban", 0.5 <= modality_similarity("FIN", "BAN") <= 1.0)
_check("ms_missing_a", modality_similarity("XXXX", "FIN") == 0.0)
_check("ms_missing_b", modality_similarity("FIN", "XXXX") == 0.0)
# FIN=[SPR,BRK,OVR,ESC] vs CLI=[ESC,DEG,CMP]: intersection={ESC}, union=6 → 1/6≈0.167
sim_fin_cli = modality_similarity("FIN", "CLI")
_check("ms_fin_cli_low", sim_fin_cli < 0.5, f"Got {sim_fin_cli}")

# ════════════════════════════════════════════════════════════════
# SECTION 44: Junction syntax — bifurcation {A,B} (2 tests)
# ════════════════════════════════════════════════════════════════
doc = parse_cref_multi("CYB → {NET, SUP}")
all_nodes = set()
for pw in doc.pathways:
    all_nodes.update(pw.nodes.keys())
_check("junction_bifurc_net", "NET" in all_nodes)
_check("junction_bifurc_sup", "SUP" in all_nodes)

# ════════════════════════════════════════════════════════════════
# SECTION 45: Junction syntax — confluence {A,B} → C (2 tests)
# ════════════════════════════════════════════════════════════════
doc = parse_cref_multi("{CYB, NET} → SUP")
all_edges = []
for pw in doc.pathways:
    all_edges.extend((e.source, e.target) for e in pw.edges)
_check("junction_conflux_cyb", ("CYB","SUP") in all_edges)
_check("junction_conflux_net", ("NET","SUP") in all_edges)

# ════════════════════════════════════════════════════════════════
# SECTION 46: Junction syntax — AND-confluence {A & B} → C (2 tests)
# ════════════════════════════════════════════════════════════════
doc = parse_cref_multi("{CYB & NET} → SUP")
all_edges2 = []
for pw in doc.pathways:
    all_edges2.extend((e.source, e.target) for e in pw.edges)
_check("junction_and_cyb", ("CYB","SUP") in all_edges2)
_check("junction_and_net", ("NET","SUP") in all_edges2)

# ════════════════════════════════════════════════════════════════
# SECTION 47: Junction syntax — explicit OR {A | B} (1 test)
# ════════════════════════════════════════════════════════════════
doc = parse_cref_multi("{CYB | NET} → SUP")
all_edges3 = []
for pw in doc.pathways:
    all_edges3.extend((e.source, e.target) for e in pw.edges)
_check("junction_or_expands", ("CYB","SUP") in all_edges3 or ("NET","SUP") in all_edges3)

# ════════════════════════════════════════════════════════════════
# SECTION 48: S&T → STI domain rename (5 tests)
# ════════════════════════════════════════════════════════════════
_check("sti_dimension_exists", "STI" in CREF_DIMENSIONS)
_check("sti_dimension_name", CREF_DIMENSIONS["STI"]["name"] == "Science, Technology & Innovation")
_check("sti_no_legacy", "S&T" not in CREF_DIMENSIONS)
_check("sti_subdomain_prefix", all(sd.startswith("STI.") for sd in CREF_SUBDOMAINS if CREF_SUBDOMAINS[sd].parent_domain == "STI"))
_check("sti_cross_domain_amr", CROSS_DOMAIN_FACTORS["AMR"]["secondary"] == "STI")

# ════════════════════════════════════════════════════════════════
# SECTION 49: CRD entity class fix (2 tests)
# ════════════════════════════════════════════════════════════════
_check("crd_entity_class", get_entity_class("CRD") == EntityClass.SYSTEM)
_check("ec_full_coverage", len(CREF_ENTITY_CLASSES) == len(CREF_FACTOR_CODES),
     f"Entity classes: {len(CREF_ENTITY_CLASSES)}, Factor codes: {len(CREF_FACTOR_CODES)}")

# ════════════════════════════════════════════════════════════════

# ════════════════════════════════════════════════════════════════
# SECTION 48: v1.0 CEB v8.5.12 sync (5 tests)
# ════════════════════════════════════════════════════════════════
_check("v1_factor_count_303", len(CREF_FACTOR_CODES) == 303)
_check("v1_dis_is_factor", "DIS" in CREF_FACTOR_CODES and get_factor_name("DIS") == "Social Discrimination")
_check("v1_law_dropped", "LAW" not in CREF_FACTOR_CODES)
_check("v1_modality_dsp", Modality.DSP.value == "M.DIS")
_check("v1_no_old_modality_dis", not hasattr(Modality, "DIS"))

# ════════════════════════════════════════════════════════════════
# SECTION 49: LinkEpistemicBasis [F/E/M] (3 tests)
# ════════════════════════════════════════════════════════════════
_check("leb_f", LinkEpistemicBasis.F.value == "F")
_check("leb_e", LinkEpistemicBasis.E.value == "E")
_check("leb_m", LinkEpistemicBasis.M.value == "M")

# RESULTS
# ════════════════════════════════════════════════════════════════
print(f"\n{'='*60}")
print(f"CREF-Lang v0.9.2 Test Suite Results")
print(f"{'='*60}")
print(f"  Passed: {passed}")
print(f"  Failed: {failed}")
print(f"  Total:  {passed + failed}")
if errors:
    print(f"\nFailures:")
    for e in errors: print(f"  {e}")
print(f"{'='*60}")
# pytest-visible test: lets `pytest` collect and assert without sys.exit at import
def test_all_pass():
    assert failed == 0, f"{failed} CREF-Lang tests failed"

if __name__ == "__main__":
    sys.exit(0 if failed == 0 else 1)

"""
CREF-Lang Compiler v1.2 — synced to CEB v8.5.12 (1,371 edges, [F/E/M] normalised, 8 mechanism codes).
CREF-Lang Reference Implementation v1.1

NetworkX compiler + network analysis + Monte Carlo simulation engine
for the CREF-Lang domain-specific language.

v1.1 changes (March 2026):
  - Domain rename: S&T → STI (Science, Technology & Innovation)
  - CRD entity class fix (SYSTEM) — consumed from parser v0.9.2
  - CEB Hardening Brief Q1-Q6 function stubs ready for CEM Tier/CCS/Causality data
  - All HISTORICAL_CASES domain references updated

Components:
  1. CREFCompiler    — translates CREFPathway objects into NetworkX DiGraphs
  2. CREFAnalyser    — degree/betweenness centrality, PageRank, SCC, convergence targets
  3. CREFSimulator   — Monte Carlo stochastic cascade propagation
  4. CREFReport      — structured analysis output

Requires: cref_lang_parser_v09.py (v0.9.2) and networkx

Usage:
    from cref_lang_compiler import CREFCompiler, CREFAnalyser, CREFSimulator
    from creflang.parser import parse_cref, parse_cref_multi

    compiler = CREFCompiler()
    compiler.compile(parse_cref("⊤ CYB → NET → SUP"))
    analyser = CREFAnalyser(compiler.graph)
    report = analyser.full_report()
"""

import json
import math
import random
from collections import defaultdict, Counter
from dataclasses import dataclass, field
from typing import Optional, List, Tuple, Dict, Set, Any

import networkx as nx

from creflang.parser import (
    CREFPathway, CREFDocument, CREFNode, CREFEdge,
    CascadeFunction, CouplingStrength, Velocity, ConfidenceTier,
    NodeState, EdgeProbability, CascadeTopology, EntityClass, Modality,
    parse_cref, parse_cref_multi, instantiate_template,
    get_factor_name, get_subdomain_for_factor, classify_topology,
    topology_cross_domain_links, compare_pathways,
    get_entity_class, get_modality_vector, factors_sharing_modality,
    modality_similarity,
    CREF_FACTOR_NAMES, CREF_DIMENSIONS, CREF_SUBDOMAINS,
    CREF_ENTITY_CLASSES, CREF_MODALITY_VECTORS,
    STANDARD_LIBRARY,
    find_hidden_influentials, extract_causal_chains,
)


# ============================================================
# 1. CREFCompiler — pathway-to-graph translation
# ============================================================

class CREFCompiler:
    """Translates parsed CREFPathway objects into a shared NetworkX DiGraph.

    Compilation is additive: each pathway adds nodes and edges to a shared
    graph, with edge weights incrementing when duplicate edges are encountered.
    Node attributes include cascade function, epistemic tier, domain, and
    pathway count. Edge attributes include coupling strength, propagation
    speed, and weight.
    """

    def __init__(self):
        self.graph: nx.DiGraph = nx.DiGraph()
        self.pathways: List[CREFPathway] = []
        self._pathway_names: List[str] = []

    def compile(self, pathway: CREFPathway, name: Optional[str] = None) -> nx.DiGraph:
        """Compile a single pathway into the shared graph."""
        pw_name = name or pathway.name or f"pathway_{len(self.pathways)}"
        self.pathways.append(pathway)
        self._pathway_names.append(pw_name)

        # Add nodes
        for code, node in pathway.nodes.items():
            if self.graph.has_node(code):
                self.graph.nodes[code]["pathway_count"] += 1
                self.graph.nodes[code]["pathways"].append(pw_name)
                for attr in ("function", "confidence", "factor_type",
                             "jurisdiction", "subdomain"):
                    if (self.graph.nodes[code].get(attr) is None
                            and node.properties.get(attr) is not None):
                        self.graph.nodes[code][attr] = node.properties.get(attr)
            else:
                attrs = {
                    "factor_code": code,
                    "factor_name": get_factor_name(code) or code,
                    "function": node.properties.get("function"),
                    "function_symbol": node.properties.get("function_symbol"),
                    "confidence": node.properties.get("confidence"),
                    "factor_type": node.properties.get("tier"),
                    "subdomain": get_subdomain_for_factor(code),
                    "domain": self._get_domain(code),
                    "entity_class": get_entity_class(code).value if get_entity_class(code) else None,
                    "negated": node.negated,
                    "pathway_count": 1,
                    "pathways": [pw_name],
                }
                if node.weight:
                    attrs["weight"] = node.weight.to_dict()
                if node.state:
                    attrs["state"] = node.state.to_dict()
                self.graph.add_node(code, **attrs)

        # Add edges
        for edge in pathway.edges:
            src, tgt = edge.source, edge.target
            if self.graph.has_edge(src, tgt):
                self.graph[src][tgt]["weight"] += 1
                self.graph[src][tgt]["pathways"].append(pw_name)
            else:
                attrs = {
                    "strength": edge.strength.name,
                    "strength_symbol": edge.strength.value,
                    "velocity": edge.velocity.name if edge.velocity else None,
                    "feedback": edge.feedback,
                    "bidirectional": edge.bidirectional,
                    "weight": 1,
                    "pathways": [pw_name],
                }
                if edge.mediator:
                    attrs["mediator"] = edge.mediator
                if edge.condition:
                    attrs["condition"] = edge.condition
                if edge.temporal:
                    attrs["temporal"] = edge.temporal.to_dict()
                if edge.edge_probability:
                    attrs["transmission_probability"] = edge.edge_probability.probability
                else:
                    attrs["transmission_probability"] = self._default_transmission(edge)
                self.graph.add_edge(src, tgt, **attrs)

        return self.graph

    def compile_document(self, doc: CREFDocument) -> nx.DiGraph:
        """Compile all pathways in a CREFDocument."""
        for pw in doc.pathways:
            self.compile(pw)
        return self.graph

    def compile_template(self, template_name: str) -> nx.DiGraph:
        """Compile a standard library template by name."""
        pw = instantiate_template(template_name)
        if pw:
            self.compile(pw, name=template_name)
        return self.graph

    def compile_all_templates(self) -> nx.DiGraph:
        """Compile all 5 standard library templates."""
        for name in STANDARD_LIBRARY:
            self.compile_template(name)
        return self.graph

    def reset(self):
        """Clear the compiled graph."""
        self.graph = nx.DiGraph()
        self.pathways = []
        self._pathway_names = []

    # -- CEM cross-referencing (v0.9.2, CEB v8.0.3 integration) --

    def load_cem_registry(self, cem_data: List[Dict[str, Any]]) -> None:
        """Load CEM entries for cross-referencing with compiled edges."""
        self._cem_registry: Dict[Tuple[str, str], List[str]] = defaultdict(list)
        self._cem_entries: Dict[str, Dict] = {}
        for entry in cem_data:
            pair = (entry["source"], entry["target"])
            self._cem_registry[pair].append(entry["cem_id"])
            self._cem_entries[entry["cem_id"]] = entry

    def cross_reference_edge(self, source: str, target: str) -> List[str]:
        """Return CEM_IDs documenting a specific edge."""
        if not hasattr(self, '_cem_registry'):
            return []
        return self._cem_registry.get((source, target), [])

    def cross_reference_graph(self) -> Dict[str, List[str]]:
        """Cross-reference all compiled edges against CEM registry."""
        refs = {}
        for u, v in self.graph.edges():
            cem_ids = self.cross_reference_edge(u, v)
            if cem_ids:
                refs[f"{u}->{v}"] = cem_ids
                self.graph[u][v]["cem_ids"] = cem_ids
        return refs

    # -- CREF-Lang expression generator (reverse: graph → LANG) --

    def generate_cref_lang(self, pathway_name: Optional[str] = None,
                            use_junctions: bool = True) -> str:
        """Generate CREF-Lang expression from the compiled graph.

        If pathway_name is given, generates for that pathway only.
        If use_junctions is True, uses {A, B} syntax for confluence/bifurcation.
        This populates CEM column 31 (CREF_Lang).
        """
        if pathway_name and pathway_name in [p.name for p in self.pathways]:
            pw = next(p for p in self.pathways if p.name == pathway_name)
            return self._pathway_to_lang(pw, use_junctions)
        return self._graph_to_lang(use_junctions)

    def _pathway_to_lang(self, pw: CREFPathway, use_junctions: bool) -> str:
        """Convert a single pathway to CREF-Lang expression."""
        if not pw.edges:
            return ' '.join(pw.nodes.keys())
        parts = []
        for edge in pw.edges:
            src_node = pw.nodes.get(edge.source)
            fn = ""
            if src_node and src_node.function:
                fn_map = {
                    CascadeFunction.TRIGGER: "\u22a4 ",
                    CascadeFunction.AMPLIFIER: "\u00d7 ",
                    CascadeFunction.DAMPENER: "\u22a3 ",
                    CascadeFunction.CONSTRAINT: "\u22a2 ",
                    CascadeFunction.ABSORBER: "\u229e ",
                }
                fn = fn_map.get(src_node.function, "")
            coupling = edge.strength.value
            vel = f"({edge.velocity.name[0].lower()})" if edge.velocity else ""
            if not parts:
                parts.append(f"{fn}{edge.source}")
            parts.append(f" {coupling}{vel} {edge.target}")
        return ''.join(parts)

    def _graph_to_lang(self, use_junctions: bool) -> str:
        """Convert the full graph to CREF-Lang using junction syntax."""
        roots = [n for n in self.graph.nodes if self.graph.in_degree(n) == 0]
        if not roots:
            roots = [list(self.graph.nodes)[0]]
        expressions = []
        visited_edges = set()
        for root in sorted(roots):
            expr = self._trace_from(root, visited_edges, use_junctions)
            if expr:
                expressions.append(expr)
        for u, v in self.graph.edges():
            if (u, v) not in visited_edges:
                expressions.append(f"{u} \u2192 {v}")
                visited_edges.add((u, v))
        return '; '.join(expressions)

    def _trace_from(self, node: str, visited: set, use_junctions: bool) -> str:
        """Trace a cascade chain from a node, using junction syntax where possible."""
        successors = list(self.graph.successors(node))
        unvisited = [s for s in successors if (node, s) not in visited]
        if not unvisited:
            return node
        for s in unvisited:
            visited.add((node, s))
        if use_junctions and len(unvisited) > 1:
            targets = ', '.join(sorted(unvisited))
            return f"{node} \u2192 {{{targets}}}"
        elif len(unvisited) == 1:
            next_node = unvisited[0]
            continuation = self._trace_from(next_node, visited, use_junctions)
            return f"{node} \u2192 {continuation}"
        else:
            return node

    def _get_domain(self, code: str) -> Optional[str]:
        sd = get_subdomain_for_factor(code)
        if sd:
            return sd.split(".")[0]
        return None

    @staticmethod
    def _default_transmission(edge: CREFEdge) -> float:
        """Assign default transmission probability based on coupling strength."""
        defaults = {
            CouplingStrength.STRONG: 0.9,
            CouplingStrength.STANDARD: 0.7,
            CouplingStrength.WEAK: 0.4,
            CouplingStrength.AMPLIFIER: 0.85,
            CouplingStrength.DAMPENER: 0.3,
        }
        return defaults.get(edge.strength, 0.7)

    def to_json(self) -> str:
        """Export the compiled graph as node-link JSON."""
        data = nx.node_link_data(self.graph)
        return json.dumps(data, indent=2, default=str)


# ============================================================
# 2. CREFAnalyser — network analysis
# ============================================================

class CREFAnalyser:
    """Network analysis on a compiled CREF graph."""

    def __init__(self, graph: nx.DiGraph):
        self.G = graph

    def degree_centrality(self) -> Dict[str, float]:
        return nx.degree_centrality(self.G)

    def in_degree_centrality(self) -> Dict[str, float]:
        return nx.in_degree_centrality(self.G)

    def out_degree_centrality(self) -> Dict[str, float]:
        return nx.out_degree_centrality(self.G)

    def betweenness_centrality(self, weight: str = "weight") -> Dict[str, float]:
        return nx.betweenness_centrality(self.G, weight=weight)

    def pagerank(self, alpha: float = 0.85, weight: str = "weight") -> Dict[str, float]:
        if len(self.G) == 0:
            return {}
        return nx.pagerank(self.G, alpha=alpha, weight=weight)

    def strongly_connected_components(self) -> List[Set[str]]:
        return [c for c in nx.strongly_connected_components(self.G) if len(c) > 1]

    def weakly_connected_components(self) -> List[Set[str]]:
        return [c for c in nx.weakly_connected_components(self.G)]

    def convergence_targets(self, min_in_degree: int = 2) -> List[Dict[str, Any]]:
        """Factors with in-degree >= min_in_degree (cascade convergence points)."""
        targets = []
        for node in self.G.nodes:
            in_deg = self.G.in_degree(node)
            if in_deg >= min_in_degree:
                targets.append({
                    "code": node, "name": get_factor_name(node) or node,
                    "in_degree": in_deg, "out_degree": self.G.out_degree(node),
                    "domain": self.G.nodes[node].get("domain"),
                    "subdomain": self.G.nodes[node].get("subdomain"),
                    "sources": list(self.G.predecessors(node)),
                })
        return sorted(targets, key=lambda x: x["in_degree"], reverse=True)

    def trigger_nodes(self) -> List[Dict[str, Any]]:
        """Nodes with Trigger function or zero in-degree."""
        triggers = []
        for node, data in self.G.nodes(data=True):
            is_trigger = data.get("function") == "TRIGGER"
            is_root = self.G.in_degree(node) == 0
            if is_trigger or is_root:
                triggers.append({
                    "code": node, "name": get_factor_name(node) or node,
                    "is_trigger_function": is_trigger, "is_graph_root": is_root,
                    "out_degree": self.G.out_degree(node), "domain": data.get("domain"),
                })
        return triggers

    def feedback_edges(self) -> List[Tuple[str, str]]:
        return [(u, v) for u, v, d in self.G.edges(data=True) if d.get("feedback")]

    def bridge_nodes(self) -> List[Dict[str, Any]]:
        """Nodes with high betweenness centrality (cascade bridge points)."""
        bc = self.betweenness_centrality()
        if not bc:
            return []
        mean_bc = sum(bc.values()) / len(bc)
        std_bc = (sum((v - mean_bc) ** 2 for v in bc.values()) / len(bc)) ** 0.5
        threshold = mean_bc + std_bc
        bridges = []
        for node, score in bc.items():
            if score > threshold:
                bridges.append({
                    "code": node, "name": get_factor_name(node) or node,
                    "betweenness": round(score, 4), "domain": self.G.nodes[node].get("domain"),
                })
        return sorted(bridges, key=lambda x: x["betweenness"], reverse=True)

    def domain_crossing_matrix(self) -> Dict[Tuple[str, str], int]:
        matrix = defaultdict(int)
        for u, v in self.G.edges():
            u_dom = self.G.nodes[u].get("domain", "UNK")
            v_dom = self.G.nodes[v].get("domain", "UNK")
            matrix[(u_dom, v_dom)] += 1
        return dict(matrix)

    def domain_summary(self) -> Dict[str, Dict[str, int]]:
        summary = defaultdict(lambda: {"nodes": 0, "edges_out": 0, "edges_in": 0})
        for node in self.G.nodes:
            dom = self.G.nodes[node].get("domain", "UNK")
            summary[dom]["nodes"] += 1
        for u, v in self.G.edges():
            u_dom = self.G.nodes[u].get("domain", "UNK")
            v_dom = self.G.nodes[v].get("domain", "UNK")
            summary[u_dom]["edges_out"] += 1
            summary[v_dom]["edges_in"] += 1
        return dict(summary)

    def shortest_path(self, source: str, target: str) -> Optional[List[str]]:
        try:
            return nx.shortest_path(self.G, source, target)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None

    def all_simple_paths(self, source: str, target: str, cutoff: int = 10) -> List[List[str]]:
        try:
            return list(nx.all_simple_paths(self.G, source, target, cutoff=cutoff))
        except nx.NodeNotFound:
            return []

    # -- Link prediction (Strategy 1 from Unseen Cascade Discovery) --

    def predict_unseen_cascades(self, top_n: int = 50,
                                 cross_domain_only: bool = True
                                 ) -> List[Dict[str, Any]]:
        """Predict structurally plausible but unobserved cascade pairs.

        Uses ensemble: Common neighbours + Preferential attachment +
        Jaccard similarity + Modality similarity (v0.9.2).
        """
        G_undirected = self.G.to_undirected()
        nodes = list(self.G.nodes)
        existing_edges = set(self.G.edges())
        predictions = []

        for u in nodes:
            for v in nodes:
                if u == v or (u, v) in existing_edges:
                    continue
                u_dom = self.G.nodes[u].get("domain")
                v_dom = self.G.nodes[v].get("domain")
                if cross_domain_only and u_dom == v_dom and u_dom is not None:
                    continue

                u_succ = set(self.G.successors(u))
                v_pred = set(self.G.predecessors(v))
                cn = len(u_succ & v_pred)

                u_neigh = set(G_undirected.neighbors(u)) if G_undirected.has_node(u) else set()
                v_neigh = set(G_undirected.neighbors(v)) if G_undirected.has_node(v) else set()
                cn_undirected = len(u_neigh & v_neigh)

                pa = self.G.out_degree(u) * self.G.in_degree(v)
                union = u_neigh | v_neigh
                jaccard = len(u_neigh & v_neigh) / len(union) if union else 0.0

                mod_sim = modality_similarity(u, v)
                score = (cn + cn_undirected) + 0.001 * pa + jaccard + mod_sim

                if score > 0:
                    predictions.append({
                        "source": u, "target": v,
                        "source_name": get_factor_name(u) or u,
                        "target_name": get_factor_name(v) or v,
                        "source_domain": u_dom, "target_domain": v_dom,
                        "score": round(score, 4),
                        "common_neighbours": cn + cn_undirected,
                        "preferential_attachment": pa,
                        "jaccard": round(jaccard, 4),
                        "modality_similarity": round(mod_sim, 4),
                    })

        predictions.sort(key=lambda x: x["score"], reverse=True)
        return predictions[:top_n]

    # -- Concentration risk self-diagnosis --

    def concentration_risk(self) -> Dict[str, Any]:
        """Diagnose concentration vulnerability in the compiled graph."""
        appearance_counts = {}
        for node in self.G.nodes:
            appearance_counts[node] = self.G.nodes[node].get("pathway_count", 1)

        total_appearances = sum(appearance_counts.values())
        if total_appearances == 0:
            return {"warning": "Empty graph"}

        shares = {k: v / total_appearances for k, v in appearance_counts.items()}
        hhi = sum(s ** 2 for s in shares.values())
        top_10 = sorted(shares.items(), key=lambda x: x[1], reverse=True)[:10]
        top_10_share = sum(s for _, s in top_10)

        domain_counts = Counter()
        for node in self.G.nodes:
            dom = self.G.nodes[node].get("domain", "UNK")
            domain_counts[dom] += 1

        n_domains = len([d for d in domain_counts if d != "UNK" and d is not None])

        graph_codes = set(self.G.nodes)
        from creflang.parser import CREF_FACTOR_CODES
        absent = CREF_FACTOR_CODES - graph_codes
        coverage_ratio = len(graph_codes) / len(CREF_FACTOR_CODES)

        return {
            "hhi": round(hhi, 4),
            "hhi_interpretation": (
                "highly concentrated" if hhi > 0.25 else
                "moderately concentrated" if hhi > 0.15 else
                "low concentration"),
            "top_10_factors": [
                {"code": code, "name": get_factor_name(code), "share": round(s, 4)}
                for code, s in top_10],
            "top_10_share": round(top_10_share, 4),
            "domain_distribution": dict(domain_counts),
            "n_domains_represented": n_domains,
            "factors_in_graph": len(graph_codes),
            "factors_in_taxonomy": len(CREF_FACTOR_CODES),
            "factors_absent": len(absent),
            "coverage_ratio": round(coverage_ratio, 4),
            "absent_factors_sample": sorted(list(absent))[:20],
            "self_diagnosis": (
                f"The compiled graph covers {coverage_ratio:.1%} of the CREF taxonomy. "
                f"HHI={hhi:.4f} ({('high' if hhi > 0.25 else 'moderate' if hhi > 0.15 else 'low')} concentration). "
                f"Top 10 factors account for {top_10_share:.1%} of all appearances."),
        }

    # -- Entity class analysis (v0.9.2) --

    def entity_class_transitions(self) -> Dict[str, int]:
        """Count edge transitions between ontological classes."""
        transitions = Counter()
        for u, v in self.G.edges():
            u_class = self.G.nodes[u].get("entity_class", "unknown")
            v_class = self.G.nodes[v].get("entity_class", "unknown")
            transitions[f"{u_class}->{v_class}"] += 1
        return dict(sorted(transitions.items(), key=lambda x: x[1], reverse=True))

    def entity_class_centrality(self) -> Dict[str, Dict[str, float]]:
        """Compare mean centrality metrics across ontological classes."""
        bc = self.betweenness_centrality()
        pr = self.pagerank() if len(self.G) > 0 else {}
        class_metrics: Dict[str, Dict[str, list]] = defaultdict(
            lambda: {"betweenness": [], "pagerank": [], "in_degree": [], "out_degree": []})
        for node in self.G.nodes:
            ec = self.G.nodes[node].get("entity_class", "unknown")
            class_metrics[ec]["betweenness"].append(bc.get(node, 0))
            class_metrics[ec]["pagerank"].append(pr.get(node, 0))
            class_metrics[ec]["in_degree"].append(self.G.in_degree(node))
            class_metrics[ec]["out_degree"].append(self.G.out_degree(node))
        results = {}
        for ec, metrics in class_metrics.items():
            n = max(len(metrics["betweenness"]), 1)
            results[ec] = {
                "count": len(metrics["betweenness"]),
                "mean_betweenness": round(sum(metrics["betweenness"]) / n, 4),
                "mean_pagerank": round(sum(metrics["pagerank"]) / n, 4),
                "mean_in_degree": round(sum(metrics["in_degree"]) / n, 2),
                "mean_out_degree": round(sum(metrics["out_degree"]) / n, 2),
            }
        return results

    # -- v1.1: CEB Hardening Brief functions (Q1-Q5) --

    def core_graph(self, cem_tier_map: Optional[Dict[Tuple[str, str], int]] = None,
                   max_tier: int = 1) -> 'CREFAnalyser':
        """Q5: Return analyser on T0+T1 subgraph only.

        Args:
            cem_tier_map: dict mapping (source, target) to tier int (0-4)
            max_tier: maximum tier to include (default 1 = T0+T1)

        Returns:
            New CREFAnalyser on the filtered subgraph.
        """
        if cem_tier_map is None:
            # Without tier data, return self (full graph)
            return self

        edges_to_keep = []
        for u, v in self.G.edges():
            tier = cem_tier_map.get((u, v))
            if tier is not None and tier <= max_tier:
                edges_to_keep.append((u, v))

        subgraph = self.G.edge_subgraph(edges_to_keep).copy()
        return CREFAnalyser(subgraph)

    def subgraph_by_temporal_regime(self, tem_value: str,
                                     tem_map: Optional[Dict[Tuple[str, str], str]] = None
                                     ) -> 'CREFAnalyser':
        """Q2: Return analyser filtered to a single temporal regime.

        Args:
            tem_value: TEM code to filter by (e.g., "TEM-F" for fast-onset)
            tem_map: dict mapping (source, target) to TEM code

        Returns:
            New CREFAnalyser on the filtered subgraph.
        """
        if tem_map is None:
            return self

        edges_to_keep = [(u, v) for u, v in self.G.edges()
                         if tem_map.get((u, v)) == tem_value]
        if not edges_to_keep:
            return CREFAnalyser(nx.DiGraph())

        subgraph = self.G.edge_subgraph(edges_to_keep).copy()
        return CREFAnalyser(subgraph)

    # -- Full report --

    def full_report(self) -> Dict[str, Any]:
        """Generate a comprehensive analysis report."""
        pr = self.pagerank() if len(self.G) > 0 else {}
        bc = self.betweenness_centrality() if len(self.G) > 0 else {}
        sccs = self.strongly_connected_components()

        report = {
            "graph_summary": {
                "nodes": self.G.number_of_nodes(),
                "edges": self.G.number_of_edges(),
                "density": round(nx.density(self.G), 4) if len(self.G) > 1 else 0,
                "is_dag": nx.is_directed_acyclic_graph(self.G),
                "weakly_connected_components": len(list(nx.weakly_connected_components(self.G))),
                "strongly_connected_components": len(sccs),
            },
            "convergence_targets": self.convergence_targets(),
            "trigger_nodes": self.trigger_nodes(),
            "bridge_nodes": self.bridge_nodes(),
            "feedback_edges": self.feedback_edges(),
            "top_pagerank": sorted(
                [{"code": k, "name": get_factor_name(k) or k, "score": round(v, 4)}
                 for k, v in pr.items()],
                key=lambda x: x["score"], reverse=True)[:10],
            "top_betweenness": sorted(
                [{"code": k, "name": get_factor_name(k) or k, "score": round(v, 4)}
                 for k, v in bc.items()],
                key=lambda x: x["score"], reverse=True)[:10],
            "domain_summary": self.domain_summary(),
            "domain_crossing_matrix": {
                f"{k[0]}->{k[1]}": v for k, v in self.domain_crossing_matrix().items()},
            "scc_details": [sorted(c) for c in sccs],
            "concentration_risk": self.concentration_risk(),
            "predicted_unseen_cascades": self.predict_unseen_cascades(top_n=20),
            "entity_class_transitions": self.entity_class_transitions(),
            "entity_class_centrality": self.entity_class_centrality(),
        }
        return report


# ============================================================
# 3. CREFSimulator — Monte Carlo cascade propagation
# ============================================================

@dataclass
class SimulationResult:
    """Result of a Monte Carlo cascade simulation."""
    iterations: int = 0
    activation_probabilities: Dict[str, float] = field(default_factory=dict)
    mean_cascade_length: float = 0.0
    cascade_length_std: float = 0.0
    mean_domains_crossed: float = 0.0
    domain_crossing_probability: float = 0.0
    topology_distribution: Dict[str, float] = field(default_factory=dict)
    mean_severity: float = 0.0
    convergence_frequency: Dict[str, int] = field(default_factory=dict)
    trigger_node: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "iterations": self.iterations,
            "trigger_node": self.trigger_node,
            "activation_probabilities": {
                k: round(v, 4) for k, v in
                sorted(self.activation_probabilities.items(),
                       key=lambda x: x[1], reverse=True)},
            "mean_cascade_length": round(self.mean_cascade_length, 2),
            "cascade_length_std": round(self.cascade_length_std, 2),
            "mean_domains_crossed": round(self.mean_domains_crossed, 2),
            "domain_crossing_probability": round(self.domain_crossing_probability, 4),
            "topology_distribution": {k: round(v, 4) for k, v in self.topology_distribution.items()},
            "mean_severity": round(self.mean_severity, 4),
            "convergence_frequency": dict(
                sorted(self.convergence_frequency.items(),
                       key=lambda x: x[1], reverse=True)[:10]),
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


class CREFSimulator:
    """Monte Carlo stochastic cascade propagation simulator."""

    def __init__(self, graph: nx.DiGraph, seed: Optional[int] = None):
        self.G = graph
        self.rng = random.Random(seed)

    def simulate(self, trigger: str, iterations: int = 10000,
                 severity_decay: float = 0.9) -> SimulationResult:
        """Run Monte Carlo simulation from a single trigger node."""
        if trigger not in self.G:
            raise ValueError(f"Trigger node '{trigger}' not in graph")

        result = SimulationResult(iterations=iterations, trigger_node=trigger)
        activation_counts = Counter()
        cascade_lengths = []
        domains_crossed_list = []
        topology_counts = Counter()
        severity_totals = []
        convergence_counts = Counter()

        for _ in range(iterations):
            activated, severity = self._single_run(trigger, severity_decay)
            for node in activated:
                activation_counts[node] += 1
            cascade_lengths.append(len(activated))

            domains = set()
            for node in activated:
                dom = self.G.nodes[node].get("domain")
                if dom:
                    domains.add(dom)
            domains_crossed_list.append(len(domains))

            n_dom = max(len(domains), 1)
            topo_name = CascadeTopology(min(n_dom, 6)).name
            topology_counts[topo_name] += 1

            severity_totals.append(severity)

            for node in activated:
                active_preds = [p for p in self.G.predecessors(node) if p in activated]
                if len(active_preds) >= 2:
                    convergence_counts[node] += 1

        result.activation_probabilities = {
            node: count / iterations for node, count in activation_counts.items()}
        result.mean_cascade_length = sum(cascade_lengths) / iterations
        if iterations > 1:
            mean_cl = result.mean_cascade_length
            result.cascade_length_std = (
                sum((x - mean_cl) ** 2 for x in cascade_lengths) / (iterations - 1)) ** 0.5
        result.mean_domains_crossed = sum(domains_crossed_list) / iterations
        result.domain_crossing_probability = sum(
            1 for d in domains_crossed_list if d > 1) / iterations
        result.topology_distribution = {k: v / iterations for k, v in topology_counts.items()}
        result.mean_severity = sum(severity_totals) / iterations
        result.convergence_frequency = dict(convergence_counts)

        return result

    def _single_run(self, trigger: str, severity_decay: float) -> Tuple[Set[str], float]:
        """Execute a single cascade propagation run."""
        activated = {trigger}
        frontier = {trigger}
        total_severity = 1.0
        current_severity = 1.0

        while frontier:
            next_frontier = set()
            current_severity *= severity_decay
            for node in frontier:
                for _, target, edata in self.G.out_edges(node, data=True):
                    if target in activated:
                        continue
                    tp = edata.get("transmission_probability", 0.7)
                    target_data = self.G.nodes.get(target, {})
                    if target_data.get("function") == "DAMPENER":
                        tp *= 0.4
                    elif target_data.get("function") == "ABSORBER":
                        tp *= 0.15
                    elif target_data.get("function") == "AMPLIFIER":
                        current_severity *= 1.3
                    state = target_data.get("state")
                    if state and isinstance(state, dict):
                        resilience = state.get("resilience", 0.5)
                        tp *= (1.0 - resilience * 0.5)
                    if self.rng.random() < tp:
                        activated.add(target)
                        next_frontier.add(target)
                        total_severity += current_severity
            frontier = next_frontier

        return activated, total_severity

    def compare_triggers(self, triggers: List[str],
                         iterations: int = 5000) -> Dict[str, SimulationResult]:
        """Compare simulation results across multiple trigger nodes."""
        results = {}
        for trigger in triggers:
            if trigger in self.G:
                results[trigger] = self.simulate(trigger, iterations)
        return results


# ============================================================
# 4. Historical calibration cases (all 14, STI domain)
# ============================================================

HISTORICAL_CASES: Dict[str, Dict[str, Any]] = {
    "gfc_2008": {
        "name": "2008 Global Financial Crisis",
        "expression": (
            "[T] DER @[US] →(f) BAN → ⇒(f) FIN → "
            "LIQ →(f) EMP → INE → DEM → LEG"
        ),
        "year": 2008, "cem_pathways": 16,
        "sequence": "CON→DIR→TRN", "pattern": "Conc-Loss-Trans",
    },
    "covid_2020": {
        "name": "COVID-19 Pandemic (2020)",
        "expression": (
            "⊤ PAN →(f) {HEA, SUP, EMP}; "
            "{HEA & EMP} → DEM; "
            "PAN → INF → MIS → TRU"
        ),
        "year": 2020, "cem_pathways": 28,
        "sequence": "Multiple", "pattern": "Multiple",
    },
    "ukraine_energy_2022": {
        "name": "2022 Energy Crisis",
        "expression": (
            "⊤ WAR →(f) GAS @[EU] → ⇒(f) ENE → "
            "× (f) INE → {POV, FOD}; "
            "POV → MIG → SOC"
        ),
        "year": 2022, "cem_pathways": 11,
        "sequence": "CON→DIR→TRN", "pattern": "Conc-Loss-Trans",
    },
    "semiconductor_2020": {
        "name": "2020-22 Semiconductor Shortage",
        "expression": "⊤ SCD → ⇒(f) SUP → {TRN, ENE, HEA}",
        "year": 2020, "cem_pathways": 10,
        "sequence": "CON→DIR", "pattern": "Conc-Loss-Trans",
    },
    "fukushima_2011": {
        "name": "Fukushima Daiichi (2011)",
        "expression": "⊤ NHZ →(f) NUC → ⇒(f) ENE @[Global] → SUP → FOD",
        "year": 2011, "cem_pathways": 5,
        "sequence": "CON→DIR→DIR", "pattern": "Conc-Loss",
    },
    "syria_2011": {
        "name": "Syria Civil War (2011–)",
        "expression": "⊤ DRO → FOD → POV → VIO → WAR → {MIG, HEA}",
        "year": 2011, "cem_pathways": 7,
        "sequence": "DIR→DIR→DIS", "pattern": "Grad-Loss-Disp",
    },
    "arab_spring_2011": {
        "name": "Arab Spring (2011)",
        "expression": "⊤ FOD → POV → ⇒(f) VIO → DEM",
        "year": 2011, "cem_pathways": 5,
        "sequence": "DIR→DIR→DIR", "pattern": "Dir (compound)",
    },
    "refugee_crisis_2015": {
        "name": "2015 European Refugee Crisis",
        "expression": (
            "⊤ MIG →(f) {DEM, HEA, SOC}; "
            "SOC → POL → DEM"
        ),
        "year": 2015, "cem_pathways": 6,
        "sequence": "DIS→DIR→DIR", "pattern": "Disp-Overld-Loss",
    },
    "ebola_2014": {
        "name": "2014 West Africa Ebola",
        "expression": "⊤ PAN →(f) HEA → ⇒ EME → {EMP, FOD}",
        "year": 2014, "cem_pathways": 5,
        "sequence": "DIR→DIR→DIR", "pattern": "Grad-Loss",
    },
    "maria_2017": {
        "name": "Hurricane Maria (2017)",
        "expression": (
            "⊤ NHZ →(f) GRD → {HEA, WTR}; "
            "HEA → MIG"
        ),
        "year": 2017, "cem_pathways": 4,
        "sequence": "DIR→DIR→DIS", "pattern": "Grad-Loss-Disp",
    },
    "uk_gilt_2022": {
        "name": "UK Gilt Crisis (2022)",
        "expression": (
            "⊤ FIN →(f) DER → ⇒(f) BAN → FIN; "
            "FIN → DEM → LEG"
        ),
        "year": 2022, "cem_pathways": 5,
        "sequence": "DIR→FBK→ACC", "pattern": "Loss-Fdbk-Accel",
    },
    "food_crisis_2007": {
        "name": "2007-08 Food Price Crisis",
        "expression": (
            "⊤ ENE → FOD → {POV, VIO}; "
            "FOD → TRD → FOD"
        ),
        "year": 2007, "cem_pathways": 5,
        "sequence": "DIR→DIR→FBK", "pattern": "Dir + Feedback",
    },
    "eyjafjallajokull_2010": {
        "name": "Eyjafjallajokull Aviation Cascade (2010)",
        "expression": "⊤ NHZ → TRN → SUP",
        "year": 2010, "cem_pathways": 2,
        "sequence": "CON→DIR", "pattern": "Conc-Loss",
    },
    "asian_fc_1997": {
        "name": "1997 Asian Financial Crisis",
        "expression": (
            "⊤ CAP →(f) FIN → ⇒(f) BAN → FIN; "
            "FIN → DEM"
        ),
        "year": 1997, "cem_pathways": 5,
        "sequence": "ACC→FBK→DIR", "pattern": "Loss-Fdbk-Accel",
    },
}


# v0.9.2: Mechanism priors from CEB v8.0.3 (n=534 coded pathways)
MECHANISM_PRIORS_V803: Dict[str, Dict[str, float]] = {
    "MCH.DIR": {"frequency": 0.564, "default_transmission": 0.75, "n": 301},
    "MCH.CON": {"frequency": 0.129, "default_transmission": 0.90, "n": 69},
    "MCH.TRN": {"frequency": 0.090, "default_transmission": 0.60, "n": 48},
    "MCH.DIS": {"frequency": 0.081, "default_transmission": 0.55, "n": 43},
    "MCH.FBK": {"frequency": 0.075, "default_transmission": 0.85, "n": 40},
    "MCH.ACC": {"frequency": 0.062, "default_transmission": 0.80, "n": 33},
}


def run_demonstration() -> Dict[str, Any]:
    """Run the full reference implementation demonstration."""
    compiler = CREFCompiler()

    for name in STANDARD_LIBRARY:
        compiler.compile_template(name)

    for case_id, case in HISTORICAL_CASES.items():
        doc = parse_cref_multi(case["expression"], strict=False)
        for pw in doc.pathways:
            compiler.compile(pw, name=case_id)

    analyser = CREFAnalyser(compiler.graph)
    report = analyser.full_report()

    simulator = CREFSimulator(compiler.graph, seed=42)
    sim_results = {}
    for trigger in ["PAN", "CYB", "WAR", "CLI", "FIN"]:
        if trigger in compiler.graph:
            sim_results[trigger] = simulator.simulate(trigger, iterations=10000).to_dict()

    output = {
        "compilation": {
            "pathways_compiled": len(compiler.pathways),
            "templates": list(STANDARD_LIBRARY.keys()),
            "historical_cases": list(HISTORICAL_CASES.keys()),
            "total_cem_pathways_referenced": sum(
                c.get("cem_pathways", 0) for c in HISTORICAL_CASES.values()),
        },
        "network_analysis": report,
        "monte_carlo": sim_results,
        "mechanism_priors": MECHANISM_PRIORS_V803,
    }

    output["generated_expressions"] = {}
    for case_id in ["covid_2020", "uk_gilt_2022", "gfc_2008"]:
        expr = compiler.generate_cref_lang(case_id, use_junctions=True)
        output["generated_expressions"][case_id] = expr

    return output


if __name__ == "__main__":
    print("CREF-Lang Reference Implementation v1.1")
    print("=" * 60)
    results = run_demonstration()

    gs = results["network_analysis"]["graph_summary"]
    print(f"\nCompiled graph: {gs['nodes']} nodes, {gs['edges']} edges")
    print(f"Density: {gs['density']}, DAG: {gs['is_dag']}")

    print(f"\nConvergence targets (in-degree >= 2):")
    for ct in results["network_analysis"]["convergence_targets"][:8]:
        print(f"  {ct['code']} ({ct['name']}): in={ct['in_degree']}, domain={ct['domain']}")

    print(f"\nTop PageRank:")
    for pr in results["network_analysis"]["top_pagerank"][:8]:
        print(f"  {pr['code']} ({pr['name']}): {pr['score']}")

    print(f"\nMonte Carlo (10k iterations):")
    for trigger, sim in results["monte_carlo"].items():
        print(f"  {trigger}: len={sim['mean_cascade_length']}, "
              f"domains={sim['mean_domains_crossed']}, "
              f"cross_prob={sim['domain_crossing_probability']}")

    # Domain check — should show STI, not S&T
    ds = results["network_analysis"]["domain_summary"]
    print(f"\nDomain summary: {list(ds.keys())}")

    with open("/mnt/user-data/outputs/cref_lang_demo_results.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\nFull results → cref_lang_demo_results.json")


# ════════════════════════════════════════════════════════════════
# CREF-Lang Compiler v1.2 additions — CEB v8.5.12 alignment
# ════════════════════════════════════════════════════════════════

# Epistemic-basis normalisation: collapse 175 legacy long-form values to [F/E/M]
EPISTEMIC_NORM = {
    "Empirical-Historical": "F", "Empirical": "F", "Mechanistic + empirical": "F",
    "Theoretical-Analytical": "E", "Theoretical": "E", "Regulatory": "E",
    "Mechanistic": "M", "Modelled": "M", "Projected": "M",
    "F": "F", "E": "E", "M": "M",
    "Conceptual + STS": "E", "Conceptual + ethical": "E", "Conceptual": "E",
    "Regulatory+Empirical": "F", "Survey+Regulatory": "F", "Scenario": "M",
    # "C" intentionally unmapped: ambiguous single-char value, flagged not guessed
}

def normalise_epistemic(value):
    """Map any CEB epistemic_basis value to canonical [F/E/M]. Unknown -> None (flagged)."""
    if value is None:
        return None
    return EPISTEMIC_NORM.get(str(value).strip(), None)


def load_ceb_edges(ceb_json_path):
    """Load CEB v8.5.12 edges, normalise epistemic basis, return enriched edge list.
    Edge enrichment for v1.2: canonical [F/E/M], mechanism, motif_id, year."""
    import json
    with open(ceb_json_path) as fh:
        ceb = json.load(fh)["CEB_DATA"]
    enriched, unflagged = [], 0
    for e in ceb["edges"]:
        norm = normalise_epistemic(e.get("epistemic_basis"))
        if norm is None and e.get("epistemic_basis"):
            unflagged += 1
        enriched.append({
            "source": e.get("source") or e.get("from"),
            "target": e.get("target") or e.get("to"),
            "mechanism": e.get("mechanism"),
            "epistemic": norm,
            "epistemic_raw": e.get("epistemic_basis"),
            "motif_id": e.get("motif_id"),
            "year": e.get("year"),
        })
    return enriched, unflagged

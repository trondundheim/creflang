"""
CREF-Lang Reference Parser v1.0.0

A domain-specific language for cross-domain cascade-risk notation.
Factor registry synced to the Cascade Evidence Base (CEB) v8.5.12:
303 factors, 253 wired into the cascade graph; 1,371 documented edges.

Grammar: see grammar.ebnf. Link epistemic basis uses [F/E/M] syntax.
Modality codes are namespace-disjoint from factor codes (M.-prefix rule).

Full version history: see CHANGELOG.md.
"""

import re
import json
from dataclasses import dataclass, field
from typing import Optional, List, Tuple, Dict, Set, Any, Union
from enum import Enum

# ============================================================
# Factor registry — 303 codes (CEB v8.5.12)
# ============================================================

FACTOR_CODE_PATTERN = r'[A-Z]{2,4}[0-9]?'

CREF_FACTOR_CODES: Set[str] = {
    "ACO", "ACU", "ACV", "ADD", "AGC", "AGF", "AGI", "AGS", "AIF", "AIG",
    "AIH", "AIN", "AIR", "ALG", "ALI", "ALL", "AMR", "ANT", "ARC", "ARD",
    "AST", "ATD", "AUG", "AUT", "AWE", "BAC", "BAN", "BDW", "BHO", "BIO",
    "BIR", "BOW", "BTE", "BUR", "CAF", "CAP", "CCR", "CCS", "CHE", "CIV",
    "CLI", "CLM", "CLS", "CM", "CMD", "CMN", "COI", "CON", "COR", "CRD",
    "CRI", "CRL", "CRY", "CSC", "CUL", "CVD", "CVS", "CYB", "CYW", "DAM",
    "DAT", "DBC", "DEB", "DEF", "DEG", "DEM", "DER", "DES", "DEX", "DGA",
    "DIC", "DIS", "DOC", "DOM", "DPL", "DRO", "DSM", "DST", "DUA", "ECS",
    "EDU", "EGV", "ELE", "EMC", "EME", "EMP", "ENE", "ENI", "EOS", "EPI",
    "ESP", "ETH", "ETN", "EVA", "EWA", "EWC", "EWI", "EXE", "EXP", "FAM",
    "FDP", "FER", "FIN", "FLO", "FOD", "FOI", "FOR", "FPE", "FRA", "FRE",
    "FUB", "GAS", "GBL", "GBV", "GEC", "GEN", "GEO", "GG", "GIG", "GMD",
    "GOF", "GRA", "GRD", "GVC", "HAB", "HAP", "HEA", "HLT", "HOD", "HOS",
    "HPC", "ICE", "ICU", "IDE", "IFI", "IFS", "IGE", "IGF", "IIN", "IMF",
    "INA", "IND", "INE", "INF", "INJ", "INL", "INS", "INT", "INV", "IOT",
    "IS", "ISC", "ITM", "ITP", "IWS", "JUD", "KNO", "LAB", "LAD", "LAE",
    "LBR", "LEG", "LIQ", "LLM", "LON", "LRN", "MAF", "MAR", "MAS", "MEA",
    "MED", "MEN", "MH", "MIG", "MIL", "MIN", "MIS", "MNH", "MNR", "MNT",
    "MOD", "MOE", "MON", "MPR", "MRB", "MRH", "MRN", "MSC", "MUT", "NAT",
    "NBS", "NCD", "NDP", "NET", "NHZ", "NIT", "NP", "NUC", "NUP", "NUT",
    "OCC", "OCE", "OHS", "OPI", "PAN", "PAR", "PDF", "PEN", "PER", "PHR",
    "PLA", "PLR", "POC", "POL", "POP", "POV", "PPL", "PPR", "PRD", "PRI",
    "PRO", "PUB", "PVJ", "QUA", "RAD", "RCM", "RCO", "REC", "RED", "REF",
    "REG", "REI", "REM", "RES", "RND", "RNE", "RRD", "RUL", "SAI", "SAL",
    "SAT", "SCD", "SCI", "SCR", "SEA", "SEI", "SHD", "SKM", "SLH", "SNF",
    "SOC", "SOI", "SPA", "SPC", "SPE", "SST", "STA", "STD", "STK", "STO",
    "STR", "STS", "SUP", "SUR", "SYN", "SYR", "TAL", "TAX", "TEC", "TEM",
    "TER", "TIP", "TKL", "TM", "TOC", "TOL", "TRA", "TRB", "TRD", "TRN",
    "TRT", "TRU", "TUR", "UES", "UHI", "UNE", "URB", "URF", "VAC", "VEC",
    "VIE", "VIO", "VIR", "WAQ", "WAR", "WAT", "WEA", "WFH", "WIS", "WOR",
    "WST", "WTR", "ZOE",
}
VALID_FACTOR_CODES = frozenset(CREF_FACTOR_CODES)

# ============================================================
# Legacy backward-compatibility map
# Parser silently maps old codes to new; warnings in strict mode
#
# CRITICAL v0.9 FIX: AIF REMOVED from legacy map.
# AIF is factor #213, a distinct factor in STI.AI sub-domain
# (AI System Failure / AI Alignment Failure at Scale).
# It is NOT a legacy alias for LLM.
# ============================================================

LEGACY_CODE_MAP: Dict[str, Optional[str]] = {
    "INE2": "EWC",   # Extreme Wealth Concentration
    "COL2": "CAF",   # Collective Action Failure
    "FOR2": "FDP",   # Forced Displacement
    "NAT2": "ETN",   # Ethnonationalism
    "SEC2": "SCD",   # Semiconductor Supply Chain Collapse
    "INS2": "ISC",   # Insurance System Cascade
    "HEA2": "OHS",   # One Health System Cascade
    "ANT2": "ARC",   # AMR System Collapse
    "DES2": "DES",   # Desertification
    "NUC2": "NDP",   # Nuclear Doctrine Destabilization
    "RAD2": "PRD",   # Political Radicalisation
    "CRY2": "CRD",   # Credit Market Freeze
    "MED2": "MAF",   # Medical AI Failure
    "GEN2": "GBV",   # Gender-Based Violence
    "POL2": "PPL",   # Populist Governance Cascade
    "POP2": "CVD",   # Civilizational Decline
    "VIO2": "GBV",   # Gender-Based Violence (alt mapping)
    "LAB2": "LBR",   # Labor Rights
    "INT2": "IGE",   # Intergenerational Equity
    "SEC3": "SCR",   # Securities Market Cascade
    "ENV":  None,    # Was informal; not a real CREF factor
    "ABI":  None,    # Removed
    # v0.9.1: ARC retired in CEB v8.1.0 — merged into AMR
    # (Antimicrobial Resistance, HEA primary, STI secondary)   # AMR System Collapse → merged into Antimicrobial Resistance
    # NOTE: "AIF": "LLM" was REMOVED in v0.9.
    # AIF is a distinct factor (#213), not a legacy alias.
}

# Set of all accepted codes (current + legacy)
_ALL_ACCEPTED_CODES = CREF_FACTOR_CODES | set(LEGACY_CODE_MAP.keys())

def _resolve_legacy_code(code: str) -> Tuple[str, Optional[str]]:
    """Resolve a legacy code to its v0.9 equivalent.
    Returns (resolved_code, warning_message_or_None)."""
    if code in CREF_FACTOR_CODES:
        return code, None
    if code in LEGACY_CODE_MAP:
        new_code = LEGACY_CODE_MAP[code]
        if new_code is None:
            return code, f"Legacy code {code} was removed in CREF v0.8; no replacement"
        return new_code, f"Legacy code {code} mapped to {new_code} (CREF v0.9)"
    return code, None  # unknown code — validation handles this


# ============================================================
# Sub-domain registry — 37 sub-domains (CEB v7.9.2)
# Adopted from CEB Handover Section 3; ENV.ARC merged into ENV.CLI
# Sub-domains are METADATA, not syntax (Decision 3A).
# ============================================================

@dataclass
class SubDomain:
    """A CREF sub-domain grouping within a parent domain."""
    code: str           # e.g., "STI.AI"
    name: str           # e.g., "Artificial Intelligence"
    parent_domain: str  # e.g., "STI"
    factors: List[str]  # factor codes belonging to this sub-domain
    grade: str = "D"    # Coverage grade: A/B/C/D (density, not quality)

CREF_SUBDOMAINS: Dict[str, SubDomain] = {
    # ── Science & Technology (7 sub-domains) ──
    "STI.AI": SubDomain(
        code="STI.AI", name="Artificial Intelligence",
        parent_domain="STI",
        factors=["AIF", "AIN", "ALG", "AGS", "AWE", "LLM"],
        grade="A",
    ),
    "STI.CYB": SubDomain(
        code="STI.CYB", name="Cyber & Digital Infrastructure",
        parent_domain="STI",
        factors=["CYB", "CRY", "DAT", "IOT", "NET", "QUA", "GRD"],
        grade="A",
    ),
    "STI.BIO": SubDomain(
        code="STI.BIO", name="Biotechnology & Biosecurity",
        parent_domain="STI",
        factors=["BDW", "BIR", "BOW", "DUA", "GOF", "GEN", "LAB", "SYN", "VIR"],
        # AMR removed v8.1.0: merged into HEA.AMR as primary domain
        grade="A",
    ),
    "STI.NUC": SubDomain(
        code="STI.NUC", name="Nuclear & Radiation",
        parent_domain="STI",
        factors=["NUC", "NUP", "RAD", "RNE"],
        grade="B",
    ),
    "STI.SPA": SubDomain(
        code="STI.SPA", name="Space, Planetary & Geoengineering",
        parent_domain="STI",
        factors=["AST", "CCR", "ESP", "GEO", "SAT", "SPA", "SPC"],  # CCR added v8.0.1
        grade="B",
    ),
    "STI.INF": SubDomain(
        code="STI.INF", name="Infrastructure & Resources",
        parent_domain="STI",
        factors=["IMF", "NAT", "SCD", "URF", "WTR"],  # IMF added v8.0.1
        grade="C",
    ),
    "STI.WPN": SubDomain(
        code="STI.WPN", name="Weapons Systems",
        parent_domain="STI",
        factors=["AWE"],  # Note: AWE also in AI; dual-membership allowed
        grade="B",
    ),

    # ── Governance & Policy (6 sub-domains) ──
    "GOV.DEM": SubDomain(
        code="GOV.DEM", name="Democratic & Electoral",
        parent_domain="GOV",
        factors=["AUT", "CON", "DEM", "ELE", "FRA", "JUD", "LEG", "PPL", "RUL"],
        grade="A",
    ),
    "GOV.SEC": SubDomain(
        code="GOV.SEC", name="Security & Military",
        parent_domain="GOV",
        factors=["AGC", "ALL", "CYW", "GEC", "IGF", "MIL", "NDP", "TER", "WAR"],
        grade="A",
    ),
    "GOV.INT": SubDomain(
        code="GOV.INT", name="International Order",
        parent_domain="GOV",
        factors=["DPL", "GBL", "INL", "INT", "IWS", "REF", "TRA", "TRT"],
        grade="B",
    ),
    "GOV.REG": SubDomain(
        code="GOV.REG", name="Regulatory & Institutional",
        parent_domain="GOV",
        factors=["COR", "EME", "EXP", "INS", "LAW", "PRI", "REG", "SUR"],
        grade="B",
    ),
    "GOV.POL": SubDomain(
        code="GOV.POL", name="Political Systems",
        parent_domain="GOV",
        factors=["POL"],
        grade="B",
    ),
    "GOV.EMG": SubDomain(
        code="GOV.EMG", name="Emergency & Crisis Governance",
        parent_domain="GOV",
        factors=["EME", "REF"],
        grade="C",
    ),

    # ── Economic Systems (7 sub-domains) ──
    "ECO.FIN": SubDomain(
        code="ECO.FIN", name="Financial Markets & Banking",
        parent_domain="ECO",
        factors=["BAN", "CAP", "CRD", "DEB", "DEF", "DER", "DGA", "FIN",
                 "ISC", "LIQ", "MAR", "PEN", "SCR", "SHD", "SYR"],
        grade="A",
    ),
    "ECO.TRD": SubDomain(
        code="ECO.TRD", name="Trade & Globalisation",
        parent_domain="ECO",
        factors=["CMD", "DEG", "DEX", "SUP", "TAX", "TRD", "TRN"],
        grade="B",
    ),
    "ECO.LAB": SubDomain(
        code="ECO.LAB", name="Labor & Employment",
        parent_domain="ECO",
        factors=["ATD", "EMP", "GIG", "SKM", "UNE"],
        grade="B",
    ),
    "ECO.RES": SubDomain(
        code="ECO.RES", name="Resources & Energy",
        parent_domain="ECO",
        factors=["AGF", "ENE", "FOD", "GAS", "MIN", "MPR", "RES", "WAT"],  # MPR added v8.0.1
        grade="A",
    ),
    "ECO.INE": SubDomain(
        code="ECO.INE", name="Inequality & Poverty",
        parent_domain="ECO",
        factors=["EWC", "HOD", "INE", "POV", "PRO", "REC"],
        grade="B",
    ),
    "ECO.DIG": SubDomain(
        code="ECO.DIG", name="Digital Economy",
        parent_domain="ECO",
        factors=["DEX", "DGA"],
        grade="C",
    ),
    "ECO.GOV": SubDomain(
        code="ECO.GOV", name="Economic Governance",
        parent_domain="ECO",
        factors=["TAX", "DEG"],
        grade="C",
    ),

    # ── Social & Cultural (6 sub-domains) ──
    "SOC.INF": SubDomain(
        code="SOC.INF", name="Information & Media",
        parent_domain="SOC",
        factors=["ALI", "INF", "KNO", "MED", "MIS", "SNF"],
        grade="A",
    ),
    "SOC.COH": SubDomain(
        code="SOC.COH", name="Social Cohesion & Trust",
        parent_domain="SOC",
        factors=["CAF", "CUL", "CVS", "ETH", "ETN", "IDE", "PRD",
                 "SOC", "TKL", "TRB", "TRU"],
        grade="A",
    ),
    "SOC.DEM": SubDomain(
        code="SOC.DEM", name="Demographics & Migration",
        parent_domain="SOC",
        factors=["AGI", "CVD", "FAM", "FDP", "IGE", "MIG"],
        grade="B",
    ),
    "SOC.WEL": SubDomain(
        code="SOC.WEL", name="Wellbeing & Social Systems",
        parent_domain="SOC",
        factors=["ADD", "CRI", "EDU", "LBR", "LON", "MEN", "URB", "VIO", "WOR"],
        grade="B",
    ),
    "SOC.EDU": SubDomain(
        code="SOC.EDU", name="Education & Knowledge",
        parent_domain="SOC",
        factors=["EDU", "KNO"],
        grade="C",
    ),
    "SOC.IDE": SubDomain(
        code="SOC.IDE", name="Identity & Ideology",
        parent_domain="SOC",
        factors=["IDE", "ETN", "PRD", "TRB"],
        grade="B",
    ),

    # ── Ecological & Environmental (5 sub-domains) ──
    # NOTE: ENV.ARC was merged into ENV.CLI per CEB v7.9.2 decision
    "ENV.CLI": SubDomain(
        code="ENV.CLI", name="Climate & Atmospheric",
        parent_domain="ENV",
        factors=["AIR", "ARD", "CLI", "ICE", "NHZ", "PER", "PVJ", "SEA", "STO",
                 "STR", "TEM", "TIP", "UHI", "WEA", "WFH"],  # NHZ added v8.0.1
        grade="A",
    ),
    "ENV.BIO": SubDomain(
        code="ENV.BIO", name="Biodiversity & Ecosystems",
        parent_domain="ENV",
        factors=["BIO", "CRL", "FOR", "GRA", "HAB", "INV", "MRN",
                 "OCE", "POC", "SPE"],
        grade="A",
    ),
    "ENV.LAN": SubDomain(
        code="ENV.LAN", name="Land & Soil",
        parent_domain="ENV",
        factors=["DES", "DRO", "FLO", "LAD", "SOI"],
        grade="B",
    ),
    "ENV.WAT": SubDomain(
        code="ENV.WAT", name="Water Systems",
        parent_domain="ENV",
        factors=["FRE", "NIT", "WAQ"],
        grade="B",
    ),
    "ENV.POL": SubDomain(
        code="ENV.POL", name="Pollution & Contamination",
        parent_domain="ENV",
        factors=["CHE", "PLA", "TOC"],
        grade="C",
    ),

    # ── Health & Biosafety (6 sub-domains) ──
    "HEA.EPI": SubDomain(
        code="HEA.EPI", name="Epidemics & Pandemics",
        parent_domain="HEA",
        factors=["BAC", "BTE", "EPI", "PAN", "VAC", "VEC", "VIE", "ZOE"],
        grade="A",
    ),
    "HEA.SYS": SubDomain(
        code="HEA.SYS", name="Healthcare Systems",
        parent_domain="HEA",
        factors=["DOC", "EMC", "HEA", "HOS", "ICU", "MAF", "MSC", "PHR", "PUB"],
        grade="A",
    ),
    "HEA.AMR": SubDomain(
        code="HEA.AMR", name="Antimicrobial Resistance",
        parent_domain="HEA",
        factors=["AMR", "ANT", "LAE", "OHS"],  # ARC retired v8.1.0 → merged into AMR
        grade="B",
    ),
    "HEA.NUT": SubDomain(
        code="HEA.NUT", name="Nutrition & Metabolic",
        parent_domain="HEA",
        factors=["CLM", "CMN", "MNH", "NCD", "NUT"],
        grade="B",
    ),
    "HEA.MNT": SubDomain(
        code="HEA.MNT", name="Mental & Occupational Health",
        parent_domain="HEA",
        factors=["MNT", "OCC", "SLH"],
        grade="C",
    ),
    "HEA.SOC": SubDomain(
        code="HEA.SOC", name="Social Determinants",
        parent_domain="HEA",
        factors=["AIH", "FER", "GBV", "HAP", "MSC", "SAI"],
        grade="C",
    ),
}

def get_subdomain_for_factor(code: str) -> Optional[str]:
    """Return the sub-domain code for a given factor, or None."""
    for sd_code, sd in CREF_SUBDOMAINS.items():
        if code in sd.factors:
            return sd_code
    return None

def get_subdomains_for_domain(domain: str) -> Dict[str, SubDomain]:
    """Return all sub-domains for a given parent domain."""
    return {k: v for k, v in CREF_SUBDOMAINS.items()
            if v.parent_domain == domain}

def list_subdomains() -> Dict[str, str]:
    """List all sub-domain codes and names."""
    return {k: v.name for k, v in CREF_SUBDOMAINS.items()}


# ============================================================
# Domain Extension Registry (v0.8, retained)
# ============================================================

_DOMAIN_EXTENSION_REGISTRY: Dict[str, Dict[str, Any]] = {}

def register_domain_codes(domain: str, codes: Dict[str, str],
                          domain_name: str = "") -> None:
    """Register validated extension codes for a domain."""
    for code, name in codes.items():
        if code in CREF_FACTOR_CODES:
            raise ValueError(
                f"Extension code '{code}' collides with core CREF factor.")
        for existing_domain, existing_reg in _DOMAIN_EXTENSION_REGISTRY.items():
            if existing_domain != domain and code in existing_reg.get("codes", {}):
                raise ValueError(
                    f"Extension code '{code}' already registered in domain "
                    f"'{existing_domain}'.")
    if domain not in _DOMAIN_EXTENSION_REGISTRY:
        _DOMAIN_EXTENSION_REGISTRY[domain] = {"name": domain_name or domain, "codes": {}}
    _DOMAIN_EXTENSION_REGISTRY[domain]["codes"].update(codes)

def get_domain_codes(domain: str) -> Dict[str, str]:
    reg = _DOMAIN_EXTENSION_REGISTRY.get(domain, {})
    return reg.get("codes", {})

def list_domains() -> Dict[str, str]:
    return {d: r["name"] for d, r in _DOMAIN_EXTENSION_REGISTRY.items()}

def _is_valid_code(code: str, domains: Optional[List[str]] = None) -> bool:
    if code in CREF_FACTOR_CODES: return True
    if code in LEGACY_CODE_MAP: return True
    if code.startswith("L_"): return True
    if domains:
        for d in domains:
            if code in get_domain_codes(d): return True
    for d, reg in _DOMAIN_EXTENSION_REGISTRY.items():
        if code in reg.get("codes", {}): return True
    return False


# ============================================================
# v0.9: NodeState — quantitative state vector for simulation
# ============================================================

@dataclass
class NodeState:
    """Quantitative state of a factor node for simulation.

    Attributes:
        activation: Float 0-1 indicating activation level (0=dormant, 1=fully active)
        probability: Float 0-1 indicating estimated probability of activation
        severity: Float 0-1 indicating severity once activated
        time_to_activate: Optional delay in time units before activation
        resilience: Float 0-1 indicating capacity to absorb/recover
        observed: Whether this is observed (True) or latent (False)
    """
    activation: float = 0.0
    probability: float = 0.5
    severity: float = 0.5
    time_to_activate: Optional[float] = None
    resilience: float = 0.5
    observed: bool = False

    def __post_init__(self):
        for attr in ('activation', 'probability', 'severity', 'resilience'):
            val = getattr(self, attr)
            if not (0.0 <= val <= 1.0):
                raise ValueError(f"NodeState.{attr} must be in [0, 1], got {val}")

    def to_dict(self) -> Dict:
        d: Dict[str, Any] = {
            "activation": round(self.activation, 3),
            "probability": round(self.probability, 3),
            "severity": round(self.severity, 3),
            "resilience": round(self.resilience, 3),
            "observed": self.observed,
        }
        if self.time_to_activate is not None:
            d["time_to_activate"] = self.time_to_activate
        return d


@dataclass
class EdgeProbability:
    """v0.9: Probabilistic edge weight for simulation.

    Syntax: P[0.85] on an edge means 85% transmission probability.
    Can be combined with cascade weights.
    """
    probability: float = 1.0
    conditional_on: Optional[str] = None  # factor code that conditions this probability

    def __post_init__(self):
        if not (0.0 <= self.probability <= 1.0):
            raise ValueError(
                f"EdgeProbability must be in [0, 1], got {self.probability}")

    def to_dict(self) -> Dict:
        d: Dict[str, Any] = {"probability": round(self.probability, 3)}
        if self.conditional_on:
            d["conditional_on"] = self.conditional_on
        return d


# ============================================================
# v0.9: WHEN/OTHERWISE conditional branching
# ============================================================

@dataclass
class ConditionalBranch:
    """A WHEN/OTHERWISE conditional branch in a pathway.

    Syntax:
      WHEN <condition_expr>:
        <pathway_expr>
      OTHERWISE:
        <pathway_expr>

    condition_expr can reference:
      - Factor codes: WHEN CYB
      - Sub-domain scopes: WHEN STI.AI
      - Activation thresholds: WHEN CYB > 0.7
      - Logical operators: WHEN CYB AND NET
    """
    condition: str
    when_pathway: str       # raw expression for WHEN branch
    otherwise_pathway: Optional[str] = None  # raw expression for OTHERWISE
    condition_type: str = "factor"  # "factor", "subdomain", "threshold", "compound"
    parsed_when: Any = None  # will hold CREFPathway after parsing
    parsed_otherwise: Any = None  # will hold CREFPathway after parsing

    def to_dict(self) -> Dict:
        d: Dict[str, Any] = {
            "condition": self.condition,
            "condition_type": self.condition_type,
            "when_pathway": self.when_pathway,
        }
        if self.otherwise_pathway:
            d["otherwise_pathway"] = self.otherwise_pathway
        if self.parsed_when:
            d["parsed_when"] = self.parsed_when.to_dict()
        if self.parsed_otherwise:
            d["parsed_otherwise"] = self.parsed_otherwise.to_dict()
        return d


# ============================================================
# v0.9: PROC codes — process annotations
# ============================================================

class ProcessCode(Enum):
    """ISO 31000 / NIST RMF / Sendai process phases."""
    SCO = "PROC.SCO"   # Scope — establishing context & boundaries
    IDE = "PROC.IDE"   # Identify — risk identification
    ANA = "PROC.ANA"   # Analyse — risk analysis
    EVA = "PROC.EVA"   # Evaluate — risk evaluation
    TRE = "PROC.TRE"   # Treat — risk treatment / mitigation
    MON = "PROC.MON"   # Monitor — monitoring & review


@dataclass
class ProcessAnnotation:
    """v0.9: Process phase annotation attached to a pathway or node.

    Maps to:
      ISO 31000:2018 Sec.6 (Risk Management Process)
      NIST RMF (SP 800-37 r2)
      Sendai Framework Priority 1-4
    """
    code: ProcessCode
    iso31000_section: Optional[str] = None
    nist_rmf_step: Optional[str] = None
    sendai_priority: Optional[int] = None
    note: Optional[str] = None

    def to_dict(self) -> Dict:
        d: Dict[str, Any] = {"code": self.code.value}
        if self.iso31000_section:
            d["iso31000"] = self.iso31000_section
        if self.nist_rmf_step:
            d["nist_rmf"] = self.nist_rmf_step
        if self.sendai_priority is not None:
            d["sendai_priority"] = self.sendai_priority
        if self.note:
            d["note"] = self.note
        return d


# Process code defaults with framework mappings
PROC_DEFAULTS: Dict[ProcessCode, ProcessAnnotation] = {
    ProcessCode.SCO: ProcessAnnotation(
        code=ProcessCode.SCO, iso31000_section="Sec.6.3",
        nist_rmf_step="Categorize", sendai_priority=1),
    ProcessCode.IDE: ProcessAnnotation(
        code=ProcessCode.IDE, iso31000_section="Sec.6.4.2",
        nist_rmf_step="Identify", sendai_priority=1),
    ProcessCode.ANA: ProcessAnnotation(
        code=ProcessCode.ANA, iso31000_section="Sec.6.4.3",
        nist_rmf_step="Assess", sendai_priority=2),
    ProcessCode.EVA: ProcessAnnotation(
        code=ProcessCode.EVA, iso31000_section="Sec.6.4.4",
        nist_rmf_step="Authorize", sendai_priority=2),
    ProcessCode.TRE: ProcessAnnotation(
        code=ProcessCode.TRE, iso31000_section="Sec.6.5",
        nist_rmf_step="Implement", sendai_priority=3),
    ProcessCode.MON: ProcessAnnotation(
        code=ProcessCode.MON, iso31000_section="Sec.6.6",
        nist_rmf_step="Monitor", sendai_priority=4),
}


# ============================================================
# Compliance validation (v0.9 — extended with sub-domain checks)
# ============================================================

def validate_cref_compliance(pathways: List = None,
                             document = None) -> Dict[str, Any]:
    """Validate CREF compliance of parsed pathways."""
    report = {
        "compliant": True,
        "core_codes_used": set(),
        "extension_codes_used": set(),
        "local_codes_used": set(),
        "unknown_codes": set(),
        "legacy_codes_used": {},
        "subdomain_coverage": {},
        "warnings": [],
    }

    sources = []
    if document and hasattr(document, 'pathways'):
        sources = document.pathways
    elif pathways:
        sources = pathways

    for pw in sources:
        for code in pw.nodes:
            if code in CREF_FACTOR_CODES:
                report["core_codes_used"].add(code)
                sd = get_subdomain_for_factor(code)
                if sd:
                    report["subdomain_coverage"].setdefault(sd, set()).add(code)
            elif code in LEGACY_CODE_MAP:
                new = LEGACY_CODE_MAP[code]
                report["legacy_codes_used"][code] = new
                report["warnings"].append(
                    f"Legacy code '{code}' should be updated to '{new}'")
            elif code.startswith("L_"):
                report["local_codes_used"].add(code)
                report["warnings"].append(
                    f"Local code '{code}' is not CREF-validated")
            elif _is_valid_code(code):
                report["extension_codes_used"].add(code)
            else:
                report["unknown_codes"].add(code)
                report["compliant"] = False

    if report["legacy_codes_used"]:
        report["warnings"].append(
            f"{len(report['legacy_codes_used'])} legacy codes should be updated")
    if report["local_codes_used"]:
        report["warnings"].append(
            "Local codes present — not CREF-compliant for publication")

    return report


# ============================================================
# Enumerations (unchanged from v0.7)
# ============================================================

class CascadeFunction(Enum):
    TRIGGER = "\u22a4"
    AMPLIFIER = "\u00d7"
    DAMPENER = "\u22a3"
    CONSTRAINT = "\u22a2"
    ABSORBER = "\u229e"

class ConfidenceTier(Enum):
    FACTUAL = "\u24bb"
    MODELLED = "\u24c2"
    ESTIMATED = "\u24ba"
    ILLUSTRATIVE = "\u24be"
    SPECULATIVE = "\u24c8"
    HYPOTHETICAL = "\u24bd"

class FactorType(Enum):
    MATERIAL = "\u25c6"
    EPISTEMIC = "\u25c7"
    MATERIAL_LEGACY = "(M)"
    EPISTEMIC_LEGACY = "(E)"

EpistemicTier = FactorType

class IntentLevel(Enum):
    DELIBERATE = "\u27e8D\u27e9"
    INSTRUMENTAL = "\u27e8I\u27e9"
    NEGLIGENT = "\u27e8N\u27e9"
    EMERGENT = "\u27e8E\u27e9"
    ARTIFACTUAL = "\u27e8A\u27e9"

class ValueAtStake(Enum):
    TANGIBLE = "\u25fc"
    INTANGIBLE = "\u25fb"
    DUAL = "\u25fc\u25fb"

class InterventionCost(Enum):
    LOW = "\u2081"
    MEDIUM = "\u2082"
    HIGH = "\u2083"

class CouplingStrength(Enum):
    STANDARD = "\u2192"
    STRONG = "\u21d2"
    WEAK = "~>"
    AMPLIFIER = "\u00d7"
    DAMPENER = "\u22a3"

class Velocity(Enum):
    FAST = "(f)"
    SLOW = "(s)"
    THRESHOLD = "(t)"

class Jurisdiction(Enum):
    EU = "@[EU]"
    US = "@[US]"
    UK = "@[UK]"
    CN = "@[CN]"
    GLOBAL = "@[Global]"
    UN = "@[UN]"
    NATO = "@[NATO]"
    ASEAN = "@[ASEAN]"


# ============================================================
# Comparison operators (v0.8, retained)
# ============================================================

class ComparisonOp(Enum):
    GT = ">"
    LT = "<"
    EQ = "=="
    GTE = ">="
    LTE = "<="


@dataclass
class PathwayComparison:
    left: str
    op: ComparisonOp
    right: str
    result: Optional[bool] = None
    left_score: Optional[float] = None
    right_score: Optional[float] = None
    method: str = "structural"

    def to_dict(self) -> Dict:
        d: Dict[str, Any] = {
            "left": self.left, "op": self.op.value, "right": self.right,
            "method": self.method,
        }
        if self.result is not None: d["result"] = self.result
        if self.left_score is not None: d["left_score"] = round(self.left_score, 2)
        if self.right_score is not None: d["right_score"] = round(self.right_score, 2)
        return d


def _pathway_severity_score(pw) -> float:
    composites = []
    for node in pw.nodes.values():
        if node.weight and node.weight.composite is not None:
            composites.append(node.weight.composite)
    if composites:
        return sum(composites) / len(composites)
    n_nodes = len(pw.nodes)
    n_edges = len(pw.edges)
    n_feedback = len(pw.feedback_pairs)
    return n_nodes * 10 + n_edges * 5 + n_feedback * 20


# ============================================================
# Data structures
# ============================================================

@dataclass
class CascadeWeight:
    impact: Optional[float] = None
    cascade_potential: Optional[float] = None
    likelihood: Optional[float] = None
    velocity_score: Optional[float] = None
    composite: Optional[float] = None
    transmission: Optional[float] = None

    def compute_composite(self) -> Optional[float]:
        if all(v is not None for v in [self.impact, self.cascade_potential,
                                        self.likelihood, self.velocity_score]):
            self.composite = (
                self.impact * 0.35 +
                self.cascade_potential * 0.35 +
                self.likelihood * 0.20 +
                self.velocity_score * 0.10
            ) * 10
            return self.composite
        return self.composite

    def to_dict(self) -> Dict:
        d: Dict[str, Any] = {}
        if self.impact is not None: d["impact"] = self.impact
        if self.cascade_potential is not None: d["cascade_potential"] = self.cascade_potential
        if self.likelihood is not None: d["likelihood"] = self.likelihood
        if self.velocity_score is not None: d["velocity_score"] = self.velocity_score
        if self.composite is not None: d["composite"] = round(self.composite, 1)
        if self.transmission is not None: d["transmission"] = self.transmission
        return d


@dataclass
class TemporalAnnotation:
    delay: Optional[str] = None
    duration: Optional[str] = None
    simultaneous: bool = False
    sequence: Optional[int] = None

    def to_dict(self) -> Dict:
        d: Dict[str, Any] = {}
        if self.delay: d["delay"] = self.delay
        if self.duration: d["duration"] = self.duration
        if self.simultaneous: d["simultaneous"] = True
        if self.sequence is not None: d["sequence"] = self.sequence
        return d

    def parse_to_seconds(self, value: str) -> Optional[float]:
        import re as _re
        m = _re.match(r'^([0-9.]+)\s*(s|m|h|d|w|mo|y)$', value)
        if not m: return None
        n = float(m.group(1))
        unit = m.group(2)
        multipliers = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400,
                       'w': 604800, 'mo': 2592000, 'y': 31536000}
        return n * multipliers.get(unit, 1)


@dataclass
class CREFNode:
    factor_code: str
    function: Optional[CascadeFunction] = None
    confidence: Optional[ConfidenceTier] = None
    factor_type: Optional[FactorType] = None
    actor_constellation: Optional[List[Tuple[str, IntentLevel]]] = None
    value: Optional[ValueAtStake] = None
    cost: Optional[InterventionCost] = None
    coordination: Optional[List[str]] = None
    jurisdiction: Optional[Jurisdiction] = None
    negated: bool = False
    weight: Optional[CascadeWeight] = None
    state: Optional[NodeState] = None           # v0.9
    process: Optional[ProcessAnnotation] = None  # v0.9
    functions_seen: List[str] = field(default_factory=list)
    tiers_seen: List[str] = field(default_factory=list)

    @property
    def tier(self) -> Optional[FactorType]:
        return self.factor_type

    @tier.setter
    def tier(self, val):
        self.factor_type = val

    @property
    def subdomain(self) -> Optional[str]:
        """v0.9: Return the sub-domain code for this factor."""
        return get_subdomain_for_factor(self.factor_code)

    @property
    def properties(self) -> Dict:
        p: Dict[str, Any] = {"factor_code": self.factor_code}
        if self.function:
            p["function"] = self.function.name
            p["function_symbol"] = self.function.value
        if self.confidence:
            p["confidence"] = self.confidence.name
            p["confidence_symbol"] = self.confidence.value
        if self.factor_type:
            p["factor_type"] = ("MATERIAL" if "MATERIAL" in self.factor_type.name
                                else "EPISTEMIC")
            p["tier"] = p["factor_type"]
        if self.actor_constellation:
            p["actors"] = [
                {"name": name, "intent": intent.name, "intent_symbol": intent.value}
                for name, intent in self.actor_constellation
            ]
        if self.value: p["value"] = self.value.name
        if self.cost: p["cost"] = self.cost.name
        if self.coordination: p["coordination_actors"] = self.coordination
        if self.jurisdiction:
            p["jurisdiction"] = self.jurisdiction.name
            p["jurisdiction_marker"] = self.jurisdiction.value
        if self.negated: p["negated"] = True
        if self.weight: p["weight"] = self.weight.to_dict()
        if self.state: p["state"] = self.state.to_dict()
        if self.process: p["process"] = self.process.to_dict()
        sd = self.subdomain
        if sd: p["subdomain"] = sd
        return p


@dataclass
class CREFEdge:
    source: str
    target: str
    strength: CouplingStrength = CouplingStrength.STANDARD
    velocity: Optional[Velocity] = None
    feedback: bool = False
    bidirectional: bool = False
    mediator: Optional[str] = None
    threshold_param: Optional[str] = None
    condition: Optional[str] = None
    dampening_target: Optional[str] = None
    weight: Optional[CascadeWeight] = None
    temporal: Optional[TemporalAnnotation] = None
    edge_probability: Optional[EdgeProbability] = None  # v0.9

    @property
    def properties(self) -> Dict:
        p: Dict[str, Any] = {
            "strength": self.strength.name,
            "strength_symbol": self.strength.value,
        }
        if self.velocity: p["velocity"] = self.velocity.name; p["velocity_symbol"] = self.velocity.value
        if self.feedback: p["feedback"] = True
        if self.bidirectional: p["bidirectional"] = True
        if self.mediator: p["mediator_amplifier"] = self.mediator
        if self.threshold_param: p["threshold"] = self.threshold_param
        if self.condition: p["condition"] = self.condition
        if self.dampening_target: p["dampening_target"] = self.dampening_target
        if self.weight: p["weight"] = self.weight.to_dict()
        if self.temporal: p["temporal"] = self.temporal.to_dict()
        if self.edge_probability: p["edge_probability"] = self.edge_probability.to_dict()
        return p


@dataclass
class CREFPathway:
    raw_expression: str
    name: Optional[str] = None
    nodes: Dict[str, CREFNode] = field(default_factory=dict)
    edges: List[CREFEdge] = field(default_factory=list)
    feedback_pairs: List[Tuple[str, str]] = field(default_factory=list)
    conditionals: List[ConditionalBranch] = field(default_factory=list)  # v0.9
    process_phase: Optional[ProcessAnnotation] = None                    # v0.9
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    @property
    def severity_score(self) -> float:
        return _pathway_severity_score(self)

    def to_dict(self) -> Dict:
        d = {
            "expression": self.raw_expression,
            "nodes": {k: v.properties for k, v in self.nodes.items()},
            "edges": [{"source": e.source, "target": e.target, **e.properties}
                      for e in self.edges],
            "feedback_pairs": self.feedback_pairs,
            "warnings": self.warnings,
            "errors": self.errors,
        }
        if self.name: d["name"] = self.name
        if self.conditionals:
            d["conditionals"] = [c.to_dict() for c in self.conditionals]
        if self.process_phase:
            d["process_phase"] = self.process_phase.to_dict()
        return d

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def summary(self) -> str:
        lines = [
            f"Pathway: {self.raw_expression}",
            f"Nodes: {len(self.nodes)} | Edges: {len(self.edges)} "
            f"| Feedback: {len(self.feedback_pairs)}",
        ]
        if self.name: lines.insert(0, f"Name: ${self.name}")
        if self.warnings: lines.append(f"Warnings: {'; '.join(self.warnings)}")
        if self.errors: lines.append(f"ERRORS: {'; '.join(self.errors)}")
        for code, node in self.nodes.items():
            lines.append(f"  {code}: {node.properties}")
        for edge in self.edges:
            vel = f"({edge.velocity.name[0].lower()})" if edge.velocity else ""
            fb = " [FB]" if edge.feedback else ""
            prob = f" P[{edge.edge_probability.probability}]" if edge.edge_probability else ""
            lines.append(f"  {edge.source} {edge.strength.value}{vel}{prob} {edge.target}{fb}")
        return "\n".join(lines)


@dataclass
class CREFDocument:
    raw_input: str
    pathways: List[CREFPathway] = field(default_factory=list)
    variables: Dict[str, CREFPathway] = field(default_factory=dict)
    comparisons: List[PathwayComparison] = field(default_factory=list)
    conditionals: List[ConditionalBranch] = field(default_factory=list)  # v0.9
    errors: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0 and all(p.is_valid for p in self.pathways)

    def to_dict(self) -> Dict:
        d = {
            "pathways": [p.to_dict() for p in self.pathways],
            "variables": list(self.variables.keys()),
            "errors": self.errors,
        }
        if self.comparisons:
            d["comparisons"] = [c.to_dict() for c in self.comparisons]
        if self.conditionals:
            d["conditionals"] = [c.to_dict() for c in self.conditionals]
        return d

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


# ============================================================
# Error message helpers
# ============================================================

_COMMON_FIXES = {
    'x': 'Did you mean × (multiplication sign, U+00D7) for Amplifier?',
    'X': 'Did you mean × (multiplication sign, U+00D7) for Amplifier?',
    '->': 'Did you mean → (rightwards arrow, U+2192)?',
    '=>': 'Did you mean ⇒ (double rightwards arrow, U+21D2)?',
    '<->': 'Did you mean ⟺ (long double arrow, U+27FA) for bidirectional feedback?',
    '|->': 'Did you mean ⊢ (right tack, U+22A2) for Constraint?',
    '-|': 'Did you mean ⊣ (left tack, U+22A3) for Dampener?',
    '#': 'Did you mean ‡ (double dagger) followed by [actors] for governance coordination?',
}

def _suggest_fix(char: str, pos: int) -> str:
    base = f"Unrecognized token at position {pos}: '{char}' (U+{ord(char):04X})"
    if char in _COMMON_FIXES:
        return f"{base}. {_COMMON_FIXES[char]}"
    if char == '(':
        return f"{base}. Parentheses are used for velocity (f)/(s)/(t), confidence, or factor type (M)/(E)."
    if char == '{':
        return f"{base}. Curly braces for actor constellations: {{ACTOR⟨D⟩}}."
    if char == '$':
        return f"{base}. $ for named pathway variables: $name = EXPR."
    return base


# ============================================================
# Parser v0.9
# ============================================================

class CREFParser:
    """
    Rule-based deterministic parser for CREF cascade pathway expressions.

    v0.9 additions over v0.8:
    - AIF legacy map fix (AIF is factor #213, not alias for LLM)
    - 37 sub-domain registry
    - WHEN/OTHERWISE conditional branching
    - NodeState + P[0-1] edge probability
    - PROC code annotations
    - Standard library pathway templates
    """

    VELOCITY_RE = re.compile(r'\(\s*([fst])\s*\)')
    FACTOR_RE = re.compile(FACTOR_CODE_PATTERN)
    FEEDBACK_RE = re.compile(
        r'(' + FACTOR_CODE_PATTERN + r')\s*\u27f2\s*(' + FACTOR_CODE_PATTERN + r')')
    COORDINATION_RE = re.compile(r'\u2021\s*\[([^\]]+)\]')
    BIDIR_FEEDBACK_RE = re.compile(
        r'(' + FACTOR_CODE_PATTERN + r')\s*\u27fa\s*(' + FACTOR_CODE_PATTERN + r')')
    MEDIATED_AMP_RE = re.compile(
        r'\u2192\s*\(\s*(' + FACTOR_CODE_PATTERN + r')\s*\+\s*\)')
    THRESHOLD_PARAM_RE = re.compile(
        r'\u2192\s*\(\s*t\s*>\s*([^)]+?)\s*\)')
    CONDITIONAL_RE = re.compile(
        r'\|\s*(' + FACTOR_CODE_PATTERN + r')')
    DAMPENING_INDUCED_RE = re.compile(
        r'\[\s*(' + FACTOR_CODE_PATTERN + r')\s*-\s*\]')
    ACTOR_CONSTELLATION_RE = re.compile(r'\{([^}]+)\}')
    ACTOR_ENTRY_RE = re.compile(
        r'([A-Za-z_][A-Za-z0-9_]*)\s*\u27e8\s*([DINEA])\s*\u27e9')
    CONFIDENCE_PATTERNS = [
        (r'\u24bb', ConfidenceTier.FACTUAL),
        (r'\u24c2', ConfidenceTier.MODELLED),
        (r'\u24ba', ConfidenceTier.ESTIMATED),
        (r'\u24be', ConfidenceTier.ILLUSTRATIVE),
        (r'\u24c8', ConfidenceTier.SPECULATIVE),
        (r'\u24bd', ConfidenceTier.HYPOTHETICAL),
        (r'\(\s*F\s*\)', ConfidenceTier.FACTUAL),
        (r'\(\s*Mod\s*\)', ConfidenceTier.MODELLED),
        (r'\(\s*Est\s*\)', ConfidenceTier.ESTIMATED),
        (r'\(\s*I\s*\)', ConfidenceTier.ILLUSTRATIVE),
        (r'\(\s*S\s*\)', ConfidenceTier.SPECULATIVE),
        (r'\(\s*H\s*\)', ConfidenceTier.HYPOTHETICAL),
    ]
    JURISDICTION_RE = re.compile(r'@\[([A-Za-z]+)\]')
    JURISDICTION_MAP = {
        'EU': Jurisdiction.EU, 'US': Jurisdiction.US, 'UK': Jurisdiction.UK,
        'CN': Jurisdiction.CN, 'Global': Jurisdiction.GLOBAL, 'UN': Jurisdiction.UN,
        'NATO': Jurisdiction.NATO, 'ASEAN': Jurisdiction.ASEAN,
    }
    NEGATION_RE = re.compile(r'\u00ac(' + FACTOR_CODE_PATTERN + r')')
    VARIABLE_DEF_RE = re.compile(r'\$([A-Za-z_][A-Za-z0-9_]*)\s*=\s*')
    VARIABLE_REF_RE = re.compile(r'\$([A-Za-z_][A-Za-z0-9_]*)')
    NODE_WEIGHT_FULL_RE = re.compile(
        r'W\[\s*I\s*:\s*([0-9.]+)\s*,\s*C\s*:\s*([0-9.]+)\s*,'
        r'\s*L\s*:\s*([0-9.]+)\s*,\s*V\s*:\s*([0-9.]+)\s*\]')
    NODE_WEIGHT_SHORT_RE = re.compile(r'W\[\s*([0-9.]+)\s*\]')
    EDGE_WEIGHT_RE = re.compile(r'w\[\s*([0-9.]+)\s*\]')
    TEMPORAL_DELAY_RE = re.compile(
        r'\(\s*d\s*:\s*([0-9.]+\s*(?:s|m|h|d|w|mo|y))\s*\)')
    TEMPORAL_DURATION_RE = re.compile(
        r'\(\s*dur\s*:\s*([0-9.]+\s*(?:s|m|h|d|w|mo|y))\s*\)')
    TEMPORAL_SIMUL_RE = re.compile(r'\(\s*\|\|\s*\)')
    TEMPORAL_SEQ_RE = re.compile(r'\(\s*seq\s*:\s*([0-9]+)\s*\)')
    COMPARISON_RE = re.compile(
        r'\$([A-Za-z_][A-Za-z0-9_]*)\s*(>=|<=|==|>|<)\s*\$([A-Za-z_][A-Za-z0-9_]*)')

    # v0.9: New regex patterns
    EDGE_PROB_RE = re.compile(r'P\[\s*([0-9.]+)\s*\]')
    NODE_STATE_RE = re.compile(
        r'S\[\s*a\s*:\s*([0-9.]+)\s*(?:,\s*p\s*:\s*([0-9.]+))?\s*'
        r'(?:,\s*s\s*:\s*([0-9.]+))?\s*(?:,\s*r\s*:\s*([0-9.]+))?\s*\]')
    WHEN_RE = re.compile(
        r'WHEN\s+(.+?):\s*\n?\s*(.+?)(?:\s*OTHERWISE:\s*\n?\s*(.+?))?(?:;|$)',
        re.DOTALL)
    PROC_RE = re.compile(r'PROC\.([A-Z]{3})')

    # v0.9.2: Factor set pattern for confluence/bifurcation
    # {SUP, FIN} = set of factors at a junction point
    # Distinguishable from actor constellations because actors have lowercase + ⟨⟩
    FACTOR_SET_RE = re.compile(
        r'\{\s*([A-Z]{2,4}(?:\s*,\s*[A-Z]{2,4})*)\s*\}')

    def __init__(self, strict: bool = True, domains: Optional[List[str]] = None):
        self.strict = strict
        self.domains = domains or []

    # ── Multi-pathway parsing (extended v0.9.2 with junction expansion) ──

    def parse_multi(self, text: str) -> CREFDocument:
        doc = CREFDocument(raw_input=text)

        # v0.9.2: Expand junction syntax {A, B} into multi-pathway segments
        text = self._expand_junctions(text)

        # v0.9: Extract WHEN/OTHERWISE blocks before segment splitting
        text, when_blocks = self._extract_when_blocks(text, doc)

        segments = self._split_segments(text)
        variables: Dict[str, str] = {}

        for seg in segments:
            seg = seg.strip()
            if not seg:
                continue

            # v0.8: Check for comparison expression
            m_cmp = self.COMPARISON_RE.match(seg)
            if m_cmp:
                left_name = m_cmp.group(1)
                op_str = m_cmp.group(2)
                right_name = m_cmp.group(3)
                op_map = {">": ComparisonOp.GT, "<": ComparisonOp.LT,
                          "==": ComparisonOp.EQ, ">=": ComparisonOp.GTE,
                          "<=": ComparisonOp.LTE}
                cmp = PathwayComparison(
                    left=left_name, op=op_map[op_str], right=right_name)
                if left_name in doc.variables and right_name in doc.variables:
                    left_pw = doc.variables[left_name]
                    right_pw = doc.variables[right_name]
                    ls = _pathway_severity_score(left_pw)
                    rs = _pathway_severity_score(right_pw)
                    cmp.left_score = ls
                    cmp.right_score = rs
                    cmp.method = "composite" if any(
                        n.weight and n.weight.composite is not None
                        for n in left_pw.nodes.values()) else "structural"
                    eval_map = {
                        ComparisonOp.GT: ls > rs, ComparisonOp.LT: ls < rs,
                        ComparisonOp.EQ: abs(ls - rs) < 0.01,
                        ComparisonOp.GTE: ls >= rs, ComparisonOp.LTE: ls <= rs,
                    }
                    cmp.result = eval_map[cmp.op]
                else:
                    if left_name not in doc.variables:
                        doc.errors.append(f"Comparison: undefined variable ${left_name}")
                    if right_name not in doc.variables:
                        doc.errors.append(f"Comparison: undefined variable ${right_name}")
                doc.comparisons.append(cmp)
                continue

            # Variable definition
            m = self.VARIABLE_DEF_RE.match(seg)
            if m:
                var_name = m.group(1)
                var_expr = seg[m.end():].strip()
                var_expr = self._expand_variables(var_expr, variables, doc)
                variables[var_name] = var_expr
                pw = self.parse(var_expr)
                pw.name = var_name
                doc.pathways.append(pw)
                doc.variables[var_name] = pw
                continue

            # Expand variable references
            expanded = self._expand_variables(seg, variables, doc)
            pw = self.parse(expanded)
            doc.pathways.append(pw)

        return doc

    def _extract_when_blocks(self, text: str,
                             doc: CREFDocument) -> Tuple[str, List[ConditionalBranch]]:
        """v0.9: Extract WHEN/OTHERWISE blocks from text."""
        blocks = []
        for m in self.WHEN_RE.finditer(text):
            condition = m.group(1).strip()
            when_expr = m.group(2).strip()
            otherwise_expr = m.group(3).strip() if m.group(3) else None

            # Determine condition type
            cond_type = "factor"
            if "." in condition and any(
                    condition.startswith(d) for d in ["STI", "GOV", "ECO", "SOC", "ENV", "HEA"]):
                cond_type = "subdomain"
            elif any(op in condition for op in [">", "<", ">=", "<=", "=="]):
                cond_type = "threshold"
            elif any(kw in condition for kw in [" AND ", " OR ", " NOT "]):
                cond_type = "compound"

            branch = ConditionalBranch(
                condition=condition,
                when_pathway=when_expr,
                otherwise_pathway=otherwise_expr,
                condition_type=cond_type,
            )

            # Parse the branch pathways
            branch.parsed_when = self.parse(when_expr)
            if otherwise_expr:
                branch.parsed_otherwise = self.parse(otherwise_expr)

            blocks.append(branch)
            doc.conditionals.append(branch)

        # Remove WHEN blocks from text for further processing
        clean = self.WHEN_RE.sub('', text)
        return clean, blocks

    def _split_segments(self, text: str) -> List[str]:
        segments = []
        depth = 0
        current = []
        for ch in text:
            if ch in ('{', '(', '['):
                depth += 1; current.append(ch)
            elif ch in ('}', ')', ']'):
                depth = max(0, depth - 1); current.append(ch)
            elif ch == ';' and depth == 0:
                segments.append(''.join(current)); current = []
            else:
                current.append(ch)
        if current:
            segments.append(''.join(current))
        return segments

    def _expand_variables(self, expr, variables, doc):
        def replacer(m):
            name = m.group(1)
            if name in variables: return variables[name]
            doc.errors.append(f"Undefined variable: ${name}")
            return m.group(0)
        return self.VARIABLE_REF_RE.sub(replacer, expr)

    def _expand_junctions(self, text: str) -> str:
        """v0.9.2: Expand junction syntax into multi-pathway segments.

        Three junction types:
        1. Bifurcation:  A -> {B, C}         =>  A -> B; A -> C
        2. Confluence:   {A, B} -> C         =>  A -> C; B -> C  (OR: either suffices)
        3. Transit:      {A, B} -> C -> {D, E}  => expanded as 2 then 1

        AND/OR semantics (CEB v8.1.0 proposal):
        - {A, B}  or  {A | B}  = OR-confluence (default): either A or B alone
          can trigger the target. Independent convergence.
        - {A & B}  = AND-confluence: both A AND B must co-occur to trigger
          the target. Compounding pattern (M.CMP modality).

        For OR-confluence, expansion is: A -> C; B -> C (two independent edges).
        For AND-confluence, expansion creates a compound node annotation:
          A -> C; B -> C with metadata marking C as requiring co-activation.

        Bifurcation is always OR (one source, multiple independent targets).
        """
        # Normalise explicit OR: {A | B} -> {A, B}
        text = re.sub(r'\{\s*([A-Z]{2,4})\s*\|\s*([A-Z]{2,4})', r'{\1, \2', text)

        # Track AND-confluence pairs for metadata
        self._and_confluences: List[Tuple[List[str], str]] = []

        # Extract AND-confluences: {A & B} -> TARGET
        AND_CONFLUX_RE = re.compile(
            r'\{\s*([A-Z]{2,4}(?:\s*&\s*[A-Z]{2,4})+)\s*\}\s*'
            r'(\u2192|\u21d2|~>)\s*'
            r'(\b[A-Z]{2,4}\b)'
        )
        for m in AND_CONFLUX_RE.finditer(text):
            sources = [s.strip() for s in m.group(1).split('&')]
            target = m.group(3)
            self._and_confluences.append((sources, target))

        # Replace AND-confluences with expanded edges (same as OR structurally,
        # but metadata marks them as requiring co-activation)
        def expand_and(m):
            sources = [s.strip() for s in m.group(1).split('&')]
            coupling = m.group(2)
            target = m.group(3)
            return '; '.join(f"{s} {coupling} {target}" for s in sources)

        text = AND_CONFLUX_RE.sub(expand_and, text)

        # Standard OR-confluence and bifurcation expansion
        BIFURC_RE = re.compile(
            r'(\b[A-Z]{2,4}\b)\s*'
            r'(\u2192(?:\s*\([fst]\))?|\u21d2(?:\s*\([fst]\))?|~>(?:\s*\([fst]\))?|'
            r'\u00d7\s*\([fst]\)|'
            r'\u22a3\s*\([fst]\))'
            r'\s*\{\s*([A-Z]{2,4}(?:\s*,\s*[A-Z]{2,4})*)\s*\}'
        )

        CONFLUX_RE = re.compile(
            r'\{\s*([A-Z]{2,4}(?:\s*,\s*[A-Z]{2,4})*)\s*\}\s*'
            r'(\u2192|\u21d2|~>)\s*'
            r'(\b[A-Z]{2,4}\b)'
        )

        max_iterations = 20
        for _ in range(max_iterations):
            m = BIFURC_RE.search(text)
            if m:
                source = m.group(1)
                coupling = m.group(2)
                targets = [t.strip() for t in m.group(3).split(',')]
                expanded = '; '.join(f"{source} {coupling} {t}" for t in targets)
                text = text[:m.start()] + expanded + text[m.end():]
                continue

            m = CONFLUX_RE.search(text)
            if m:
                sources = [s.strip() for s in m.group(1).split(',')]
                coupling = m.group(2)
                target = m.group(3)
                expanded = '; '.join(f"{s} {coupling} {target}" for s in sources)
                text = text[:m.start()] + expanded + text[m.end():]
                continue

            break

        return text

    # ── Single pathway parsing (extended v0.9) ──

    def parse(self, expression: str) -> CREFPathway:
        pw = CREFPathway(raw_expression=expression)

        # v0.9: Extract PROC annotations
        expr, proc_phase = self._extract_proc(expression, pw)

        # v0.9: Extract edge probabilities
        expr, edge_probs = self._extract_edge_probabilities(expr)

        # v0.9: Extract node states
        expr, node_states = self._extract_node_states(expr)

        expr, coord_positions = self._extract_coordination(expr)
        expr, bidir_pairs = self._extract_bidirectional(expr)
        expr, dampening_targets = self._extract_dampening(expr)
        expr, actor_constellations = self._extract_actors(expr)
        expr, jurisdictions = self._extract_jurisdictions(expr)
        expr, negations = self._extract_negations(expr)
        expr, node_weights, edge_weights = self._extract_weights(expr)
        expr, conditionals = self._extract_conditionals(expr)
        expr, feedback_pairs = self._extract_feedback(expr)
        tokens = self._tokenize(expr, pw)

        # v0.9: Apply legacy code resolution (AIF no longer remapped)
        for t in tokens:
            if t['type'] == 'node':
                resolved, warn = _resolve_legacy_code(t['factor_code'])
                if warn:
                    pw.warnings.append(warn)
                if resolved != t['factor_code']:
                    t['factor_code'] = resolved

        self._build_graph(tokens, pw)
        self._attach_coordination_positional(coord_positions, tokens, pw)
        self._add_feedback(feedback_pairs, pw)
        self._add_bidirectional(bidir_pairs, pw)
        self._attach_conditionals(conditionals, pw)
        self._attach_dampening(dampening_targets, pw)
        self._attach_actors(actor_constellations, tokens, pw)
        self._attach_jurisdictions(jurisdictions, tokens, pw)
        self._attach_negations(negations, pw)
        self._attach_weights(node_weights, edge_weights, tokens, pw)

        # v0.9: Attach node states
        self._attach_node_states(node_states, tokens, pw)

        # v0.9: Attach edge probabilities
        self._attach_edge_probabilities(edge_probs, pw)

        # v0.9: Set process phase
        if proc_phase:
            pw.process_phase = proc_phase

        self._validate(pw)

        return pw

    # ── v0.9 extraction phases ──

    def _extract_proc(self, expr: str,
                      pw: CREFPathway) -> Tuple[str, Optional[ProcessAnnotation]]:
        """Extract PROC.XXX annotations."""
        m = self.PROC_RE.search(expr)
        if m:
            code_str = m.group(1)
            try:
                proc_code = ProcessCode[code_str]
                annotation = ProcessAnnotation(
                    code=proc_code,
                    **{k: v for k, v in PROC_DEFAULTS[proc_code].__dict__.items()
                       if k != 'code'}
                )
                return self.PROC_RE.sub('', expr), annotation
            except KeyError:
                pw.warnings.append(f"Unknown PROC code: PROC.{code_str}")
        return expr, None

    def _extract_edge_probabilities(self, expr: str) -> Tuple[str, List[Tuple[int, EdgeProbability]]]:
        """Extract P[0.85] edge probability annotations."""
        probs = []
        for m in self.EDGE_PROB_RE.finditer(expr):
            try:
                p = float(m.group(1))
                probs.append((m.start(), EdgeProbability(probability=p)))
            except ValueError:
                pass
        return self.EDGE_PROB_RE.sub('', expr), probs

    def _extract_node_states(self, expr: str) -> Tuple[str, List[Tuple[int, NodeState]]]:
        """Extract S[a:0.8, p:0.9, s:0.7, r:0.3] node state annotations."""
        states = []
        for m in self.NODE_STATE_RE.finditer(expr):
            try:
                a = float(m.group(1))
                p = float(m.group(2)) if m.group(2) else 0.5
                s = float(m.group(3)) if m.group(3) else 0.5
                r = float(m.group(4)) if m.group(4) else 0.5
                states.append((m.start(), NodeState(
                    activation=a, probability=p, severity=s, resilience=r)))
            except (ValueError, TypeError):
                pass
        return self.NODE_STATE_RE.sub('', expr), states

    def _attach_node_states(self, node_states, tokens, pw):
        """Attach NodeState objects to nearest preceding node."""
        if not node_states or not tokens:
            return
        node_positions = [(t['start'], t['factor_code']) for t in tokens if t['type'] == 'node']
        for s_pos, state in node_states:
            best_code = None
            best_dist = float('inf')
            for npos, ncode in node_positions:
                if npos <= s_pos and (s_pos - npos) < best_dist:
                    best_dist = s_pos - npos
                    best_code = ncode
            if best_code and best_code in pw.nodes:
                pw.nodes[best_code].state = state

    def _attach_edge_probabilities(self, edge_probs, pw):
        """Attach EdgeProbability objects to edges."""
        if not edge_probs or not pw.edges:
            return
        # Simple heuristic: assign to edges in order
        for i, (_, prob) in enumerate(edge_probs):
            if i < len(pw.edges):
                pw.edges[i].edge_probability = prob

    # ── Extraction phases (unchanged from v0.7/v0.8) ──

    def _extract_coordination(self, expr):
        results = []
        for m in self.COORDINATION_RE.finditer(expr):
            actors = [a.strip() for a in m.group(1).split(',')]
            results.append((m.start(), actors))
        return self.COORDINATION_RE.sub('', expr), results

    def _extract_feedback(self, expr):
        pairs = [(m.group(1), m.group(2)) for m in self.FEEDBACK_RE.finditer(expr)]
        clean = self.FEEDBACK_RE.sub(lambda m: m.group(1), expr)
        return clean.replace('\u27f2', ' '), pairs

    def _extract_bidirectional(self, expr):
        pairs = [(m.group(1), m.group(2)) for m in self.BIDIR_FEEDBACK_RE.finditer(expr)]
        clean = self.BIDIR_FEEDBACK_RE.sub(
            lambda m: f"{m.group(1)} \u2192 {m.group(2)}", expr)
        return clean, pairs

    def _extract_dampening(self, expr):
        targets = [(m.start(), m.group(1)) for m in self.DAMPENING_INDUCED_RE.finditer(expr)]
        return self.DAMPENING_INDUCED_RE.sub(lambda m: m.group(1), expr), targets

    def _extract_conditionals(self, expr):
        conds = [(m.start(), m.group(1)) for m in self.CONDITIONAL_RE.finditer(expr)]
        return self.CONDITIONAL_RE.sub('', expr), conds

    def _extract_actors(self, expr):
        INTENT_MAP = {
            'D': IntentLevel.DELIBERATE, 'I': IntentLevel.INSTRUMENTAL,
            'N': IntentLevel.NEGLIGENT, 'E': IntentLevel.EMERGENT,
            'A': IntentLevel.ARTIFACTUAL,
        }
        results = []
        for m in self.ACTOR_CONSTELLATION_RE.finditer(expr):
            inner = m.group(1)
            actors = []
            for am in self.ACTOR_ENTRY_RE.finditer(inner):
                actors.append((am.group(1), INTENT_MAP.get(am.group(2), IntentLevel.EMERGENT)))
            if actors: results.append((m.start(), actors))
        return self.ACTOR_CONSTELLATION_RE.sub('', expr), results

    def _extract_jurisdictions(self, expr):
        results = []
        for m in self.JURISDICTION_RE.finditer(expr):
            jur = self.JURISDICTION_MAP.get(m.group(1))
            results.append((m.start(), jur if jur else m.group(1)))
        return self.JURISDICTION_RE.sub('', expr), results

    def _extract_negations(self, expr):
        negations = [m.group(1) for m in self.NEGATION_RE.finditer(expr)]
        return self.NEGATION_RE.sub(lambda m: m.group(1), expr), negations

    def _extract_weights(self, expr):
        node_weights = []
        edge_weights = []
        for m in self.NODE_WEIGHT_FULL_RE.finditer(expr):
            w = CascadeWeight(impact=float(m.group(1)), cascade_potential=float(m.group(2)),
                              likelihood=float(m.group(3)), velocity_score=float(m.group(4)))
            w.compute_composite()
            node_weights.append((m.start(), w))
        clean = self.NODE_WEIGHT_FULL_RE.sub('', expr)
        for m in self.NODE_WEIGHT_SHORT_RE.finditer(clean):
            node_weights.append((m.start(), CascadeWeight(composite=float(m.group(1)))))
        clean = self.NODE_WEIGHT_SHORT_RE.sub('', clean)
        for m in self.EDGE_WEIGHT_RE.finditer(clean):
            edge_weights.append((m.start(), CascadeWeight(transmission=float(m.group(1)))))
        clean = self.EDGE_WEIGHT_RE.sub('', clean)
        return clean, node_weights, edge_weights

    def _attach_weights(self, node_weights, edge_weights, tokens, pw):
        if not tokens: return
        node_positions = [(t['start'], t['factor_code']) for t in tokens if t['type'] == 'node']
        for w_pos, w in node_weights:
            best_code = None; best_dist = float('inf')
            for npos, ncode in node_positions:
                if npos <= w_pos and (w_pos - npos) < best_dist:
                    best_dist = w_pos - npos; best_code = ncode
            if best_code and best_code in pw.nodes:
                pw.nodes[best_code].weight = w
        for w_pos, w in edge_weights:
            if pw.edges:
                pw.edges[-1].weight = w

    # ── Tokenization (unchanged) ──

    def _tokenize(self, expr, pw):
        tokens = []
        pos = 0
        expr_stripped = expr.strip()
        while pos < len(expr_stripped):
            if expr_stripped[pos] in ' \t\n\r':
                pos += 1; continue
            r = self._try_standard_coupling(expr_stripped, pos)
            if r: tokens.append(r); pos = r['end']; continue
            r = self._try_ambiguous_op(expr_stripped, pos)
            if r: tokens.append(r); pos = r['end']; continue
            r = self._try_node(expr_stripped, pos)
            if r: tokens.append(r); pos = r['end']; continue
            char = expr_stripped[pos]
            msg = _suggest_fix(char, pos)
            if self.strict: pw.errors.append(msg)
            else: pw.warnings.append(msg)
            pos += 1
        return tokens

    def _try_standard_coupling(self, expr, pos):
        for sym, st in [('\u21d2', CouplingStrength.STRONG),
                        ('\u2192', CouplingStrength.STANDARD),
                        ('~>', CouplingStrength.WEAK)]:
            if expr[pos:].startswith(sym):
                end = pos + len(sym)
                rest = expr[pos:]
                m_med = self.MEDIATED_AMP_RE.match(rest)
                if m_med:
                    return {'type': 'coupling', 'strength': st, 'velocity': None,
                            'mediator': m_med.group(1), 'end': pos + m_med.end(), 'start': pos}
                m_thr = self.THRESHOLD_PARAM_RE.match(rest)
                if m_thr:
                    return {'type': 'coupling', 'strength': st, 'velocity': Velocity.THRESHOLD,
                            'threshold_param': m_thr.group(1).strip(), 'end': pos + m_thr.end(), 'start': pos}
                temporal = self._try_temporal(expr, end)
                if temporal:
                    return {'type': 'coupling', 'strength': st, 'velocity': temporal.get('velocity'),
                            'temporal': temporal.get('annotation'), 'end': temporal['end'], 'start': pos}
                vel = self._try_velocity(expr, end)
                if vel: end = vel['end']
                return {'type': 'coupling', 'strength': st,
                        'velocity': vel['value'] if vel else None, 'end': end, 'start': pos}
        return None

    def _try_temporal(self, expr, pos):
        remaining = expr[pos:].lstrip()
        offset = pos + (len(expr[pos:]) - len(remaining))
        for regex, make_ann in [
            (self.TEMPORAL_DELAY_RE, lambda m: TemporalAnnotation(delay=m.group(1).strip())),
            (self.TEMPORAL_DURATION_RE, lambda m: TemporalAnnotation(duration=m.group(1).strip())),
            (self.TEMPORAL_SIMUL_RE, lambda m: TemporalAnnotation(simultaneous=True)),
            (self.TEMPORAL_SEQ_RE, lambda m: TemporalAnnotation(sequence=int(m.group(1)))),
        ]:
            m = regex.match(remaining)
            if m:
                return {'annotation': make_ann(m), 'velocity': None, 'end': offset + m.end()}
        return None

    def _try_ambiguous_op(self, expr, pos):
        ch = expr[pos]
        if ch not in ('\u00d7', '\u22a3'): return None
        after = expr[pos + 1:]
        after_stripped = after.lstrip()
        offset = pos + 1 + (len(after) - len(after_stripped))
        vel = self._try_velocity(expr, offset)
        if vel:
            st = CouplingStrength.AMPLIFIER if ch == '\u00d7' else CouplingStrength.DAMPENER
            return {'type': 'coupling', 'strength': st, 'velocity': vel['value'],
                    'end': vel['end'], 'start': pos}
        return None

    def _try_velocity(self, expr, pos):
        remaining = expr[pos:].lstrip()
        offset = pos + (len(expr[pos:]) - len(remaining))
        m = self.VELOCITY_RE.match(remaining)
        if m:
            vel_map = {'f': Velocity.FAST, 's': Velocity.SLOW, 't': Velocity.THRESHOLD}
            return {'value': vel_map[m.group(1)], 'end': offset + m.end()}
        return None

    def _try_node(self, expr, pos):
        fn = None; confidence = None; factor_type = None
        val = None; cost = None; cur = pos

        def skip_ws():
            nonlocal cur
            while cur < len(expr) and expr[cur] in ' \t': cur += 1

        remaining = expr[cur:]
        for pat, f in [(r'\u22a4', CascadeFunction.TRIGGER),
                       (r'\[T\]', CascadeFunction.TRIGGER),
                       (r'\u00d7', CascadeFunction.AMPLIFIER),
                       (r'\u22a3', CascadeFunction.DAMPENER),
                       (r'\u22a2', CascadeFunction.CONSTRAINT),
                       (r'\u229e', CascadeFunction.ABSORBER)]:
            m = re.match(pat, remaining)
            if m: fn = f; cur += m.end(); skip_ws(); remaining = expr[cur:]; break

        for pat, c in self.CONFIDENCE_PATTERNS:
            m = re.match(pat, remaining)
            if m: confidence = c; cur += m.end(); skip_ws(); remaining = expr[cur:]; break

        for pat, t in [(r'\u25c6', FactorType.MATERIAL), (r'\u25c7', FactorType.EPISTEMIC),
                       (r'\(\s*M\s*\)', FactorType.MATERIAL_LEGACY),
                       (r'\(\s*E\s*\)', FactorType.EPISTEMIC_LEGACY)]:
            m = re.match(pat, remaining)
            if m: factor_type = t; cur += m.end(); skip_ws(); remaining = expr[cur:]; break

        for pat, v in [(r'\u25fc\u25fb', ValueAtStake.DUAL),
                       (r'\u25fc', ValueAtStake.TANGIBLE),
                       (r'\u25fb', ValueAtStake.INTANGIBLE)]:
            m = re.match(pat, remaining)
            if m: val = v; cur += m.end(); skip_ws(); remaining = expr[cur:]; break

        for pat, c in [(r'\u2081', InterventionCost.LOW),
                       (r'\u2082', InterventionCost.MEDIUM),
                       (r'\u2083', InterventionCost.HIGH)]:
            m = re.match(pat, remaining)
            if m: cost = c; cur += m.end(); skip_ws(); remaining = expr[cur:]; break

        m = re.match(FACTOR_CODE_PATTERN, remaining)
        if m:
            code = m.group(0); cur += m.end()
            return {'type': 'node', 'factor_code': code, 'function': fn,
                    'confidence': confidence, 'factor_type': factor_type,
                    'value': val, 'cost': cost, 'end': cur, 'start': pos}
        return None

    # ── Graph construction (unchanged) ──

    def _build_graph(self, tokens, pw):
        for t in tokens:
            if t['type'] == 'node':
                c = t['factor_code']
                nd = CREFNode(factor_code=c, function=t.get('function'),
                              confidence=t.get('confidence'),
                              factor_type=t.get('factor_type'),
                              value=t.get('value'), cost=t.get('cost'))
                if c in pw.nodes:
                    ex = pw.nodes[c]
                    if nd.function and ex.function and nd.function != ex.function:
                        pw.warnings.append(f"Node {c}: conflicting function {ex.function.name} vs {nd.function.name}; keeping first")
                    if nd.factor_type and ex.factor_type and nd.factor_type != ex.factor_type:
                        pw.warnings.append(f"Node {c}: conflicting factor_type {ex.factor_type.name} vs {nd.factor_type.name}; keeping first")
                    if not ex.function and nd.function: ex.function = nd.function
                    if not ex.confidence and nd.confidence: ex.confidence = nd.confidence
                    if not ex.factor_type and nd.factor_type: ex.factor_type = nd.factor_type
                    if not ex.value and nd.value: ex.value = nd.value
                    if not ex.cost and nd.cost: ex.cost = nd.cost
                    if nd.function: ex.functions_seen.append(nd.function.name)
                    if nd.factor_type: ex.tiers_seen.append("MATERIAL" if "MATERIAL" in nd.factor_type.name else "EPISTEMIC")
                else:
                    if nd.function: nd.functions_seen.append(nd.function.name)
                    if nd.factor_type: nd.tiers_seen.append("MATERIAL" if "MATERIAL" in nd.factor_type.name else "EPISTEMIC")
                    pw.nodes[c] = nd

        last_node = None; pending_coupling = None
        for t in tokens:
            if t['type'] == 'coupling':
                pending_coupling = t
            elif t['type'] == 'node':
                c = t['factor_code']
                if last_node is not None and last_node != c:
                    if pending_coupling:
                        pw.edges.append(CREFEdge(
                            source=last_node, target=c,
                            strength=pending_coupling['strength'],
                            velocity=pending_coupling.get('velocity'),
                            mediator=pending_coupling.get('mediator'),
                            threshold_param=pending_coupling.get('threshold_param'),
                            temporal=pending_coupling.get('temporal')))
                    else:
                        pw.edges.append(CREFEdge(source=last_node, target=c))
                        pw.warnings.append(f"No explicit coupling {last_node}→{c}; defaulting to standard (→)")
                last_node = c; pending_coupling = None

    # ── Attachment phases (unchanged) ──

    def _attach_coordination_positional(self, coord_positions, tokens, pw):
        if not coord_positions or not tokens: return
        node_positions = [(t['start'], t['factor_code']) for t in tokens if t['type'] == 'node']
        if not node_positions: return
        for coord_pos, actors in coord_positions:
            best_code = None; best_dist = float('inf')
            for npos, ncode in node_positions:
                if npos <= coord_pos and (coord_pos - npos) < best_dist:
                    best_dist = coord_pos - npos; best_code = ncode
            if best_code is None: best_code = node_positions[-1][1]
            if best_code in pw.nodes:
                nd = pw.nodes[best_code]
                if nd.coordination is None: nd.coordination = []
                nd.coordination.extend(actors)

    def _add_feedback(self, pairs, pw):
        existing = {(e.source, e.target) for e in pw.edges}
        for src, tgt in pairs:
            pw.feedback_pairs.append((src, tgt))
            if src not in pw.nodes: pw.errors.append(f"Feedback source {src} not in pathway"); continue
            if tgt not in pw.nodes: pw.errors.append(f"Feedback target {tgt} not in pathway"); continue
            rev = (tgt, src)
            if rev not in existing:
                pw.edges.append(CREFEdge(source=tgt, target=src, strength=CouplingStrength.STANDARD, feedback=True))
                existing.add(rev)
            else:
                for e in pw.edges:
                    if e.source == tgt and e.target == src: e.feedback = True; break

    def _add_bidirectional(self, bidir_pairs, pw):
        existing = {(e.source, e.target) for e in pw.edges}
        for a, b in bidir_pairs:
            pw.feedback_pairs.append((a, b))
            if (a, b) in existing:
                for e in pw.edges:
                    if e.source == a and e.target == b: e.feedback = True; e.bidirectional = True; break
            if (b, a) not in existing:
                pw.edges.append(CREFEdge(source=b, target=a, strength=CouplingStrength.STANDARD,
                                         feedback=True, bidirectional=True))
                existing.add((b, a))

    def _attach_conditionals(self, conditionals, pw):
        if not conditionals or not pw.edges: return
        for _, cond_code in conditionals:
            if pw.edges: pw.edges[-1].condition = cond_code
            if cond_code not in pw.nodes: pw.nodes[cond_code] = CREFNode(factor_code=cond_code)

    def _attach_dampening(self, dampening_targets, pw):
        if not dampening_targets or not pw.edges: return
        for _, damp_code in dampening_targets:
            if pw.edges: pw.edges[-1].dampening_target = damp_code
            if damp_code in pw.nodes:
                if not pw.nodes[damp_code].function: pw.nodes[damp_code].function = CascadeFunction.DAMPENER
            else:
                pw.nodes[damp_code] = CREFNode(factor_code=damp_code, function=CascadeFunction.DAMPENER)

    def _attach_actors(self, actor_constellations, tokens, pw):
        if not actor_constellations or not tokens: return
        node_positions = [(t['start'], t['factor_code']) for t in tokens if t['type'] == 'node']
        if not node_positions: return
        for actor_pos, actors in actor_constellations:
            best_code = None; best_dist = float('inf')
            for npos, ncode in node_positions:
                if npos <= actor_pos and (actor_pos - npos) < best_dist:
                    best_dist = actor_pos - npos; best_code = ncode
            if best_code is None: best_code = node_positions[-1][1]
            if best_code in pw.nodes: pw.nodes[best_code].actor_constellation = actors

    def _attach_jurisdictions(self, jurisdictions, tokens, pw):
        if not jurisdictions or not tokens: return
        node_positions = [(t['start'], t['factor_code']) for t in tokens if t['type'] == 'node']
        if not node_positions: return
        for jur_pos, jur_val in jurisdictions:
            best_code = None; best_dist = float('inf')
            for npos, ncode in node_positions:
                if npos <= jur_pos and (jur_pos - npos) < best_dist:
                    best_dist = jur_pos - npos; best_code = ncode
            if best_code is None: best_code = node_positions[-1][1]
            if best_code in pw.nodes:
                if isinstance(jur_val, Jurisdiction): pw.nodes[best_code].jurisdiction = jur_val
                else: pw.warnings.append(f"Unknown jurisdiction scope: @[{jur_val}].")

    def _attach_negations(self, negations, pw):
        for code in negations:
            if code in pw.nodes: pw.nodes[code].negated = True
            else: pw.nodes[code] = CREFNode(factor_code=code, negated=True)

    # ── Validation (v0.9: uses extended code resolution, sub-domain awareness) ──

    def _validate(self, pw):
        for c in pw.nodes:
            if not _is_valid_code(c, self.domains):
                msg = f"Unknown factor code: {c}"
                close = [f for f in VALID_FACTOR_CODES if f.startswith(c[:2]) and f != c]
                if close: msg += f". Did you mean one of: {', '.join(sorted(close)[:5])}?"
                if self.strict: pw.errors.append(msg)
                else: pw.warnings.append(msg)

        if not any(n.function == CascadeFunction.TRIGGER for n in pw.nodes.values()):
            pw.warnings.append("No [T] Trigger found in pathway")

        for e in pw.edges:
            if e.strength == CouplingStrength.STRONG and e.velocity == Velocity.SLOW:
                pw.warnings.append(
                    f"Strong coupling (⇒) with slow velocity (s) on {e.source}→{e.target}: verify intentional")


# ============================================================
# Convenience functions
# ============================================================

def parse_cref(expression: str, strict: bool = False,
               domains: Optional[List[str]] = None) -> CREFPathway:
    return CREFParser(strict=strict, domains=domains).parse(expression)

def parse_cref_multi(text: str, strict: bool = False,
                     domains: Optional[List[str]] = None) -> CREFDocument:
    return CREFParser(strict=strict, domains=domains).parse_multi(text)


# ============================================================
# CREF Dimensions (v0.9, from CEB v7.9)
# ============================================================

CREF_DIMENSIONS = {
    "STI": {
        "name": "Science, Technology & Innovation",
        "count": 39,  # 36 CEB v7.9 + AIF + CCR + IMF (v8.0.1)
        "description": "Risks originating from science, technology & innovation systems, AI, cyber, biotech, nuclear, space",
        "sample_forces": ["CYB", "AIF", "LLM", "SYN", "NUC", "AWE", "NET", "ALG", "IOT", "SCD"],
    },
    "GOV": {
        "name": "Governance & Policy",
        "count": 35,
        "description": "Risks from governance failures, democratic erosion, war, regulatory collapse",
        "sample_forces": ["DEM", "WAR", "REG", "POL", "LAW", "ELE", "COR", "TER", "MIL", "GBL"],
    },
    "ECO": {
        "name": "Economic Systems",
        "count": 41,  # 40 CEB v7.9 + MPR (v8.0.1)
        "description": "Financial contagion, inequality, supply chain, employment, debt",
        "sample_forces": ["FIN", "INE", "SUP", "EMP", "DEB", "BAN", "DER", "ENE", "POV", "TRA"],
    },
    "SOC": {
        "name": "Social & Cultural",
        "count": 32,
        "description": "Information disorder, social cohesion, migration, trust, polarization",
        "sample_forces": ["INF", "SOC", "MIG", "TRU", "IDE", "MIS", "EDU", "VIO", "MED", "ALI"],
    },
    "ENV": {
        "name": "Ecological & Environmental",
        "count": 36,  # 35 CEB v7.9 + NHZ (v8.0.1)
        "description": "Climate tipping points, biodiversity, drought, pollution, resource depletion",
        "sample_forces": ["TIP", "CLI", "BIO", "DRO", "FLO", "WAT", "PLA", "ICE", "FOR", "OCE"],
    },
    "HEA": {
        "name": "Health & Biosafety",
        "count": 33,  # 34 CEB v7.9 - ARC (retired v8.1.0, merged into AMR)
        "description": "Pandemics, antimicrobial resistance, healthcare capacity, biosecurity",
        "sample_forces": ["PAN", "ANT", "HEA", "CLM", "OHS", "VEC", "ZOE", "VAC", "NCD", "MNT"],
    },
}

def list_dimensions() -> Dict[str, Dict]:
    return CREF_DIMENSIONS

def forces_for_dimension(dim_code: str) -> List[str]:
    return CREF_DIMENSIONS.get(dim_code, {}).get("sample_forces", [])


# ============================================================
# Path analysis utilities (retained from v0.7)
# ============================================================

def find_hidden_influentials(pathway: CREFPathway) -> List[str]:
    hidden = set()
    primary = set()
    for e in pathway.edges:
        primary.add(e.source); primary.add(e.target)
    for e in pathway.edges:
        if e.mediator and e.mediator not in primary: hidden.add(e.mediator)
        if e.condition and e.condition not in primary: hidden.add(e.condition)
        if e.dampening_target and e.dampening_target not in primary: hidden.add(e.dampening_target)
    return sorted(hidden)

def extract_causal_chains(pathway: CREFPathway) -> List[List[str]]:
    if not pathway.edges:
        return [list(pathway.nodes.keys())]
    adj: Dict[str, List[str]] = {}
    targets = set()
    for e in pathway.edges:
        if not e.feedback:
            adj.setdefault(e.source, []).append(e.target)
            targets.add(e.target)
    sources = set(adj.keys())
    roots = sources - targets
    if not roots: roots = {list(pathway.nodes.keys())[0]}
    chains = []
    for root in roots:
        chain = [root]; current = root; visited = {root}
        while current in adj:
            nexts = [n for n in adj[current] if n not in visited]
            if not nexts: break
            current = nexts[0]; chain.append(current); visited.add(current)
        chains.append(chain)
    return chains

def compare_pathways(left: CREFPathway, right: CREFPathway,
                     op: str = ">") -> PathwayComparison:
    op_map = {">": ComparisonOp.GT, "<": ComparisonOp.LT,
              "==": ComparisonOp.EQ, ">=": ComparisonOp.GTE,
              "<=": ComparisonOp.LTE}
    cmp_op = op_map.get(op, ComparisonOp.GT)
    ls = _pathway_severity_score(left)
    rs = _pathway_severity_score(right)
    has_weights = any(n.weight and n.weight.composite is not None
                      for n in left.nodes.values())
    eval_map = {
        ComparisonOp.GT: ls > rs, ComparisonOp.LT: ls < rs,
        ComparisonOp.EQ: abs(ls - rs) < 0.01,
        ComparisonOp.GTE: ls >= rs, ComparisonOp.LTE: ls <= rs,
    }
    return PathwayComparison(
        left=left.name or left.raw_expression[:40],
        op=cmp_op,
        right=right.name or right.raw_expression[:40],
        result=eval_map[cmp_op],
        left_score=ls, right_score=rs,
        method="composite" if has_weights else "structural",
    )


# ============================================================
# v0.9: Standard Library — 5 canonical pathway templates
# ============================================================

STANDARD_LIBRARY: Dict[str, Dict[str, Any]] = {
    "svb_collapse": {
        "name": "SVB Bank Collapse (2023)",
        "expression": (
            "⊤ FIN → (f) BAN → ⇒ (f) LIQ → (f) MAR → DER → "
            "× (f) CAP → REC"
        ),
        "description": (
            "Silicon Valley Bank cascade: interest rate shock triggers "
            "bank run, liquidity freeze, market contagion, derivative "
            "exposure, capital flight, recessionary pressure."
        ),
        "domains": ["ECO"],
        "historical_year": 2023,
        "cascade_length": 7,
        "feedback": False,
        "motif": "financial_contagion",
    },
    "notpetya": {
        "name": "NotPetya Cyberattack (2017)",
        "expression": (
            "⊤ CYB → ⇒ (f) NET → (f) SUP → ◆ TRN → ENE → "
            "⊤ GRD"
        ),
        "description": (
            "NotPetya cascade: cyber attack on Ukrainian tax software "
            "propagates through network infrastructure, disrupting supply "
            "chains, transportation, energy, and power grid."
        ),
        "domains": ["STI", "ECO"],
        "historical_year": 2017,
        "cascade_length": 6,
        "feedback": False,
        "motif": "cyber_physical",
    },
    "covid_pandemic": {
        "name": "COVID-19 Pandemic (2020)",
        "expression": (
            "⊤ PAN → ⇒ (f) HEA → (f) EME → SUP → EMP → "
            "REC → POV; "
            "PAN → INF → MIS → TRU"
        ),
        "description": (
            "COVID-19 multi-pathway cascade: pandemic overwhelms "
            "healthcare, triggers emergency governance, supply chain "
            "disruption, employment collapse, recession, poverty. "
            "Parallel pathway: information disorder erodes trust."
        ),
        "domains": ["HEA", "ECO", "GOV", "SOC"],
        "historical_year": 2020,
        "cascade_length": 7,
        "feedback": True,
        "motif": "pandemic_systemic",
    },
    "ukraine_energy": {
        "name": "Ukraine Energy Crisis (2022)",
        "expression": (
            "⊤ WAR → (f) GAS @[EU] → ⇒ (f) ENE → "
            "× (f) INE → POV → MIG → SOC"
        ),
        "description": (
            "Russia-Ukraine war cascade: warfare disrupts gas supply "
            "to EU, energy crisis amplifies inequality, poverty, "
            "migration, and social cohesion breakdown."
        ),
        "domains": ["GOV", "ECO", "SOC"],
        "historical_year": 2022,
        "cascade_length": 7,
        "feedback": False,
        "motif": "geopolitical_energy",
    },
    "amazon_dieback": {
        "name": "Amazon Rainforest Dieback (projected)",
        "expression": (
            "⊤ TIP → (s) FOR → BIO → ◆ CLI → "
            "⊣ (s) OCE → ⇒ SEA → FLO; "
            "FOR ⟺ CLI"
        ),
        "description": (
            "Amazon dieback cascade: climate tipping point triggers "
            "slow forest dieback, biodiversity collapse feeds back "
            "into climate system, ocean disruption, sea level rise, "
            "flooding. Bidirectional feedback between forest and climate."
        ),
        "domains": ["ENV"],
        "historical_year": None,
        "cascade_length": 7,
        "feedback": True,
        "motif": "ecological_tipping",
    },
}


def get_template(name: str) -> Optional[Dict[str, Any]]:
    """Retrieve a standard library pathway template by name."""
    return STANDARD_LIBRARY.get(name)

def list_templates() -> Dict[str, str]:
    """List all available standard library templates."""
    return {k: v["name"] for k, v in STANDARD_LIBRARY.items()}

def instantiate_template(name: str, strict: bool = False) -> Optional[CREFPathway]:
    """Parse a standard library template into a CREFPathway."""
    template = STANDARD_LIBRARY.get(name)
    if not template:
        return None
    return parse_cref(template["expression"], strict=strict)


# ============================================================
# v0.9: Simulation helpers
# ============================================================

def set_node_states(pathway: CREFPathway,
                    states: Dict[str, Dict[str, float]]) -> None:
    """Set NodeState on multiple nodes from a dict.

    Args:
        pathway: The pathway to modify
        states: Dict mapping factor codes to state parameter dicts
                e.g., {"CYB": {"activation": 0.9, "probability": 0.8}}
    """
    for code, params in states.items():
        if code in pathway.nodes:
            pathway.nodes[code].state = NodeState(**params)

def set_edge_probabilities(pathway: CREFPathway,
                           probs: Dict[Tuple[str, str], float]) -> None:
    """Set EdgeProbability on edges by (source, target) pair.

    Args:
        pathway: The pathway to modify
        probs: Dict mapping (source, target) tuples to probability floats
               e.g., {("CYB", "NET"): 0.85, ("NET", "SUP"): 0.6}
    """
    for edge in pathway.edges:
        key = (edge.source, edge.target)
        if key in probs:
            edge.edge_probability = EdgeProbability(probability=probs[key])


# ============================================================
# v0.9.1: Factor Name Registry (Naming Protocol v3.0)
# Uses descriptor-matching principle: system/phenomenon/domain/
# infrastructure/dynamics/order — NOT defaulting to "Systems"
# ============================================================

CREF_FACTOR_NAMES: Dict[str, str] = {
    "ACO": "Acoustic Pollution / Underwater Noise",
    "ACU": "Accountability & Audit Capacity",
    "ACV": "Arms Control Verification Capacity",
    "ADD": "Addiction &",
    "AGC": "Autonomous Weapons",
    "AGF": "Agricultural",
    "AGI": "Aging Society",
    "AGS": "Algorithmic",
    "AIF": "AI Systems",
    "AIG": "AI Regulation",
    "AIH": "Air Quality Health",
    "AIN": "AI Narrative",
    "AIR": "Air Quality",
    "ALG": "Algorithmic",
    "ALI": "Algorithmic Reality",
    "ALL": "Alliance System",
    "AMR": "Antimicrobial Resistance",
    "ANT": "Antimicrobial Stewardship",
    "ARC": "Antimicrobial Resistance Systems",
    "ARD": "Arctic Systems",
    "AST": "Asteroid or Comet",
    "ATD": "Automation Displacement",
    "AUG": "Human Augmentation",
    "AUT": "Authoritarian Governance",
    "AWE": "AI Weapons Systems",
    "BAC": "Bacterial",
    "BAN": "Banking System",
    "BDW": "Biotechnology Weaponisation Potential",
    "BHO": "Behavioural & Cognitive Mechanisms",
    "BIO": "Biodiversity",
    "BIR": "Extreme Biorisk",
    "BOW": "Bioweapons",
    "BTE": "Bioterrorism Event",
    "BUR": "Bureaucratic Dysfunction",
    "CAF": "Collective Action",
    "CAP": "Capital Flight",
    "CCR": "Carbon Capture & Removal",
    "CCS": "Carbon Capture & Storage",
    "CHE": "Chemical",
    "CIV": "Civil Service",
    "CLI": "Climate System",
    "CLM": "Climate-Health",
    "CLS": "Classification & Reporting Standards",
    "CM": "Civil Society Density & Activation",
    "CMD": "Commodity Markets",
    "CMN": "Child Malnutrition",
    "COI": "Cooperative Infrastructures",
    "CON": "Constitutional Order",
    "COR": "Corruption",
    "CRD": "Credit Market Freeze",
    "CRI": "Crime System",
    "CRL": "Coral Reefs",
    "CRY": "Cryptographic",
    "CSC": "Cross-Sector Coordination Capacity",
    "CUL": "Cultural System",
    "CVD": "Civilizational",
    "CVS": "Civil Society",
    "CYB": "Cyber",
    "CYW": "Cyber Warfare",
    "DAM": "Dam / Hydraulic Infrastructure Failure",
    "DAT": "Data Ecosystem",
    "DBC": "Diplomatic Back-Channel Infrastructure",
    "DEB": "Sovereign Debt",
    "DEF": "Deflationary Dynamics",
    "DEG": "Deglobalization",
    "DEM": "Democratic System",
    "DER": "Derivatives",
    "DES": "Desertification",
    "DEX": "Digital Economy",
    "DGA": "Digital Asset",
    "DIC": "Distributed Computing",
    "DIS": "Social Discrimination",
    "DOC": "Medical Personnel",
    "DOM": "Domestication of Technology",
    "DPL": "Diplomatic",
    "DRO": "Drought Systems",
    "DSM": "Demand-Side Flexibility",
    "DST": "Dust / Sand / Salt Storm Exposure",
    "DUA": "Dual-Use Research",
    "ECS": "Ecosystem State Shift",
    "EDU": "Education System",
    "EGV": "eGovernment / Digital Government",
    "ELE": "Electoral System",
    "EMC": "Emergency Medical",
    "EME": "Emergency Management",
    "EMP": "Employment",
    "ENE": "Energy System",
    "ENI": "Energy Infrastructure",
    "EOS": "Satellite Observation",
    "EPI": "Epidemic Dynamics",
    "ESP": "Ecological Monitoring",
    "ETH": "Ethnic Conflict",
    "ETN": "Ethnonationalism",
    "EVA": "Evapotranspiration",
    "EWA": "Early Warning Capacity (general)",
    "EWC": "Extreme Wealth",
    "EWI": "Multi-Hazard Early Warning Coverage",
    "EXE": "External Economic Shock",
    "EXP": "Expert Authority",
    "FAM": "Family Structure",
    "FDP": "Forced Displacement",
    "FER": "Fertility &",
    "FIN": "Financial System",
    "FLO": "Flooding System",
    "FOD": "Food System",
    "FOI": "Alternative Protein & Foodtech Capacity",
    "FOR": "Forest System",
    "FPE": "Reproductive Health & Family Planning Access",
    "FRA": "Federal System",
    "FRE": "Freshwater System",
    "FUB": "Low-Carbon Energy Substitution Capacity",
    "GAS": "Natural Gas",
    "GBL": "Global Governance",
    "GBV": "Gender-Based",
    "GEC": "Geopolitical Conflict",
    "GEN": "Genetic",
    "GEO": "Geoengineering",
    "GG": "Governance Capacity",
    "GIG": "Gig Economy Precarity",
    "GMD": "Geomagnetic Disturbance",
    "GOF": "Gain-of-Function",
    "GRA": "Grassland Systems",
    "GRD": "Power Grid",
    "GVC": "Governance Capacity",
    "HAB": "Habitat Fragmentation",
    "HAP": "Household Air",
    "HEA": "Healthcare System",
    "HLT": "Health Literacy",
    "HOD": "Housing &",
    "HOS": "Hospital System",
    "HPC": "High-Performance Computing",
    "ICE": "Ice Sheet Dynamics",
    "ICU": "Critical Care",
    "IDE": "Ideological",
    "IFI": "Resilient Infrastructure Stock",
    "IFS": "Information Systems",
    "IGE": "Intergenerational",
    "IGF": "Intelligence Systems",
    "IIN": "Information-Integrity Infrastructure",
    "IMF": "Built Infrastructure Maintenance",
    "INA": "AI Interpretability",
    "IND": "Industrial Accident Cascade",
    "INE": "Inequality",
    "INF": "Information",
    "INJ": "Injury & Trauma",
    "INL": "International Law",
    "INS": "Institutional",
    "INT": "International Order",
    "INV": "Invasive Species",
    "IOT": "Internet of Things",
    "IS": "Infectious Disease Surveillance",
    "ISC": "Insurance System",
    "ITM": "Institutional Trust",
    "ITP": "Interoperability Standards",
    "IWS": "Information Warfare",
    "JUD": "Judicial System",
    "KNO": "Knowledge System",
    "LAB": "Laboratory",
    "LAD": "Land Systems",
    "LAE": "Laboratory Accident",
    "LBR": "Labor Rights",
    "LEG": "Legitimacy",
    "LIQ": "Global Liquidity",
    "LLM": "AI Alignment",
    "LON": "Loneliness & Social",
    "LRN": "Organisational Learning Failure",
    "MAF": "Medical AI",
    "MAR": "Market System",
    "MAS": "Non-Pharmaceutical Interventions",
    "MEA": "Measurement & Indicators",
    "MED": "Media System",
    "MEN": "Social Mental",
    "MH": "Mental Health Capacity",
    "MIG": "Migration Systems",
    "MIL": "Military-Industrial",
    "MIN": "Mineral Resource",
    "MIS": "Manufactured",
    "MNH": "Mass Nutritional",
    "MNR": "Minority Rights",
    "MNT": "Mental Health",
    "MOD": "Modular Architecture",
    "MOE": "Monetary Policy",
    "MON": "Monsoon Patterns",
    "MPR": "Megaproject & Complex Engineering",
    "MRB": "Morbidity Rate",
    "MRH": "Marsh / Wetland Ecosystem",
    "MRN": "Marine Ecosystem",
    "MSC": "Medical Supply",
    "MUT": "Mutual Restraint Norms & Confidence-Building Measures",
    "NAT": "Nanotechnology",
    "NBS": "Nature-Based Infrastructure",
    "NCD": "Non-Communicable",
    "NDP": "Nuclear Doctrine",
    "NET": "Network",
    "NHZ": "Natural Hazard Triggers",
    "NIT": "Nitrogen-Phosphorus",
    "NP": "Nuclear Non-Proliferation Norms",
    "NUC": "Nuclear Escalation",
    "NUP": "Nuclear",
    "NUT": "Nutrition",
    "OCC": "Occupational Health",
    "OCE": "Ocean System",
    "OHS": "One Health System",
    "OPI": "Opioid & Prescription-Dependency Systems",
    "PAN": "Pandemic Event",
    "PAR": "Proactive Regulation",
    "PDF": "Pre-Arranged Disaster Finance",
    "PEN": "Pension System",
    "PER": "Permafrost",
    "PHR": "Pharmaceutical",
    "PLA": "Plastic Pollution",
    "PLR": "Participatory Legitimacy",
    "POC": "Pollinator Systems",
    "POL": "Political",
    "POP": "Population Dynamics Stress",
    "POV": "Poverty",
    "PPL": "Populist",
    "PPR": "Peatland & Wetland Extent",
    "PRD": "Political",
    "PRI": "Private Actor",
    "PRO": "Productivity",
    "PUB": "Public Health",
    "PVJ": "Polar Vortex & Jet",
    "QUA": "Quantum Computing",
    "RAD": "Radiation",
    "RCM": "Risk Literacy & Preparedness Culture",
    "RCO": "Risk Communication Capacity",
    "REC": "Recession",
    "RED": "Critical-Infrastructure Redundancy",
    "REF": "Refugee & Displacement",
    "REG": "Regulatory Capture",
    "REI": "Reinsurance Capacity",
    "REM": "Remittance Flow",
    "RES": "Resource",
    "RND": "Research & Innovation Systems",
    "RNE": "Renewable Energy",
    "RRD": "Resilience Research Base",
    "RUL": "Rule of Law",
    "SAI": "Sanitation",
    "SAL": "Saltwater / Salinity Intrusion",
    "SAT": "Satellite System",
    "SCD": "Semiconductor",
    "SCI": "Scientific Institutions & Practice",
    "SCR": "Securities",
    "SEA": "Sea Level Rise",
    "SEI": "Strengthen Existing Institutions",
    "SHD": "Shadow Banking System Fragility",
    "SKM": "Skills Markets",
    "SLH": "Sleep Deprivation",
    "SNF": "Social Network",
    "SOC": "Social Cohesion",
    "SOI": "Soil Systems",
    "SPA": "Space",
    "SPC": "Space Debris",
    "SPE": "Species Extinction",
    "SST": "Surge Staffing Capacity",
    "STA": "State Capacity",
    "STD": "Standards & Standardization",
    "STK": "Strategic Stockpiles & Reserves",
    "STO": "Storm Intensification",
    "STR": "Stratospheric Aerosol",
    "STS": "STS as Critical Intervention",
    "SUP": "Supply Chain",
    "SUR": "Surveillance State",
    "SYN": "Synthetic Biology",
    "SYR": "Systemic Risk Concentration",
    "TAL": "Technical Talent",
    "TAX": "Tax Systems",
    "TEC": "Technology Lock-In",
    "TEM": "Temperature Extremes",
    "TER": "Terrorism Escalation",
    "TIP": "Climate Tipping",
    "TKL": "Traditional",
    "TM": "Telemedicine",
    "TOC": "Toxic Chemical",
    "TOL": "Intergroup Trust & Social Cohesion",
    "TRA": "Trade War Escalation",
    "TRB": "Tribal-Identity",
    "TRD": "Trade Systems",
    "TRN": "Transportation",
    "TRT": "Treaty Systems",
    "TRU": "Trust System",
    "TUR": "Tourism System",
    "UES": "Utility-Scale Energy Storage",
    "UHI": "Urban Heat Island Intensification",
    "UNE": "Structural",
    "URB": "Urbanization",
    "URF": "Urban Infrastructure",
    "VAC": "Vaccine-Resistant",
    "VEC": "Vector-Borne",
    "VIE": "Epidemic Viral",
    "VIO": "Violence Escalation",
    "VIR": "Pathogen Evolution",
    "WAQ": "Water Contamination",
    "WAR": "Warfare Escalation",
    "WAT": "Water System",
    "WEA": "Weather System",
    "WFH": "Wildfire System",
    "WIS": "Long-Horizon Public Planning",
    "WOR": "Future-of-Work",
    "WST": "Waste Management / Debris Handling",
    "WTR": "Water Infrastructure",
    "ZOE": "Zoonotic Disease",
}


def get_factor_name(code: str) -> Optional[str]:
    """Return the corrected factor name for a code (Naming Protocol v3.0)."""
    return CREF_FACTOR_NAMES.get(code)


# ============================================================
# v0.9.2: Entity Class Registry (Ontological Class)
# Six classes: system, phenomenon, domain, infrastructure, order, technology
# "ontological class" in papers; "entity_class" in parser code
# ============================================================

class EntityClass(Enum):
    SYSTEM = "system"
    PHENOMENON = "phenomenon"
    DOMAIN = "domain"
    INFRASTRUCTURE = "infrastructure"
    ORDER = "order"
    TECHNOLOGY = "technology"


class LinkEpistemicBasis(Enum):
    """Edge-level epistemic basis. Square-bracket syntax [F/E/M] chosen over
    {F/E/M} to avoid collision with actor-constellation {Actor<D>} and
    junction {A,B} syntax. Empirical / Established-theory / Modelled."""
    F = "F"  # Empirical-historical (documented case)
    E = "E"  # Established theory / regulatory
    M = "M"  # Modelled / projected


CREF_ENTITY_CLASSES: Dict[str, EntityClass] = {
    "ACO": EntityClass.PHENOMENON,  # provisional
    "ACU": EntityClass.ORDER,  # provisional
    "ACV": EntityClass.ORDER,  # provisional
    "ADD": EntityClass.PHENOMENON,
    "AGC": EntityClass.ORDER,
    "AGF": EntityClass.SYSTEM,
    "AGI": EntityClass.PHENOMENON,
    "AGS": EntityClass.TECHNOLOGY,
    "AIF": EntityClass.TECHNOLOGY,
    "AIG": EntityClass.ORDER,  # provisional
    "AIH": EntityClass.PHENOMENON,
    "AIN": EntityClass.TECHNOLOGY,
    "AIR": EntityClass.PHENOMENON,
    "ALG": EntityClass.TECHNOLOGY,
    "ALI": EntityClass.PHENOMENON,
    "ALL": EntityClass.SYSTEM,
    "AMR": EntityClass.PHENOMENON,
    "ANT": EntityClass.SYSTEM,
    "ARC": EntityClass.PHENOMENON,  # provisional
    "ARD": EntityClass.PHENOMENON,
    "AST": EntityClass.TECHNOLOGY,
    "ATD": EntityClass.PHENOMENON,
    "AUG": EntityClass.PHENOMENON,  # provisional
    "AUT": EntityClass.ORDER,
    "AWE": EntityClass.TECHNOLOGY,
    "BAC": EntityClass.PHENOMENON,
    "BAN": EntityClass.SYSTEM,
    "BDW": EntityClass.TECHNOLOGY,
    "BHO": EntityClass.PHENOMENON,  # provisional
    "BIO": EntityClass.PHENOMENON,
    "BIR": EntityClass.TECHNOLOGY,
    "BOW": EntityClass.TECHNOLOGY,
    "BTE": EntityClass.PHENOMENON,
    "BUR": EntityClass.PHENOMENON,  # provisional
    "CAF": EntityClass.PHENOMENON,
    "CAP": EntityClass.PHENOMENON,
    "CCR": EntityClass.TECHNOLOGY,
    "CCS": EntityClass.ORDER,  # provisional
    "CHE": EntityClass.PHENOMENON,
    "CIV": EntityClass.ORDER,  # provisional
    "CLI": EntityClass.PHENOMENON,
    "CLM": EntityClass.PHENOMENON,
    "CLS": EntityClass.ORDER,  # provisional
    "CM": EntityClass.ORDER,  # provisional
    "CMD": EntityClass.PHENOMENON,
    "CMN": EntityClass.PHENOMENON,
    "COI": EntityClass.ORDER,  # provisional
    "CON": EntityClass.PHENOMENON,
    "COR": EntityClass.PHENOMENON,
    "CRD": EntityClass.SYSTEM,
    "CRI": EntityClass.PHENOMENON,
    "CRL": EntityClass.PHENOMENON,
    "CRY": EntityClass.TECHNOLOGY,
    "CSC": EntityClass.ORDER,  # provisional
    "CUL": EntityClass.SYSTEM,
    "CVD": EntityClass.PHENOMENON,
    "CVS": EntityClass.SYSTEM,
    "CYB": EntityClass.INFRASTRUCTURE,
    "CYW": EntityClass.ORDER,
    "DAM": EntityClass.INFRASTRUCTURE,  # provisional
    "DAT": EntityClass.INFRASTRUCTURE,
    "DBC": EntityClass.ORDER,  # provisional
    "DEB": EntityClass.PHENOMENON,
    "DEF": EntityClass.PHENOMENON,
    "DEG": EntityClass.PHENOMENON,
    "DEM": EntityClass.SYSTEM,
    "DER": EntityClass.SYSTEM,
    "DES": EntityClass.PHENOMENON,
    "DEX": EntityClass.DOMAIN,
    "DGA": EntityClass.DOMAIN,
    "DIC": EntityClass.ORDER,  # provisional
    "DIS": EntityClass.PHENOMENON,  # provisional
    "DOC": EntityClass.PHENOMENON,
    "DOM": EntityClass.PHENOMENON,  # provisional
    "DPL": EntityClass.DOMAIN,
    "DRO": EntityClass.PHENOMENON,
    "DSM": EntityClass.ORDER,  # provisional
    "DST": EntityClass.PHENOMENON,  # provisional
    "DUA": EntityClass.TECHNOLOGY,
    "ECS": EntityClass.PHENOMENON,  # provisional
    "EDU": EntityClass.SYSTEM,
    "EGV": EntityClass.PHENOMENON,  # provisional
    "ELE": EntityClass.SYSTEM,
    "EMC": EntityClass.SYSTEM,
    "EME": EntityClass.ORDER,
    "EMP": EntityClass.SYSTEM,
    "ENE": EntityClass.SYSTEM,
    "ENI": EntityClass.INFRASTRUCTURE,  # provisional
    "EOS": EntityClass.ORDER,  # provisional
    "EPI": EntityClass.PHENOMENON,
    "ESP": EntityClass.TECHNOLOGY,
    "ETH": EntityClass.PHENOMENON,
    "ETN": EntityClass.PHENOMENON,
    "EVA": EntityClass.PHENOMENON,  # provisional
    "EWA": EntityClass.ORDER,  # provisional
    "EWC": EntityClass.PHENOMENON,
    "EWI": EntityClass.ORDER,  # provisional
    "EXE": EntityClass.PHENOMENON,  # provisional
    "EXP": EntityClass.ORDER,
    "FAM": EntityClass.SYSTEM,
    "FDP": EntityClass.PHENOMENON,
    "FER": EntityClass.PHENOMENON,
    "FIN": EntityClass.SYSTEM,
    "FLO": EntityClass.PHENOMENON,
    "FOD": EntityClass.SYSTEM,
    "FOI": EntityClass.ORDER,  # provisional
    "FOR": EntityClass.PHENOMENON,
    "FPE": EntityClass.ORDER,  # provisional
    "FRA": EntityClass.ORDER,
    "FRE": EntityClass.SYSTEM,
    "FUB": EntityClass.ORDER,  # provisional
    "GAS": EntityClass.DOMAIN,
    "GBL": EntityClass.ORDER,
    "GBV": EntityClass.PHENOMENON,
    "GEC": EntityClass.DOMAIN,
    "GEN": EntityClass.TECHNOLOGY,
    "GEO": EntityClass.TECHNOLOGY,
    "GG": EntityClass.ORDER,  # provisional
    "GIG": EntityClass.PHENOMENON,
    "GMD": EntityClass.PHENOMENON,  # provisional
    "GOF": EntityClass.TECHNOLOGY,
    "GRA": EntityClass.PHENOMENON,
    "GRD": EntityClass.INFRASTRUCTURE,
    "GVC": EntityClass.ORDER,  # provisional
    "HAB": EntityClass.PHENOMENON,
    "HAP": EntityClass.PHENOMENON,
    "HEA": EntityClass.SYSTEM,
    "HLT": EntityClass.PHENOMENON,  # provisional
    "HOD": EntityClass.PHENOMENON,
    "HOS": EntityClass.SYSTEM,
    "HPC": EntityClass.ORDER,  # provisional
    "ICE": EntityClass.PHENOMENON,
    "ICU": EntityClass.PHENOMENON,
    "IDE": EntityClass.PHENOMENON,
    "IFI": EntityClass.ORDER,  # provisional
    "IFS": EntityClass.INFRASTRUCTURE,  # provisional
    "IGE": EntityClass.PHENOMENON,
    "IGF": EntityClass.DOMAIN,
    "IIN": EntityClass.ORDER,  # provisional
    "IMF": EntityClass.INFRASTRUCTURE,
    "INA": EntityClass.ORDER,  # provisional
    "IND": EntityClass.INFRASTRUCTURE,  # provisional
    "INE": EntityClass.PHENOMENON,
    "INF": EntityClass.SYSTEM,
    "INJ": EntityClass.PHENOMENON,  # provisional
    "INL": EntityClass.ORDER,
    "INS": EntityClass.ORDER,
    "INT": EntityClass.ORDER,
    "INV": EntityClass.PHENOMENON,
    "IOT": EntityClass.INFRASTRUCTURE,
    "IS": EntityClass.ORDER,  # provisional
    "ISC": EntityClass.SYSTEM,
    "ITM": EntityClass.ORDER,  # provisional
    "ITP": EntityClass.ORDER,  # provisional
    "IWS": EntityClass.ORDER,
    "JUD": EntityClass.SYSTEM,
    "KNO": EntityClass.SYSTEM,
    "LAB": EntityClass.TECHNOLOGY,
    "LAD": EntityClass.PHENOMENON,
    "LAE": EntityClass.PHENOMENON,
    "LBR": EntityClass.PHENOMENON,
    "LEG": EntityClass.PHENOMENON,
    "LIQ": EntityClass.SYSTEM,
    "LLM": EntityClass.TECHNOLOGY,
    "LON": EntityClass.PHENOMENON,
    "LRN": EntityClass.PHENOMENON,  # provisional
    "MAF": EntityClass.TECHNOLOGY,
    "MAR": EntityClass.SYSTEM,
    "MAS": EntityClass.ORDER,  # provisional
    "MEA": EntityClass.PHENOMENON,  # provisional
    "MED": EntityClass.SYSTEM,
    "MEN": EntityClass.PHENOMENON,
    "MH": EntityClass.ORDER,  # provisional
    "MIG": EntityClass.PHENOMENON,
    "MIL": EntityClass.ORDER,
    "MIN": EntityClass.DOMAIN,
    "MIS": EntityClass.PHENOMENON,
    "MNH": EntityClass.PHENOMENON,
    "MNR": EntityClass.PHENOMENON,  # provisional
    "MNT": EntityClass.PHENOMENON,
    "MOD": EntityClass.ORDER,  # provisional
    "MOE": EntityClass.PHENOMENON,  # provisional
    "MON": EntityClass.PHENOMENON,  # provisional
    "MPR": EntityClass.TECHNOLOGY,
    "MRB": EntityClass.PHENOMENON,  # provisional
    "MRH": EntityClass.PHENOMENON,  # provisional
    "MRN": EntityClass.PHENOMENON,
    "MSC": EntityClass.SYSTEM,
    "MUT": EntityClass.ORDER,  # provisional
    "NAT": EntityClass.TECHNOLOGY,
    "NBS": EntityClass.ORDER,  # provisional
    "NCD": EntityClass.PHENOMENON,
    "NDP": EntityClass.ORDER,
    "NET": EntityClass.INFRASTRUCTURE,
    "NHZ": EntityClass.PHENOMENON,
    "NIT": EntityClass.PHENOMENON,
    "NP": EntityClass.ORDER,  # provisional
    "NUC": EntityClass.TECHNOLOGY,
    "NUP": EntityClass.TECHNOLOGY,
    "NUT": EntityClass.PHENOMENON,
    "OCC": EntityClass.PHENOMENON,
    "OCE": EntityClass.PHENOMENON,
    "OHS": EntityClass.DOMAIN,
    "OPI": EntityClass.PHENOMENON,  # provisional
    "PAN": EntityClass.PHENOMENON,
    "PAR": EntityClass.ORDER,  # provisional
    "PDF": EntityClass.ORDER,  # provisional
    "PEN": EntityClass.SYSTEM,
    "PER": EntityClass.PHENOMENON,
    "PHR": EntityClass.SYSTEM,
    "PLA": EntityClass.PHENOMENON,
    "PLR": EntityClass.ORDER,  # provisional
    "POC": EntityClass.PHENOMENON,
    "POL": EntityClass.PHENOMENON,
    "POP": EntityClass.PHENOMENON,  # provisional
    "POV": EntityClass.PHENOMENON,
    "PPL": EntityClass.ORDER,
    "PPR": EntityClass.ORDER,  # provisional
    "PRD": EntityClass.PHENOMENON,
    "PRI": EntityClass.ORDER,
    "PRO": EntityClass.PHENOMENON,
    "PUB": EntityClass.SYSTEM,
    "PVJ": EntityClass.PHENOMENON,
    "QUA": EntityClass.TECHNOLOGY,
    "RAD": EntityClass.TECHNOLOGY,
    "RCM": EntityClass.ORDER,  # provisional
    "RCO": EntityClass.ORDER,  # provisional
    "REC": EntityClass.SYSTEM,
    "RED": EntityClass.ORDER,  # provisional
    "REF": EntityClass.PHENOMENON,
    "REG": EntityClass.DOMAIN,
    "REI": EntityClass.ORDER,  # provisional
    "REM": EntityClass.PHENOMENON,  # provisional
    "RES": EntityClass.PHENOMENON,
    "RND": EntityClass.PHENOMENON,  # provisional
    "RNE": EntityClass.TECHNOLOGY,
    "RRD": EntityClass.ORDER,  # provisional
    "RUL": EntityClass.ORDER,
    "SAI": EntityClass.PHENOMENON,
    "SAL": EntityClass.PHENOMENON,  # provisional
    "SAT": EntityClass.INFRASTRUCTURE,
    "SCD": EntityClass.INFRASTRUCTURE,
    "SCI": EntityClass.SYSTEM,  # provisional
    "SCR": EntityClass.SYSTEM,
    "SEA": EntityClass.PHENOMENON,
    "SEI": EntityClass.ORDER,  # provisional
    "SHD": EntityClass.SYSTEM,
    "SKM": EntityClass.PHENOMENON,
    "SLH": EntityClass.PHENOMENON,
    "SNF": EntityClass.PHENOMENON,
    "SOC": EntityClass.PHENOMENON,
    "SOI": EntityClass.PHENOMENON,
    "SPA": EntityClass.INFRASTRUCTURE,
    "SPC": EntityClass.INFRASTRUCTURE,
    "SPE": EntityClass.PHENOMENON,
    "SST": EntityClass.ORDER,  # provisional
    "STA": EntityClass.ORDER,  # provisional
    "STD": EntityClass.ORDER,  # provisional
    "STK": EntityClass.ORDER,  # provisional
    "STO": EntityClass.PHENOMENON,
    "STR": EntityClass.PHENOMENON,
    "STS": EntityClass.PHENOMENON,  # provisional
    "SUP": EntityClass.SYSTEM,
    "SUR": EntityClass.DOMAIN,
    "SYN": EntityClass.TECHNOLOGY,
    "SYR": EntityClass.SYSTEM,
    "TAL": EntityClass.PHENOMENON,  # provisional
    "TAX": EntityClass.DOMAIN,
    "TEC": EntityClass.PHENOMENON,  # provisional
    "TEM": EntityClass.PHENOMENON,
    "TER": EntityClass.PHENOMENON,
    "TIP": EntityClass.PHENOMENON,
    "TKL": EntityClass.PHENOMENON,
    "TM": EntityClass.ORDER,  # provisional
    "TOC": EntityClass.PHENOMENON,
    "TOL": EntityClass.ORDER,  # provisional
    "TRA": EntityClass.DOMAIN,
    "TRB": EntityClass.PHENOMENON,
    "TRD": EntityClass.DOMAIN,
    "TRN": EntityClass.INFRASTRUCTURE,
    "TRT": EntityClass.SYSTEM,
    "TRU": EntityClass.PHENOMENON,
    "TUR": EntityClass.PHENOMENON,  # provisional
    "UES": EntityClass.ORDER,  # provisional
    "UHI": EntityClass.PHENOMENON,
    "UNE": EntityClass.PHENOMENON,
    "URB": EntityClass.PHENOMENON,
    "URF": EntityClass.INFRASTRUCTURE,
    "VAC": EntityClass.TECHNOLOGY,
    "VEC": EntityClass.PHENOMENON,
    "VIE": EntityClass.PHENOMENON,
    "VIO": EntityClass.PHENOMENON,
    "VIR": EntityClass.TECHNOLOGY,
    "WAQ": EntityClass.PHENOMENON,
    "WAR": EntityClass.PHENOMENON,
    "WAT": EntityClass.SYSTEM,
    "WEA": EntityClass.PHENOMENON,
    "WFH": EntityClass.PHENOMENON,
    "WIS": EntityClass.ORDER,  # provisional
    "WOR": EntityClass.PHENOMENON,
    "WST": EntityClass.PHENOMENON,  # provisional
    "WTR": EntityClass.INFRASTRUCTURE,
    "ZOE": EntityClass.PHENOMENON,
}


def get_entity_class(code: str) -> Optional[EntityClass]:
    """Return the ontological/entity class for a factor code."""
    return CREF_ENTITY_CLASSES.get(code)


# ============================================================
# v0.9.2: Collapsed 8-Modality Taxonomy
# Collapsed from 20 modalities for statistical power:
# 342 CEM entries / (6 mechanisms x 8 modalities) = 7.1 expected/cell
# Each modality = structurally distinct propagation behaviour
# ============================================================

class Modality(Enum):
    BRK = "M.BRK"  # Breakdown — acute loss of function
    DEG = "M.DEG"  # Degradation — gradual chronic loss
    FRG = "M.FRG"  # Fragmentation — splitting into parts
    OVR = "M.OVR"  # Overload — demand exceeds capacity
    ESC = "M.ESC"  # Escalation — intensity increases
    SPR = "M.SPR"  # Spiral — self-reinforcing feedback
    DSP = "M.DIS"  # Displacement (Python member renamed DIS->DSP to free bare DIS for factor Social Discrimination; wire value unchanged) — burden moves elsewhere
    CMP = "M.CMP"  # Compounding — multiple shocks interact


@dataclass
class ModalityVector:
    """Structured modality information for a CREF factor.

    Uses the 8-modality taxonomy (collapsed from 20 for statistical power).
    Each factor has 3-5 coded modalities. Primary = most common CEM manifestation.
    """
    modalities: List[Modality]
    primary: Modality
    entity_class: EntityClass

    def codes(self) -> List[str]:
        """Return modality codes as strings."""
        return [m.value for m in self.modalities]

    def primary_code(self) -> str:
        return self.primary.value

    def to_dict(self) -> Dict[str, Any]:
        return {
            "modalities": self.codes(),
            "primary": self.primary_code(),
            "entity_class": self.entity_class.value,
        }


# Shorthand aliases for readability
_BRK, _DEG, _FRG, _OVR = Modality.BRK, Modality.DEG, Modality.FRG, Modality.OVR
_ESC, _SPR, _DSP, _CMP = Modality.ESC, Modality.SPR, Modality.DSP, Modality.CMP
_SYS, _PHE, _DOM = EntityClass.SYSTEM, EntityClass.PHENOMENON, EntityClass.DOMAIN
_INF, _ORD, _TEC = EntityClass.INFRASTRUCTURE, EntityClass.ORDER, EntityClass.TECHNOLOGY

CREF_MODALITY_VECTORS: Dict[str, ModalityVector] = {
    # Systems cluster around OVR + BRK
    "FIN": ModalityVector([_SPR, _BRK, _OVR, _ESC], _SPR, _SYS),
    "ENE": ModalityVector([_BRK, _OVR, _DSP, _ESC], _OVR, _SYS),
    "FOD": ModalityVector([_BRK, _OVR, _DSP, _CMP], _OVR, _SYS),
    "HEA": ModalityVector([_OVR, _DEG, _BRK], _OVR, _SYS),
    "EMP": ModalityVector([_BRK, _DEG, _DSP], _BRK, _PHE),
    "BAN": ModalityVector([_BRK, _SPR, _OVR], _SPR, _SYS),
    "SUP": ModalityVector([_BRK, _OVR, _CMP], _BRK, _SYS),
    "INF": ModalityVector([_FRG, _DEG, _BRK], _FRG, _SYS),
    # Phenomena cluster around ESC + CMP
    "PAN": ModalityVector([_ESC, _OVR, _BRK, _CMP], _ESC, _PHE),
    "CLI": ModalityVector([_ESC, _DEG, _CMP], _ESC, _PHE),
    "MIG": ModalityVector([_DSP, _OVR, _CMP], _DSP, _PHE),
    "WAR": ModalityVector([_ESC, _BRK, _DSP, _CMP], _ESC, _PHE),
    "VIO": ModalityVector([_ESC, _SPR, _CMP], _ESC, _PHE),
    "BIO": ModalityVector([_DEG, _BRK, _CMP], _DEG, _PHE),
    "TIP": ModalityVector([_ESC, _BRK, _CMP], _ESC, _PHE),
    "POL": ModalityVector([_ESC, _FRG, _SPR], _ESC, _PHE),
    "SOC": ModalityVector([_DEG, _FRG, _SPR], _DEG, _PHE),
    "MIS": ModalityVector([_DEG, _FRG, _SPR], _DEG, _PHE),
    "INE": ModalityVector([_DEG, _ESC, _CMP], _DEG, _PHE),
    "DRO": ModalityVector([_DEG, _BRK, _CMP], _DEG, _PHE),
    "AMR": ModalityVector([_ESC, _BRK, _DEG], _ESC, _PHE),
    "REF": ModalityVector([_DSP, _OVR, _CMP], _DSP, _PHE),
    # Domains cluster around FRG
    "GEC": ModalityVector([_ESC, _FRG, _DSP, _CMP], _ESC, _DOM),
    "REG": ModalityVector([_FRG, _DEG, _OVR], _FRG, _DOM),
    # Infrastructure clusters around BRK
    "CYB": ModalityVector([_BRK, _SPR, _OVR], _BRK, _INF),
    "URF": ModalityVector([_BRK, _OVR, _DEG], _BRK, _INF),
    # Order clusters around DEG + FRG
    "DEM": ModalityVector([_DEG, _FRG, _ESC], _DEG, _ORD),
    "RUL": ModalityVector([_DEG, _FRG, _BRK], _DEG, _ORD),
    # Technology clusters around ESC
    "NUC": ModalityVector([_ESC, _BRK, _DSP], _ESC, _TEC),
    "LLM": ModalityVector([_ESC, _DEG, _CMP], _ESC, _TEC),
}


def get_modality_vector(code: str) -> Optional[ModalityVector]:
    """Return the modality vector for a factor code, if available."""
    return CREF_MODALITY_VECTORS.get(code)


def factors_sharing_modality(modality: Union[Modality, str]) -> List[str]:
    """Return all factors whose modality vector contains the given modality."""
    if isinstance(modality, str):
        try:
            modality = Modality(modality)
        except ValueError:
            # Try matching by name
            modality = Modality[modality.upper().replace("M.", "")]
    results = []
    for code, mv in CREF_MODALITY_VECTORS.items():
        if modality in mv.modalities:
            results.append(code)
    return sorted(results)


def modality_similarity(factor_a: str, factor_b: str) -> float:
    """Jaccard similarity between two factors' modality vectors.

    Returns 0.0 if either factor has no vector, 1.0 if identical.
    Usable as a link prediction feature (Strategy 1 extension).
    """
    mv_a = CREF_MODALITY_VECTORS.get(factor_a)
    mv_b = CREF_MODALITY_VECTORS.get(factor_b)
    if not mv_a or not mv_b:
        return 0.0
    set_a = set(mv_a.modalities)
    set_b = set(mv_b.modalities)
    union = set_a | set_b
    if not union:
        return 0.0
    return len(set_a & set_b) / len(union)

CROSS_DOMAIN_FACTORS: Dict[str, Dict[str, str]] = {
    "AMR": {"primary": "HEA", "secondary": "STI",
            "note": "Science of resistance (STI) + health system effects (HEA). "
                    "Merged from AMR(STI) + ARC(HEA) in CEB v8.1.0."},
}


# ============================================================
# v0.9.1: Cascade Topology Classifier
# Monad–Hexad scale (Bennett 1956–66; Hodgson 2006)
# ============================================================

class CascadeTopology(Enum):
    MONAD = 1    # Single-domain cascade
    DYAD = 2     # Two domains interact
    TRIAD = 3    # Three-domain convergence
    TETRAD = 4   # Four-domain cascade
    PENTAD = 5   # Five domains — approaching polycrisis
    HEXAD = 6    # All six CREF domains engaged — full polycrisis


def classify_topology(pathway: CREFPathway) -> CascadeTopology:
    """Classify the cascade topology of a pathway by domain count.

    Returns the topology level (monad through hexad) based on how
    many distinct CREF domains are engaged by the pathway factors.
    """
    domains = set()
    for code in pathway.nodes:
        for dim_code, dim_data in CREF_DIMENSIONS.items():
            # Check if factor belongs to this dimension
            sd = get_subdomain_for_factor(code)
            if sd and sd.startswith(dim_code):
                domains.add(dim_code)
                break
    n = max(len(domains), 1)
    return CascadeTopology(min(n, 6))


def topology_cross_domain_links(topology: CascadeTopology) -> int:
    """Return the number of potential cross-domain interaction pathways.
    Formula: n(n-1)/2 for n domains."""
    n = topology.value
    return n * (n - 1) // 2

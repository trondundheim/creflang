"""CREF-Lang: a domain-specific language for cross-domain cascade-risk notation.

Synced to CEB v8.5.12 (303 factors, 251 wired; 1,371 edges).
"""
from .parser import (
    parse_cref, parse_cref_multi, Modality, EntityClass, LinkEpistemicBasis,
    CREF_FACTOR_CODES, CREF_FACTOR_NAMES, CREF_ENTITY_CLASSES,
)
__version__ = "1.0.0"

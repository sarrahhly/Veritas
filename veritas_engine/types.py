"""
veritas_engine.types
====================
Immutable data structures for model input payloads and calculation results.
Pure standard library types — zero external framework dependencies.
"""

from typing import TypedDict, Optional, List, Dict, Any

class AltmanComponents(TypedDict):
    X1: float
    X2: float
    X3: float
    X4: float
    X5: float

class AltmanResult(TypedDict):
    score: Optional[float]
    zone: Optional[str]               # "distress" | "gray" | "safe" | None
    label: str                        # "elevated" | "gray" | "lower" | "insufficient data" | "not applicable"
    data_quality: str                 # "high_quality" | "partial" | "not_computable" | "incompatible_type"
    model_version: str                # e.g. "veritas-0.1.0"
    status: str                       # "computed" | "not_computable" | "incompatible_type"
    warnings: List[str]
    missing_fields: List[str]
    components: Optional[AltmanComponents]

class BeneishComponents(TypedDict):
    DSRI: float
    GMI: float
    AQI: float
    SGI: float
    DEPI: float
    SGAI: float
    LVGI: float
    TATA: float

class BeneishResult(TypedDict):
    score: Optional[float]
    zone: Optional[str]               # "elevated" | "gray" | "lower" | None
    label: str                        # "elevated" | "gray" | "lower" | "insufficient data" | "not applicable"
    data_quality: str                 # "high_quality" | "partial" | "not_computable" | "incompatible_type"
    model_version: str                # e.g. "veritas-0.1.0"
    status: str                       # "computed" | "not_computable" | "incompatible_type"
    warnings: List[str]
    missing_fields: List[str]
    components: Optional[BeneishComponents]

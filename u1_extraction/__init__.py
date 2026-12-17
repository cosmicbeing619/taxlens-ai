"""TaxLens AI extraction pipeline (U1).

The public surface is Contract 1: the shared Pydantic models, the typed
errors, the port Protocols U2 implements, and the two pipeline stages
(:class:`~u1_extraction.parser.PdfPreParser` and
:class:`~u1_extraction.extractor.SlabExtractor`).
"""

from .errors import (
    ExtractionRefused,
    ModelUnavailable,
    ModelUnavailableReason,
    PersistenceError,
    RefusalCode,
)
from .extractor import SlabExtractor
from .models import (
    Confidence,
    ExtractionResult,
    FilingStatus,
    ParsedTable,
    SlabSet,
    TaxBracket,
    TaxDocument,
)
from .parser import (
    MAX_CANDIDATE_PAGES,
    ParseResult,
    PdfPreParser,
    resolve_sample_asset,
)
from .ports import (
    CHAT_TIMEOUT_SECONDS,
    EMBED_TIMEOUT_SECONDS,
    ModelClientPort,
    PersistencePort,
)

__all__ = [
    "CHAT_TIMEOUT_SECONDS",
    "EMBED_TIMEOUT_SECONDS",
    "MAX_CANDIDATE_PAGES",
    "Confidence",
    "ExtractionRefused",
    "ExtractionResult",
    "FilingStatus",
    "ModelClientPort",
    "ModelUnavailable",
    "ModelUnavailableReason",
    "ParseResult",
    "ParsedTable",
    "PdfPreParser",
    "PersistenceError",
    "PersistencePort",
    "RefusalCode",
    "SlabExtractor",
    "SlabSet",
    "TaxBracket",
    "TaxDocument",
    "resolve_sample_asset",
]

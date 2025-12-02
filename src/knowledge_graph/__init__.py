"""Knowledge graph integration layer."""

from .interface import KnowledgeGraphInterface
from .adapters import (
    StructuredGraphAdapter,
    VectorizedNotesAdapter,
    FiveByFiveAdapter,
)

__all__ = [
    "KnowledgeGraphInterface",
    "StructuredGraphAdapter",
    "VectorizedNotesAdapter",
    "FiveByFiveAdapter",
]

"""
Knowledge Graph Interface.

Provides a unified interface for querying knowledge graphs regardless
of the underlying source (structured graph, vectorized notes, or 5x5 matrix).
"""

from abc import ABC, abstractmethod
from typing import Optional
from uuid import UUID

from ..models.knowledge_graph import (
    Expertise,
    GraphSummary,
    KnowledgeGap,
    KnowledgeGraph,
    Position,
    Question,
    Topic,
)


class KnowledgeGraphInterface(ABC):
    """
    Abstract interface for knowledge graph operations.

    All knowledge graph adapters must implement this interface to ensure
    consistent behavior regardless of the underlying data source.
    """

    @abstractmethod
    async def get_graph(self, user_id: UUID) -> Optional[KnowledgeGraph]:
        """Get the full knowledge graph for a user."""
        pass

    @abstractmethod
    async def get_summary(self, user_id: UUID) -> Optional[GraphSummary]:
        """
        Get a high-level summary of the user's knowledge graph.
        Used for initial agent-to-agent exchange (Round 1).
        """
        pass

    # Topic discovery
    @abstractmethod
    async def discover_topics(self, user_id: UUID, limit: int = 10) -> list[Topic]:
        """Discover what topics this user has content about."""
        pass

    @abstractmethod
    async def get_topic_depth(self, user_id: UUID, topic: str) -> float:
        """Get how deeply the user engages with a specific topic (0-1)."""
        pass

    # Semantic search
    @abstractmethod
    async def semantic_search(
        self, user_id: UUID, query: str, limit: int = 10
    ) -> list[dict]:
        """
        Find content related to a concept.
        Returns list of relevant content items with relevance scores.
        """
        pass

    # Position extraction
    @abstractmethod
    async def get_positions(
        self, user_id: UUID, topic: Optional[str] = None
    ) -> list[Position]:
        """
        Get the user's stated positions.
        If topic is provided, filter to positions on that topic.
        """
        pass

    @abstractmethod
    async def get_spiky_positions(self, user_id: UUID, limit: int = 5) -> list[Position]:
        """Get the user's most contrarian/unusual positions."""
        pass

    # Question retrieval
    @abstractmethod
    async def get_questions(
        self, user_id: UUID, topic: Optional[str] = None
    ) -> list[Question]:
        """
        Get open questions the user has.
        If topic is provided, filter to questions on that topic.
        """
        pass

    @abstractmethod
    async def get_active_questions(self, user_id: UUID, limit: int = 5) -> list[Question]:
        """Get the user's most actively pursued questions."""
        pass

    # Expertise and gaps
    @abstractmethod
    async def get_expertise_areas(self, user_id: UUID) -> list[Expertise]:
        """Get areas where the user has expertise to share."""
        pass

    @abstractmethod
    async def get_knowledge_gaps(self, user_id: UUID) -> list[KnowledgeGap]:
        """Get recognized gaps in the user's knowledge."""
        pass

    # Similarity scoring
    @abstractmethod
    async def compute_similarity(
        self, user_id: UUID, concept_a: str, concept_b: str
    ) -> float:
        """
        How related are two concepts in this user's thinking? (0-1)
        """
        pass

    @abstractmethod
    async def compute_user_similarity(
        self, user_a_id: UUID, user_b_id: UUID
    ) -> float:
        """
        Compute overall similarity between two users' knowledge graphs.
        Used for initial shortlisting.
        """
        pass

    # Graph traversal (for structured graphs)
    @abstractmethod
    async def get_related_content(
        self, user_id: UUID, node_id: UUID, depth: int = 1
    ) -> list[dict]:
        """
        Get content related to a specific node.
        Depth controls how many hops to traverse.
        """
        pass

    # Utility methods
    @abstractmethod
    async def is_graph_available(self, user_id: UUID) -> bool:
        """Check if a knowledge graph exists for this user."""
        pass

    @abstractmethod
    async def get_graph_stats(self, user_id: UUID) -> dict:
        """Get statistics about the user's knowledge graph."""
        pass

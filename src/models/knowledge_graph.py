"""Knowledge graph data models."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class NodeType(str, Enum):
    """Types of nodes in the knowledge graph."""

    TOPIC = "topic"
    POSITION = "position"  # Spiky takes
    QUESTION = "question"  # Active questions
    INSIGHT = "insight"  # Recent insights
    EXPERTISE = "expertise"  # What user could teach
    GAP = "gap"  # Knowledge gaps


class Topic(BaseModel):
    """A topic or area of interest."""

    id: UUID = Field(default_factory=uuid4)
    name: str
    description: Optional[str] = None
    depth_score: float = 0.5  # 0-1, how deep is the user's engagement
    recency_score: float = 0.5  # 0-1, how recently engaged


class Position(BaseModel):
    """A spiky take or contrarian position."""

    id: UUID = Field(default_factory=uuid4)
    statement: str
    domain: str  # The domain/topic this position relates to
    confidence: float = 0.7  # How strongly held (0-1)
    spikiness: float = 0.5  # How contrarian/unusual (0-1)
    supporting_context: Optional[str] = None


class Question(BaseModel):
    """An active question the user is exploring."""

    id: UUID = Field(default_factory=uuid4)
    question: str
    domain: str
    urgency: float = 0.5  # How actively pursuing (0-1)
    context: Optional[str] = None


class Expertise(BaseModel):
    """An area where the user has expertise to share."""

    id: UUID = Field(default_factory=uuid4)
    area: str
    description: str
    depth: float = 0.5  # How deep is the expertise (0-1)
    teaching_interest: float = 0.5  # How interested in teaching this (0-1)


class KnowledgeGap(BaseModel):
    """A recognized gap in the user's knowledge."""

    id: UUID = Field(default_factory=uuid4)
    area: str
    description: str
    importance: float = 0.5  # How important to fill (0-1)
    related_questions: list[UUID] = Field(default_factory=list)


class FiveByFiveMatrix(BaseModel):
    """
    The 5x5 matrix fallback for users without existing knowledge bases.
    25 items that can be populated in a 15-minute onboarding flow.
    """

    user_id: UUID
    active_questions: list[Question] = Field(default_factory=list, max_length=5)
    spiky_positions: list[Position] = Field(default_factory=list, max_length=5)
    recent_insights: list[str] = Field(default_factory=list, max_length=5)
    knowledge_gaps: list[KnowledgeGap] = Field(default_factory=list, max_length=5)
    expertise_claims: list[Expertise] = Field(default_factory=list, max_length=5)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class KnowledgeNode(BaseModel):
    """A node in the knowledge graph."""

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    node_type: NodeType
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    embedding: Optional[list[float]] = None  # Vector embedding for semantic search
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class EdgeType(str, Enum):
    """Types of edges in the knowledge graph."""

    RELATES_TO = "relates_to"
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    DERIVED_FROM = "derived_from"
    PART_OF = "part_of"


class KnowledgeEdge(BaseModel):
    """An edge connecting two nodes in the knowledge graph."""

    id: UUID = Field(default_factory=uuid4)
    source_id: UUID
    target_id: UUID
    edge_type: EdgeType
    weight: float = 1.0
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeGraph(BaseModel):
    """
    Complete knowledge graph for a user.
    Provides a unified view regardless of the underlying source.
    """

    user_id: UUID
    nodes: list[KnowledgeNode] = Field(default_factory=list)
    edges: list[KnowledgeEdge] = Field(default_factory=list)

    # Derived/cached data for quick access
    topics: list[Topic] = Field(default_factory=list)
    positions: list[Position] = Field(default_factory=list)
    questions: list[Question] = Field(default_factory=list)
    expertise_areas: list[Expertise] = Field(default_factory=list)
    gaps: list[KnowledgeGap] = Field(default_factory=list)

    # Graph metadata
    last_synced: Optional[datetime] = None
    node_count: int = 0
    edge_count: int = 0


class GraphSummary(BaseModel):
    """
    High-level summary of a user's knowledge graph.
    Used for initial agent-to-agent exchange (Round 1).
    """

    user_id: UUID
    top_topics: list[str] = Field(default_factory=list, max_length=10)
    spiky_positions: list[str] = Field(default_factory=list, max_length=3)
    active_questions: list[str] = Field(default_factory=list, max_length=5)
    expertise_areas: list[str] = Field(default_factory=list, max_length=5)
    notable_gaps: list[str] = Field(default_factory=list, max_length=3)

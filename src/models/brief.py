"""Connection brief data models."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class ConfidenceLevel(str, Enum):
    """Confidence level for a connection recommendation."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ThreadType(str, Enum):
    """Type of connection thread identified."""

    SHARED_POSITION = "shared_position"  # Both hold same spiky take
    COMPLEMENTARY_KNOWLEDGE = "complementary_knowledge"  # One knows what other wants to learn
    SHARED_QUESTION = "shared_question"  # Both exploring same question
    PRODUCTIVE_DISAGREEMENT = "productive_disagreement"  # Worth-having debate
    UNEXPECTED_INTERSECTION = "unexpected_intersection"  # Non-obvious overlap
    EXPERTISE_MATCH = "expertise_match"  # Teacher-learner potential


class ConnectionThread(BaseModel):
    """A specific thread or reason for connection."""

    id: UUID = Field(default_factory=uuid4)
    thread_type: ThreadType
    title: str  # Brief description of the thread
    description: str  # Fuller explanation
    strength: float = 0.5  # How strong is this signal (0-1)
    evidence_from_a: Optional[str] = None  # What from User A supports this
    evidence_from_b: Optional[str] = None  # What from User B supports this


class ConversationStarter(BaseModel):
    """A suggested conversation starter."""

    id: UUID = Field(default_factory=uuid4)
    prompt: str  # The actual suggestion
    context: str  # Why this might work
    thread_id: Optional[UUID] = None  # Related connection thread


class ConnectionBrief(BaseModel):
    """
    Human-readable output explaining why two people should connect.
    Each user gets their own personalized version.
    """

    id: UUID = Field(default_factory=uuid4)

    # The pair
    user_a_id: UUID
    user_b_id: UUID
    event_id: UUID

    # This brief is personalized for which user
    for_user_id: UUID

    # Core content
    headline: str  # 1-sentence summary of why connect
    why_connect: str  # 2-3 sentences on the non-obvious thread
    threads: list[ConnectionThread] = Field(default_factory=list)
    conversation_starters: list[ConversationStarter] = Field(default_factory=list)

    # Confidence
    confidence: ConfidenceLevel
    confidence_explanation: str

    # Metadata
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    viewed_at: Optional[datetime] = None
    exchanged_at: Optional[datetime] = None

    # Agent conversation reference
    conversation_id: Optional[UUID] = None


class BriefPair(BaseModel):
    """A pair of briefs for two users (one for each perspective)."""

    id: UUID = Field(default_factory=uuid4)
    user_a_id: UUID
    user_b_id: UUID
    event_id: UUID

    brief_for_a: ConnectionBrief
    brief_for_b: ConnectionBrief

    # Did both agents agree there's value?
    mutual_agreement: bool = True

    # Overall assessment
    overall_confidence: ConfidenceLevel
    primary_thread: Optional[ConnectionThread] = None

    generated_at: datetime = Field(default_factory=datetime.utcnow)

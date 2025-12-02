"""Event and pool data models."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class EventType(str, Enum):
    """Type of event/context."""

    PROFESSIONAL = "professional"
    ROMANTIC = "romantic"
    FRIENDSHIP = "friendship"
    GENERAL = "general"


class EventStatus(str, Enum):
    """Status of an event."""

    DRAFT = "draft"
    REGISTRATION_OPEN = "registration_open"
    PROCESSING = "processing"  # Generating briefs
    ACTIVE = "active"  # At-event, briefs ready
    COMPLETED = "completed"
    ARCHIVED = "archived"


class Event(BaseModel):
    """An event where users can connect."""

    id: UUID = Field(default_factory=uuid4)
    name: str
    description: Optional[str] = None
    event_type: EventType = EventType.GENERAL
    status: EventStatus = EventStatus.DRAFT

    # Timing
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    registration_deadline: Optional[datetime] = None

    # Location
    location: Optional[str] = None
    is_virtual: bool = False

    # Configuration
    max_attendees: Optional[int] = None
    shortlist_size: int = 20  # How many candidates per user
    min_confidence_threshold: ConfidenceLevel = "low"

    # Processing status
    briefs_generated: bool = False
    briefs_generation_started_at: Optional[datetime] = None
    briefs_generation_completed_at: Optional[datetime] = None

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# Import here to avoid circular import
from .brief import ConfidenceLevel  # noqa: E402


class EventPool(BaseModel):
    """
    The pool of users for a specific event.
    Contains pre-computed data for efficient at-event lookup.
    """

    id: UUID = Field(default_factory=uuid4)
    event_id: UUID

    # Participant tracking
    user_ids: list[UUID] = Field(default_factory=list)
    user_count: int = 0

    # Pre-computed data
    shortlists: dict[str, list[str]] = Field(default_factory=dict)  # user_id -> [candidate_ids]
    brief_pairs: dict[str, str] = Field(default_factory=dict)  # "userA_userB" -> brief_pair_id

    # Statistics
    total_pairs_evaluated: int = 0
    total_briefs_generated: int = 0
    processing_time_seconds: Optional[float] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ExchangeRecord(BaseModel):
    """Record of a brief exchange between two users."""

    id: UUID = Field(default_factory=uuid4)
    event_id: UUID
    user_a_id: UUID
    user_b_id: UUID
    brief_pair_id: UUID

    # Exchange details
    initiated_by: UUID  # Who showed the QR code
    exchanged_at: datetime = Field(default_factory=datetime.utcnow)

    # Tracking
    user_a_viewed: bool = False
    user_b_viewed: bool = False
    user_a_viewed_at: Optional[datetime] = None
    user_b_viewed_at: Optional[datetime] = None

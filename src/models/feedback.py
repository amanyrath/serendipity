"""Feedback data models."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class FeedbackType(str, Enum):
    """Type of feedback."""

    THUMBS_UP = "thumbs_up"
    THUMBS_DOWN = "thumbs_down"
    SKIP = "skip"


class ConnectionOutcome(str, Enum):
    """What happened after the exchange."""

    NO_CONVERSATION = "no_conversation"
    BRIEF_CONVERSATION = "brief_conversation"
    EXTENDED_CONVERSATION = "extended_conversation"
    EXCHANGED_CONTACT = "exchanged_contact"
    FOLLOWED_UP_LATER = "followed_up_later"


class Feedback(BaseModel):
    """
    User feedback on a connection brief.
    Collected post-event to evaluate brief quality.
    """

    id: UUID = Field(default_factory=uuid4)

    # Context
    user_id: UUID  # Who is providing feedback
    other_user_id: UUID  # Who they were matched with
    brief_id: UUID
    event_id: UUID

    # Did the exchange/connection happen?
    exchange_occurred: bool = False
    conversation_occurred: bool = False
    outcome: Optional[ConnectionOutcome] = None

    # Satisfaction
    rating: Optional[FeedbackType] = None

    # Brief-specific feedback
    brief_was_useful: Optional[bool] = None
    found_something_unexpected: Optional[bool] = None  # "Holy shit" metric
    conversation_starters_helped: Optional[bool] = None

    # Qualitative
    what_worked: Optional[str] = None
    what_didnt_work: Optional[str] = None
    additional_comments: Optional[str] = None

    # Metadata
    prompted_at: Optional[datetime] = None
    submitted_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FeedbackPrompt(BaseModel):
    """A scheduled feedback prompt for a user."""

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    event_id: UUID
    exchange_id: UUID  # The exchange this is about

    # Scheduling
    scheduled_for: datetime  # When to prompt (e.g., next day)
    sent_at: Optional[datetime] = None
    completed: bool = False

    created_at: datetime = Field(default_factory=datetime.utcnow)


class AggregatedEventFeedback(BaseModel):
    """Aggregated feedback statistics for an event."""

    event_id: UUID

    # Response rates
    total_exchanges: int = 0
    feedback_responses: int = 0
    response_rate: float = 0.0

    # Outcomes
    conversations_occurred: int = 0
    conversation_rate: float = 0.0

    # Satisfaction
    thumbs_up_count: int = 0
    thumbs_down_count: int = 0
    skip_count: int = 0
    positive_rate: float = 0.0

    # Key metrics
    brief_utility_rate: float = 0.0  # % who found brief useful
    holy_shit_rate: float = 0.0  # % who found unexpected connection

    calculated_at: datetime = Field(default_factory=datetime.utcnow)

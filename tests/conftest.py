"""Pytest configuration and fixtures."""

import pytest
from uuid import uuid4

from src.models.user import User, UserProfile, KnowledgeSourceType
from src.models.event import Event, EventType
from src.models.knowledge_graph import (
    FiveByFiveMatrix,
    Position,
    Question,
    Expertise,
    KnowledgeGap,
)
from src.knowledge_graph.adapters import FiveByFiveAdapter


@pytest.fixture
def sample_user():
    """Create a sample user."""
    profile = UserProfile(
        display_name="Sample User",
        bio="A sample user for testing",
        looking_for=["networking", "learning"],
    )
    return User(
        email="sample@example.com",
        profile=profile,
        knowledge_source_type=KnowledgeSourceType.FIVE_BY_FIVE,
    )


@pytest.fixture
def sample_event():
    """Create a sample event."""
    return Event(
        name="Sample Event",
        description="A sample event for testing",
        event_type=EventType.GENERAL,
        shortlist_size=20,
    )


@pytest.fixture
def sample_matrix(sample_user):
    """Create a sample 5x5 matrix for a user."""
    return FiveByFiveMatrix(
        user_id=sample_user.id,
        active_questions=[
            Question(question="What makes great teams?", domain="Management", urgency=0.8),
            Question(question="How to scale culture?", domain="Startups", urgency=0.7),
        ],
        spiky_positions=[
            Position(statement="Remote work is superior", domain="Work", spikiness=0.75),
        ],
        recent_insights=["Culture is behavior at scale"],
        knowledge_gaps=[
            KnowledgeGap(area="Finance", description="Need to learn more about fundraising", importance=0.6),
        ],
        expertise_claims=[
            Expertise(area="Engineering", description="Building distributed systems", depth=0.85),
        ],
    )


@pytest.fixture
def five_by_five_adapter(sample_matrix):
    """Create a FiveByFiveAdapter with sample data."""
    adapter = FiveByFiveAdapter()
    adapter.set_matrix(sample_matrix)
    return adapter

"""Tests for data models."""

import pytest
from uuid import uuid4

from src.models.user import (
    User,
    UserProfile,
    PrivacySettings,
    PrivacyLevel,
    KnowledgeSourceType,
)
from src.models.knowledge_graph import (
    KnowledgeGraph,
    FiveByFiveMatrix,
    Position,
    Question,
    Expertise,
    KnowledgeGap,
    Topic,
)
from src.models.brief import (
    ConnectionBrief,
    ConnectionThread,
    ConversationStarter,
    ConfidenceLevel,
    ThreadType,
)
from src.models.event import Event, EventType, EventStatus


class TestUserModels:
    """Tests for user-related models."""

    def test_create_user(self):
        """Test creating a user with default values."""
        profile = UserProfile(
            display_name="Test User",
            bio="A test user",
            looking_for=["co-founder", "mentor"],
        )
        user = User(
            email="test@example.com",
            profile=profile,
            knowledge_source_type=KnowledgeSourceType.FIVE_BY_FIVE,
        )

        assert user.email == "test@example.com"
        assert user.profile.display_name == "Test User"
        assert user.knowledge_source_type == KnowledgeSourceType.FIVE_BY_FIVE
        assert user.privacy_settings.default_level == PrivacyLevel.CONSERVATIVE

    def test_privacy_settings(self):
        """Test privacy settings."""
        settings = PrivacySettings(
            default_level=PrivacyLevel.OPEN,
            excluded_topics=["personal", "finance"],
            allow_position_sharing=True,
        )

        assert settings.default_level == PrivacyLevel.OPEN
        assert "personal" in settings.excluded_topics
        assert settings.allow_position_sharing is True


class TestKnowledgeGraphModels:
    """Tests for knowledge graph models."""

    def test_create_position(self):
        """Test creating a spiky position."""
        position = Position(
            statement="Most productivity advice is counterproductive",
            domain="productivity",
            spikiness=0.8,
            confidence=0.9,
        )

        assert position.spikiness == 0.8
        assert position.confidence == 0.9

    def test_create_question(self):
        """Test creating an active question."""
        question = Question(
            question="How do we measure genuine connection quality?",
            domain="social",
            urgency=0.9,
        )

        assert question.urgency == 0.9

    def test_five_by_five_matrix(self):
        """Test creating a 5x5 matrix."""
        user_id = uuid4()
        matrix = FiveByFiveMatrix(
            user_id=user_id,
            active_questions=[
                Question(question="Test Q1", domain="test"),
                Question(question="Test Q2", domain="test"),
            ],
            spiky_positions=[
                Position(statement="Test P1", domain="test"),
            ],
            recent_insights=["Insight 1", "Insight 2"],
            knowledge_gaps=[],
            expertise_claims=[],
        )

        assert len(matrix.active_questions) == 2
        assert len(matrix.spiky_positions) == 1
        assert len(matrix.recent_insights) == 2


class TestBriefModels:
    """Tests for brief-related models."""

    def test_create_connection_thread(self):
        """Test creating a connection thread."""
        thread = ConnectionThread(
            thread_type=ThreadType.SHARED_POSITION,
            title="Shared unconventional view",
            description="You both think productivity advice is overrated",
            strength=0.8,
        )

        assert thread.thread_type == ThreadType.SHARED_POSITION
        assert thread.strength == 0.8

    def test_create_conversation_starter(self):
        """Test creating a conversation starter."""
        starter = ConversationStarter(
            prompt="Ask them why they hold this view",
            context="Based on shared perspectives",
        )

        assert "Ask them" in starter.prompt

    def test_create_connection_brief(self):
        """Test creating a connection brief."""
        user_a_id = uuid4()
        user_b_id = uuid4()
        event_id = uuid4()

        brief = ConnectionBrief(
            user_a_id=user_a_id,
            user_b_id=user_b_id,
            event_id=event_id,
            for_user_id=user_a_id,
            headline="Worth meeting Test User",
            why_connect="You share an unconventional view on productivity.",
            threads=[],
            conversation_starters=[],
            confidence=ConfidenceLevel.MEDIUM,
            confidence_explanation="Moderate signal identified.",
        )

        assert brief.confidence == ConfidenceLevel.MEDIUM
        assert brief.for_user_id == user_a_id


class TestEventModels:
    """Tests for event-related models."""

    def test_create_event(self):
        """Test creating an event."""
        event = Event(
            name="Tech Networking Night",
            description="A networking event for tech professionals",
            event_type=EventType.PROFESSIONAL,
            location="San Francisco, CA",
            shortlist_size=25,
        )

        assert event.name == "Tech Networking Night"
        assert event.event_type == EventType.PROFESSIONAL
        assert event.status == EventStatus.DRAFT
        assert event.shortlist_size == 25

    def test_event_status_transitions(self):
        """Test event status can be updated."""
        event = Event(
            name="Test Event",
            event_type=EventType.GENERAL,
        )

        assert event.status == EventStatus.DRAFT

        event.status = EventStatus.REGISTRATION_OPEN
        assert event.status == EventStatus.REGISTRATION_OPEN

        event.status = EventStatus.ACTIVE
        assert event.status == EventStatus.ACTIVE

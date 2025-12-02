"""Tests for agent implementations."""

import pytest
from uuid import uuid4

from src.models.user import User, UserProfile, KnowledgeSourceType
from src.models.knowledge_graph import (
    FiveByFiveMatrix,
    Position,
    Question,
    Expertise,
    KnowledgeGap,
)
from src.knowledge_graph.adapters import FiveByFiveAdapter
from src.agents.user_agent import UserAgent


class TestFiveByFiveAdapter:
    """Tests for the 5x5 matrix adapter."""

    @pytest.fixture
    def sample_matrix(self):
        """Create a sample 5x5 matrix."""
        user_id = uuid4()
        return FiveByFiveMatrix(
            user_id=user_id,
            active_questions=[
                Question(
                    question="How can AI improve human connection?",
                    domain="AI/Social",
                    urgency=0.9,
                ),
                Question(
                    question="What makes networking effective?",
                    domain="Professional",
                    urgency=0.7,
                ),
            ],
            spiky_positions=[
                Position(
                    statement="Traditional networking events are fundamentally broken",
                    domain="Professional",
                    spikiness=0.85,
                    confidence=0.9,
                ),
                Position(
                    statement="AI can understand social dynamics better than humans",
                    domain="AI",
                    spikiness=0.7,
                    confidence=0.6,
                ),
            ],
            recent_insights=[
                "Serendipity requires partial overlap, not full alignment",
                "Shared contrarian views bond people faster than shared interests",
            ],
            knowledge_gaps=[
                KnowledgeGap(
                    area="Psychology",
                    description="Need to understand attachment theory better",
                    importance=0.8,
                ),
            ],
            expertise_claims=[
                Expertise(
                    area="Software Engineering",
                    description="Building scalable distributed systems",
                    depth=0.9,
                ),
                Expertise(
                    area="AI/ML",
                    description="LLM applications and agent design",
                    depth=0.7,
                ),
            ],
        )

    @pytest.fixture
    def adapter(self, sample_matrix):
        """Create adapter with sample data."""
        adapter = FiveByFiveAdapter()
        adapter.set_matrix(sample_matrix)
        return adapter, sample_matrix.user_id

    @pytest.mark.asyncio
    async def test_get_summary(self, adapter):
        """Test getting graph summary."""
        adapter_instance, user_id = adapter
        summary = await adapter_instance.get_summary(user_id)

        assert summary is not None
        assert summary.user_id == user_id
        assert len(summary.spiky_positions) > 0
        assert len(summary.active_questions) > 0

    @pytest.mark.asyncio
    async def test_get_spiky_positions(self, adapter):
        """Test getting spiky positions sorted by spikiness."""
        adapter_instance, user_id = adapter
        positions = await adapter_instance.get_spiky_positions(user_id, limit=5)

        assert len(positions) > 0
        # Should be sorted by spikiness descending
        for i in range(len(positions) - 1):
            assert positions[i].spikiness >= positions[i + 1].spikiness

    @pytest.mark.asyncio
    async def test_get_active_questions(self, adapter):
        """Test getting active questions sorted by urgency."""
        adapter_instance, user_id = adapter
        questions = await adapter_instance.get_active_questions(user_id, limit=5)

        assert len(questions) > 0
        # Should be sorted by urgency descending
        for i in range(len(questions) - 1):
            assert questions[i].urgency >= questions[i + 1].urgency

    @pytest.mark.asyncio
    async def test_is_graph_available(self, adapter):
        """Test checking if graph is available."""
        adapter_instance, user_id = adapter

        assert await adapter_instance.is_graph_available(user_id) is True
        assert await adapter_instance.is_graph_available(uuid4()) is False

    @pytest.mark.asyncio
    async def test_get_graph_stats(self, adapter):
        """Test getting graph statistics."""
        adapter_instance, user_id = adapter
        stats = await adapter_instance.get_graph_stats(user_id)

        assert stats["available"] is True
        assert stats["questions_count"] == 2
        assert stats["positions_count"] == 2
        assert stats["expertise_count"] == 2


class TestUserAgent:
    """Tests for the user agent."""

    @pytest.fixture
    def user_with_agent(self):
        """Create a user with agent."""
        user_id = uuid4()
        profile = UserProfile(
            display_name="Test User",
            bio="A test user interested in AI and networking",
            looking_for=["co-founder", "mentor"],
        )
        user = User(
            id=user_id,
            email="test@example.com",
            profile=profile,
            knowledge_source_type=KnowledgeSourceType.FIVE_BY_FIVE,
        )

        # Create adapter with matrix
        adapter = FiveByFiveAdapter()
        matrix = FiveByFiveMatrix(
            user_id=user_id,
            active_questions=[
                Question(
                    question="How can AI improve human connection?",
                    domain="AI/Social",
                    urgency=0.9,
                ),
            ],
            spiky_positions=[
                Position(
                    statement="Traditional networking is broken",
                    domain="Professional",
                    spikiness=0.85,
                ),
            ],
            recent_insights=["Partial overlap enables serendipity"],
            knowledge_gaps=[],
            expertise_claims=[
                Expertise(
                    area="Software Engineering",
                    description="Building scalable systems",
                    depth=0.9,
                ),
            ],
        )
        adapter.set_matrix(matrix)

        agent = UserAgent(user, adapter)
        return user, agent

    @pytest.mark.asyncio
    async def test_explore(self, user_with_agent):
        """Test agent exploration."""
        user, agent = user_with_agent
        understanding = await agent.explore()

        assert understanding.exploration_complete is True
        assert understanding.user_id == user.id

    @pytest.mark.asyncio
    async def test_get_shareable_content(self, user_with_agent):
        """Test getting shareable content."""
        user, agent = user_with_agent
        content = await agent.get_shareable_content()

        assert content is not None
        assert len(content.shareable_positions) >= 0

    @pytest.mark.asyncio
    async def test_generate_summary_for_sharing(self, user_with_agent):
        """Test generating summary for agent conversation."""
        user, agent = user_with_agent
        summary = await agent.generate_summary_for_sharing()

        assert "topics" in summary
        assert "spiky_positions" in summary
        assert "looking_for" in summary

    @pytest.mark.asyncio
    async def test_assess_connection_value(self, user_with_agent):
        """Test assessing connection value."""
        user, agent = user_with_agent

        other_summary = {
            "topics": ["AI", "Social"],
            "spiky_positions": ["Traditional networking is broken"],
            "active_questions": ["How to scale human connection?"],
            "expertise_areas": ["Product Management"],
            "looking_for": ["co-founder"],
        }

        assessment = await agent.assess_connection_value(other_summary)

        assert "sees_value" in assessment
        assert "confidence" in assessment
        assert "value_signals" in assessment
        assert "conversation_suggestions" in assessment

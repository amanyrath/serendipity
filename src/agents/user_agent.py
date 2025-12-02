"""
User Agent implementation.

The User Agent explores and represents a specific user in agent-to-agent conversations.
It understands the user's knowledge graph and protects their privacy.
"""

from dataclasses import dataclass, field
from typing import Any, Optional
from uuid import UUID

from ..knowledge_graph.interface import KnowledgeGraphInterface
from ..models.knowledge_graph import (
    Expertise,
    GraphSummary,
    KnowledgeGap,
    Position,
    Question,
    Topic,
)
from ..models.user import PrivacyLevel, PrivacySettings, User


@dataclass
class AgentUnderstanding:
    """
    The agent's internal model of its user's intellectual terrain.
    Built through exploration of the knowledge graph.
    """

    user_id: UUID

    # Core understanding
    key_topics: list[Topic] = field(default_factory=list)
    strong_positions: list[Position] = field(default_factory=list)
    active_questions: list[Question] = field(default_factory=list)
    expertise_areas: list[Expertise] = field(default_factory=list)
    knowledge_gaps: list[KnowledgeGap] = field(default_factory=list)

    # Derived insights
    spikiest_takes: list[Position] = field(default_factory=list)
    unusual_intersections: list[str] = field(default_factory=list)
    depth_areas: list[str] = field(default_factory=list)  # Where user goes deep

    # Exploration metadata
    exploration_complete: bool = False
    exploration_depth: int = 0
    nodes_explored: int = 0


@dataclass
class ShareableContent:
    """
    Content that the agent can share about its user.
    Filtered according to privacy settings.
    """

    summary: GraphSummary
    shareable_topics: list[str]
    shareable_positions: list[str]
    shareable_questions: list[str]
    shareable_expertise: list[str]
    shareable_gaps: list[str]


class UserAgent:
    """
    AI Agent that represents a specific user.

    Responsibilities:
    1. Explore and build understanding of user's knowledge graph
    2. Represent user accurately in agent-to-agent conversations
    3. Identify what's interesting, unusual, or "spiky" about the user
    4. Protect user privacy according to configured constraints
    """

    def __init__(
        self,
        user: User,
        knowledge_graph: KnowledgeGraphInterface,
    ):
        self.user = user
        self.kg = knowledge_graph
        self.understanding: Optional[AgentUnderstanding] = None
        self._exploration_queries: list[str] = []

    @property
    def user_id(self) -> UUID:
        """Get the user ID this agent represents."""
        return self.user.id

    @property
    def privacy_settings(self) -> PrivacySettings:
        """Get the user's privacy settings."""
        return self.user.privacy_settings

    async def explore(self, depth: int = 3) -> AgentUnderstanding:
        """
        Explore the user's knowledge graph and build understanding.
        This is done autonomously without user interaction.
        """
        understanding = AgentUnderstanding(user_id=self.user.id)

        # Get high-level summary first
        summary = await self.kg.get_summary(self.user.id)
        if not summary:
            understanding.exploration_complete = True
            return understanding

        # Discover topics
        understanding.key_topics = await self.kg.discover_topics(
            self.user.id, limit=15
        )

        # Get positions, with emphasis on spiky ones
        all_positions = await self.kg.get_positions(self.user.id)
        understanding.strong_positions = [
            p for p in all_positions if p.confidence > 0.6
        ]
        understanding.spikiest_takes = await self.kg.get_spiky_positions(
            self.user.id, limit=5
        )

        # Get questions
        understanding.active_questions = await self.kg.get_active_questions(
            self.user.id, limit=10
        )

        # Get expertise and gaps
        understanding.expertise_areas = await self.kg.get_expertise_areas(self.user.id)
        understanding.knowledge_gaps = await self.kg.get_knowledge_gaps(self.user.id)

        # Identify unusual intersections (topics that don't commonly go together)
        understanding.unusual_intersections = await self._find_unusual_intersections(
            understanding.key_topics
        )

        # Identify depth areas (where user goes deep)
        understanding.depth_areas = [
            t.name for t in understanding.key_topics
            if t.depth_score > 0.7
        ]

        understanding.exploration_complete = True
        understanding.exploration_depth = depth
        self.understanding = understanding

        return understanding

    async def _find_unusual_intersections(self, topics: list[Topic]) -> list[str]:
        """
        Find unusual topic intersections in the user's knowledge.
        These are topics that don't commonly appear together but do for this user.
        """
        intersections = []

        # Simple heuristic: look for topics from different "domains"
        # In a full implementation, this would use embeddings to find
        # semantically distant topics that the user connects

        topic_names = [t.name for t in topics]

        # Check pairs for unusual combinations
        for i, t1 in enumerate(topic_names[:-1]):
            for t2 in topic_names[i + 1:]:
                similarity = await self.kg.compute_similarity(
                    self.user.id, t1, t2
                )
                # Low general similarity but present together = unusual
                if similarity < 0.3:
                    intersections.append(f"{t1} × {t2}")

        return intersections[:5]

    async def get_shareable_content(
        self, detail_level: str = "summary"
    ) -> ShareableContent:
        """
        Get content that can be shared about this user.
        Respects privacy settings.
        """
        if not self.understanding:
            await self.explore()

        summary = await self.kg.get_summary(self.user.id)
        if not summary:
            summary = GraphSummary(user_id=self.user.id)

        privacy = self.privacy_settings

        # Filter based on privacy settings
        shareable_topics = self._filter_topics(summary.top_topics)
        shareable_positions = (
            [p.statement for p in self.understanding.spikiest_takes[:3]]
            if privacy.allow_position_sharing
            else []
        )
        shareable_questions = (
            summary.active_questions[:5]
            if privacy.allow_question_sharing
            else []
        )
        shareable_expertise = (
            summary.expertise_areas[:5]
            if privacy.allow_expertise_sharing
            else []
        )
        shareable_gaps = (
            summary.notable_gaps[:3]
            if privacy.allow_gap_sharing
            else []
        )

        # Apply privacy level modifiers
        if privacy.default_level == PrivacyLevel.CONSERVATIVE:
            # Share less detail
            shareable_positions = shareable_positions[:2]
            shareable_questions = shareable_questions[:3]
        elif privacy.default_level == PrivacyLevel.OPEN:
            # Can share more
            shareable_positions = [
                p.statement for p in self.understanding.strong_positions[:5]
            ]

        return ShareableContent(
            summary=summary,
            shareable_topics=shareable_topics,
            shareable_positions=shareable_positions,
            shareable_questions=shareable_questions,
            shareable_expertise=shareable_expertise,
            shareable_gaps=shareable_gaps,
        )

    def _filter_topics(self, topics: list[str]) -> list[str]:
        """Filter topics based on exclusions."""
        excluded = set(t.lower() for t in self.privacy_settings.excluded_topics)
        return [t for t in topics if t.lower() not in excluded]

    async def generate_summary_for_sharing(self) -> dict[str, Any]:
        """
        Generate a summary suitable for Round 1 of agent-to-agent conversation.
        """
        content = await self.get_shareable_content()

        return {
            "topics": content.shareable_topics,
            "spiky_positions": content.shareable_positions,
            "active_questions": content.shareable_questions,
            "expertise_areas": content.shareable_expertise,
            "looking_for": self.user.profile.looking_for,
        }

    async def respond_to_probe(
        self, topic: str, requesting_context: Optional[str] = None
    ) -> dict[str, Any]:
        """
        Respond to a probe from another agent about a specific topic.
        Used in Round 2 of agent-to-agent conversation.
        """
        if not self.understanding:
            await self.explore()

        # Search for relevant content
        results = await self.kg.semantic_search(self.user.id, topic, limit=5)

        # Get positions on this topic
        positions = await self.kg.get_positions(self.user.id, topic)
        shareable_positions = (
            [p.statement for p in positions[:3]]
            if self.privacy_settings.allow_position_sharing
            else []
        )

        # Get related questions
        questions = await self.kg.get_questions(self.user.id, topic)
        shareable_questions = (
            [q.question for q in questions[:3]]
            if self.privacy_settings.allow_question_sharing
            else []
        )

        # Get depth on this topic
        depth = await self.kg.get_topic_depth(self.user.id, topic)

        return {
            "topic": topic,
            "has_content": len(results) > 0,
            "depth_level": "deep" if depth > 0.7 else "moderate" if depth > 0.4 else "light",
            "positions": shareable_positions,
            "questions": shareable_questions,
            "related_themes": [r.get("content", "")[:50] for r in results[:3]],
        }

    async def assess_connection_value(
        self, other_summary: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Assess the potential value of connecting with another user.
        Used in Round 3 of agent-to-agent conversation.
        """
        if not self.understanding:
            await self.explore()

        value_signals = []
        confidence = 0.0

        # Check for shared positions
        my_positions = set(
            p.statement.lower()
            for p in self.understanding.spikiest_takes
        )
        their_positions = set(
            p.lower() for p in other_summary.get("spiky_positions", [])
        )

        position_overlap = my_positions & their_positions
        if position_overlap:
            value_signals.append({
                "type": "shared_spiky_position",
                "description": f"You both hold unconventional views on: {list(position_overlap)[0][:50]}",
                "strength": 0.8,
            })
            confidence += 0.3

        # Check for complementary expertise/gaps
        my_expertise = set(e.area.lower() for e in self.understanding.expertise_areas)
        their_questions = set(
            q.lower() for q in other_summary.get("active_questions", [])
        )
        my_questions = set(q.question.lower() for q in self.understanding.active_questions)
        their_expertise = set(
            e.lower() for e in other_summary.get("expertise_areas", [])
        )

        # I can help them
        for q in their_questions:
            for e in my_expertise:
                if any(word in q for word in e.split()):
                    value_signals.append({
                        "type": "complementary_knowledge",
                        "description": f"You have expertise ({e}) that might help with their question",
                        "strength": 0.7,
                    })
                    confidence += 0.2
                    break

        # They can help me
        for q in my_questions:
            for e in their_expertise:
                if any(word in q.lower() for word in e.split()):
                    value_signals.append({
                        "type": "complementary_knowledge",
                        "description": f"They have expertise ({e}) relevant to your questions",
                        "strength": 0.7,
                    })
                    confidence += 0.2
                    break

        # Check for topic overlap (but not too much - we want partial overlap)
        my_topics = set(t.name.lower() for t in self.understanding.key_topics)
        their_topics = set(t.lower() for t in other_summary.get("topics", []))

        overlap = my_topics & their_topics
        overlap_ratio = len(overlap) / max(len(my_topics | their_topics), 1)

        # Sweet spot: 20-50% overlap
        if 0.2 <= overlap_ratio <= 0.5:
            value_signals.append({
                "type": "partial_overlap",
                "description": "Enough common ground to connect, enough difference to surprise",
                "strength": 0.6,
            })
            confidence += 0.15

        # Check for aligned goals
        my_looking_for = set(g.lower() for g in self.user.profile.looking_for)
        their_looking_for = set(
            g.lower() for g in other_summary.get("looking_for", [])
        )

        if my_looking_for & their_looking_for:
            value_signals.append({
                "type": "aligned_goals",
                "description": f"You're both looking for: {list(my_looking_for & their_looking_for)[0]}",
                "strength": 0.5,
            })
            confidence += 0.1

        # Determine confidence level
        confidence_level = (
            "high" if confidence > 0.5
            else "medium" if confidence > 0.25
            else "low"
        )

        return {
            "sees_value": confidence > 0.2,
            "confidence": confidence_level,
            "confidence_score": min(confidence, 1.0),
            "value_signals": value_signals,
            "primary_thread": value_signals[0] if value_signals else None,
            "conversation_suggestions": await self._generate_conversation_starters(
                other_summary, value_signals
            ),
        }

    async def _generate_conversation_starters(
        self,
        other_summary: dict[str, Any],
        value_signals: list[dict],
    ) -> list[str]:
        """Generate specific conversation starters based on identified threads."""
        starters = []

        for signal in value_signals[:3]:
            signal_type = signal.get("type", "")

            if signal_type == "shared_spiky_position":
                starters.append(
                    f"Ask them why they hold their position on this - "
                    f"you might find you arrived at similar conclusions differently"
                )

            elif signal_type == "complementary_knowledge":
                starters.append(
                    f"They might have perspective on questions you're exploring - "
                    f"try asking about their experience in their area of expertise"
                )

            elif signal_type == "partial_overlap":
                # Find a topic they have that we don't
                my_topics = set(t.name.lower() for t in self.understanding.key_topics)
                their_unique = [
                    t for t in other_summary.get("topics", [])
                    if t.lower() not in my_topics
                ]
                if their_unique:
                    starters.append(
                        f"Ask them about {their_unique[0]} - "
                        f"it might connect to your interests in unexpected ways"
                    )

            elif signal_type == "aligned_goals":
                starters.append(
                    "You're looking for similar things - "
                    "compare notes on what you've learned so far"
                )

        # Always add a fallback
        if not starters:
            starters.append(
                "Start by sharing what you're currently working on or thinking about"
            )

        return starters[:3]

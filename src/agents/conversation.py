"""
Agent-to-Agent Conversation Protocol.

Implements the 3-round structured conversation between agents:
- Round 1: Share Summaries
- Round 2: Probe Overlaps
- Round 3: Assess Fit

This is the core innovation of Serendipity.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from .user_agent import UserAgent


class ConversationPhase(str, Enum):
    """Current phase of the conversation."""

    NOT_STARTED = "not_started"
    ROUND_1_SUMMARIES = "round_1_summaries"
    ROUND_2_PROBING = "round_2_probing"
    ROUND_3_ASSESSMENT = "round_3_assessment"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class RoundOneExchange:
    """Data exchanged in Round 1: Share Summaries."""

    agent_id: UUID
    topics: list[str]
    spiky_positions: list[str]
    active_questions: list[str]
    expertise_areas: list[str]
    looking_for: list[str]
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ProbeRequest:
    """A request to probe deeper on a topic."""

    from_agent: UUID
    to_agent: UUID
    topic: str
    context: str  # Why this topic is interesting
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ProbeResponse:
    """Response to a probe request."""

    agent_id: UUID
    topic: str
    has_content: bool
    depth_level: str  # "deep", "moderate", "light"
    positions: list[str]
    questions: list[str]
    related_themes: list[str]
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class RoundTwoExchange:
    """Data exchanged in Round 2: Probe Overlaps."""

    probes_sent: list[ProbeRequest]
    probes_received: list[ProbeRequest]
    responses_sent: list[ProbeResponse]
    responses_received: list[ProbeResponse]
    identified_overlaps: list[str]


@dataclass
class AssessmentResult:
    """Result of Round 3 assessment."""

    agent_id: UUID
    sees_value: bool
    confidence: str  # "low", "medium", "high"
    confidence_score: float
    value_signals: list[dict[str, Any]]
    primary_thread: Optional[dict[str, Any]]
    conversation_suggestions: list[str]
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ConversationRound:
    """A single round in the conversation."""

    round_number: int
    phase: ConversationPhase
    agent_a_data: Any
    agent_b_data: Any
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


@dataclass
class ConversationResult:
    """Final result of an agent-to-agent conversation."""

    id: UUID
    agent_a_id: UUID
    agent_b_id: UUID
    user_a_id: UUID
    user_b_id: UUID

    # Outcome
    mutual_value_seen: bool
    overall_confidence: str
    overall_confidence_score: float

    # Threads identified
    threads: list[dict[str, Any]]
    primary_thread: Optional[dict[str, Any]]

    # Assessments from each side
    assessment_a: AssessmentResult
    assessment_b: AssessmentResult

    # Conversation starters (combined from both perspectives)
    conversation_starters_for_a: list[str]
    conversation_starters_for_b: list[str]

    # Metadata
    rounds: list[ConversationRound]
    started_at: datetime
    completed_at: datetime
    total_duration_ms: int


class AgentConversation:
    """
    Manages a conversation between two user agents.

    The conversation follows a 3-round protocol:
    1. Round 1: Share Summaries - Each agent shares high-level info
    2. Round 2: Probe Overlaps - Agents dig deeper on promising areas
    3. Round 3: Assess Fit - Each agent independently evaluates the match
    """

    def __init__(self, agent_a: UserAgent, agent_b: UserAgent):
        self.id = uuid4()
        self.agent_a = agent_a
        self.agent_b = agent_b
        self.phase = ConversationPhase.NOT_STARTED
        self.rounds: list[ConversationRound] = []

        # Round 1 data
        self.summary_a: Optional[RoundOneExchange] = None
        self.summary_b: Optional[RoundOneExchange] = None

        # Round 2 data
        self.round_two_exchange: Optional[RoundTwoExchange] = None

        # Round 3 data
        self.assessment_a: Optional[AssessmentResult] = None
        self.assessment_b: Optional[AssessmentResult] = None

        # Timing
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None

    async def run(self) -> ConversationResult:
        """
        Run the full 3-round conversation protocol.
        """
        self.started_at = datetime.utcnow()

        try:
            # Ensure both agents have explored their users' graphs
            await self.agent_a.explore()
            await self.agent_b.explore()

            # Round 1: Share Summaries
            await self._execute_round_one()

            # Round 2: Probe Overlaps
            await self._execute_round_two()

            # Round 3: Assess Fit
            await self._execute_round_three()

            self.phase = ConversationPhase.COMPLETED

        except Exception as e:
            self.phase = ConversationPhase.FAILED
            raise e

        finally:
            self.completed_at = datetime.utcnow()

        return self._build_result()

    async def _execute_round_one(self) -> None:
        """
        Round 1: Share Summaries

        Each agent shares:
        - High-level topics in their principal's knowledge base
        - 2-3 strongest "spiky" positions
        - Current active questions
        """
        self.phase = ConversationPhase.ROUND_1_SUMMARIES

        # Both agents generate their summaries simultaneously
        summary_a_data = await self.agent_a.generate_summary_for_sharing()
        summary_b_data = await self.agent_b.generate_summary_for_sharing()

        self.summary_a = RoundOneExchange(
            agent_id=self.agent_a.user_id,
            topics=summary_a_data.get("topics", []),
            spiky_positions=summary_a_data.get("spiky_positions", []),
            active_questions=summary_a_data.get("active_questions", []),
            expertise_areas=summary_a_data.get("expertise_areas", []),
            looking_for=summary_a_data.get("looking_for", []),
        )

        self.summary_b = RoundOneExchange(
            agent_id=self.agent_b.user_id,
            topics=summary_b_data.get("topics", []),
            spiky_positions=summary_b_data.get("spiky_positions", []),
            active_questions=summary_b_data.get("active_questions", []),
            expertise_areas=summary_b_data.get("expertise_areas", []),
            looking_for=summary_b_data.get("looking_for", []),
        )

        self.rounds.append(ConversationRound(
            round_number=1,
            phase=ConversationPhase.ROUND_1_SUMMARIES,
            agent_a_data=self.summary_a,
            agent_b_data=self.summary_b,
            completed_at=datetime.utcnow(),
        ))

    async def _execute_round_two(self) -> None:
        """
        Round 2: Probe Overlaps

        Based on Round 1, each agent:
        - Identifies potential intersection points
        - Requests deeper information on specific topics
        - Shares relevant detail from own principal's graph
        """
        self.phase = ConversationPhase.ROUND_2_PROBING

        # Identify topics worth probing
        topics_to_probe_a = self._identify_probe_topics(
            self.summary_a, self.summary_b
        )
        topics_to_probe_b = self._identify_probe_topics(
            self.summary_b, self.summary_a
        )

        # Create probe requests
        probes_from_a = [
            ProbeRequest(
                from_agent=self.agent_a.user_id,
                to_agent=self.agent_b.user_id,
                topic=topic,
                context=f"Interested in overlap with {topic}",
            )
            for topic in topics_to_probe_a[:3]  # Limit probes
        ]

        probes_from_b = [
            ProbeRequest(
                from_agent=self.agent_b.user_id,
                to_agent=self.agent_a.user_id,
                topic=topic,
                context=f"Interested in overlap with {topic}",
            )
            for topic in topics_to_probe_b[:3]
        ]

        # Get responses to probes
        responses_from_a = []
        for probe in probes_from_b:
            response_data = await self.agent_a.respond_to_probe(
                probe.topic, probe.context
            )
            responses_from_a.append(ProbeResponse(
                agent_id=self.agent_a.user_id,
                topic=probe.topic,
                has_content=response_data.get("has_content", False),
                depth_level=response_data.get("depth_level", "light"),
                positions=response_data.get("positions", []),
                questions=response_data.get("questions", []),
                related_themes=response_data.get("related_themes", []),
            ))

        responses_from_b = []
        for probe in probes_from_a:
            response_data = await self.agent_b.respond_to_probe(
                probe.topic, probe.context
            )
            responses_from_b.append(ProbeResponse(
                agent_id=self.agent_b.user_id,
                topic=probe.topic,
                has_content=response_data.get("has_content", False),
                depth_level=response_data.get("depth_level", "light"),
                positions=response_data.get("positions", []),
                questions=response_data.get("questions", []),
                related_themes=response_data.get("related_themes", []),
            ))

        # Identify overlaps from probe responses
        overlaps = self._identify_overlaps_from_probes(
            responses_from_a, responses_from_b
        )

        self.round_two_exchange = RoundTwoExchange(
            probes_sent=probes_from_a + probes_from_b,
            probes_received=probes_from_b + probes_from_a,
            responses_sent=responses_from_a + responses_from_b,
            responses_received=responses_from_b + responses_from_a,
            identified_overlaps=overlaps,
        )

        self.rounds.append(ConversationRound(
            round_number=2,
            phase=ConversationPhase.ROUND_2_PROBING,
            agent_a_data={"probes": probes_from_a, "responses": responses_from_a},
            agent_b_data={"probes": probes_from_b, "responses": responses_from_b},
            completed_at=datetime.utcnow(),
        ))

    def _identify_probe_topics(
        self,
        my_summary: RoundOneExchange,
        their_summary: RoundOneExchange,
    ) -> list[str]:
        """
        Identify topics worth probing deeper based on Round 1 summaries.
        """
        probe_topics = []

        # Topics they have that overlap with my interests
        my_topics_lower = set(t.lower() for t in my_summary.topics)
        for topic in their_summary.topics:
            if topic.lower() in my_topics_lower:
                probe_topics.append(topic)

        # Topics related to their spiky positions
        for position in their_summary.spiky_positions:
            # Extract key terms from position
            words = position.lower().split()
            for word in words:
                if len(word) > 5 and word in " ".join(my_summary.topics).lower():
                    probe_topics.append(word)
                    break

        # Topics related to their questions that match my expertise
        for question in their_summary.active_questions:
            for expertise in my_summary.expertise_areas:
                if expertise.lower() in question.lower():
                    probe_topics.append(expertise)

        # Deduplicate
        seen = set()
        unique_topics = []
        for topic in probe_topics:
            if topic.lower() not in seen:
                seen.add(topic.lower())
                unique_topics.append(topic)

        return unique_topics

    def _identify_overlaps_from_probes(
        self,
        responses_a: list[ProbeResponse],
        responses_b: list[ProbeResponse],
    ) -> list[str]:
        """
        Identify meaningful overlaps from probe responses.
        """
        overlaps = []

        # Topics where both have content
        for resp_a in responses_a:
            for resp_b in responses_b:
                if resp_a.topic.lower() == resp_b.topic.lower():
                    if resp_a.has_content and resp_b.has_content:
                        overlaps.append(
                            f"Both have content on: {resp_a.topic}"
                        )

        # Topics where one has depth
        for resp in responses_a + responses_b:
            if resp.depth_level == "deep":
                overlaps.append(f"Deep engagement with: {resp.topic}")

        return list(set(overlaps))

    async def _execute_round_three(self) -> None:
        """
        Round 3: Assess Fit

        Each agent independently assesses:
        - Strength of identified threads
        - Potential value of connection (low/medium/high)
        - Specific conversation starters

        Both must see value for connection to surface.
        """
        self.phase = ConversationPhase.ROUND_3_ASSESSMENT

        # Convert summaries to the format expected by assess_connection_value
        summary_b_dict = {
            "topics": self.summary_b.topics,
            "spiky_positions": self.summary_b.spiky_positions,
            "active_questions": self.summary_b.active_questions,
            "expertise_areas": self.summary_b.expertise_areas,
            "looking_for": self.summary_b.looking_for,
        }

        summary_a_dict = {
            "topics": self.summary_a.topics,
            "spiky_positions": self.summary_a.spiky_positions,
            "active_questions": self.summary_a.active_questions,
            "expertise_areas": self.summary_a.expertise_areas,
            "looking_for": self.summary_a.looking_for,
        }

        # Each agent assesses the other
        assessment_a_data = await self.agent_a.assess_connection_value(summary_b_dict)
        assessment_b_data = await self.agent_b.assess_connection_value(summary_a_dict)

        self.assessment_a = AssessmentResult(
            agent_id=self.agent_a.user_id,
            sees_value=assessment_a_data.get("sees_value", False),
            confidence=assessment_a_data.get("confidence", "low"),
            confidence_score=assessment_a_data.get("confidence_score", 0.0),
            value_signals=assessment_a_data.get("value_signals", []),
            primary_thread=assessment_a_data.get("primary_thread"),
            conversation_suggestions=assessment_a_data.get(
                "conversation_suggestions", []
            ),
        )

        self.assessment_b = AssessmentResult(
            agent_id=self.agent_b.user_id,
            sees_value=assessment_b_data.get("sees_value", False),
            confidence=assessment_b_data.get("confidence", "low"),
            confidence_score=assessment_b_data.get("confidence_score", 0.0),
            value_signals=assessment_b_data.get("value_signals", []),
            primary_thread=assessment_b_data.get("primary_thread"),
            conversation_suggestions=assessment_b_data.get(
                "conversation_suggestions", []
            ),
        )

        self.rounds.append(ConversationRound(
            round_number=3,
            phase=ConversationPhase.ROUND_3_ASSESSMENT,
            agent_a_data=self.assessment_a,
            agent_b_data=self.assessment_b,
            completed_at=datetime.utcnow(),
        ))

    def _build_result(self) -> ConversationResult:
        """Build the final conversation result."""
        # Combine threads from both assessments
        all_threads = []
        if self.assessment_a:
            all_threads.extend(self.assessment_a.value_signals)
        if self.assessment_b:
            all_threads.extend(self.assessment_b.value_signals)

        # Deduplicate threads by type
        seen_types = set()
        unique_threads = []
        for thread in all_threads:
            thread_type = thread.get("type", "")
            if thread_type not in seen_types:
                seen_types.add(thread_type)
                unique_threads.append(thread)

        # Determine mutual value
        mutual_value = (
            self.assessment_a.sees_value and self.assessment_b.sees_value
            if self.assessment_a and self.assessment_b
            else False
        )

        # Calculate overall confidence
        score_a = self.assessment_a.confidence_score if self.assessment_a else 0.0
        score_b = self.assessment_b.confidence_score if self.assessment_b else 0.0
        overall_score = (score_a + score_b) / 2

        overall_confidence = (
            "high" if overall_score > 0.5
            else "medium" if overall_score > 0.25
            else "low"
        )

        # Get primary thread (highest strength)
        primary_thread = None
        if unique_threads:
            primary_thread = max(
                unique_threads,
                key=lambda t: t.get("strength", 0)
            )

        return ConversationResult(
            id=self.id,
            agent_a_id=self.agent_a.user_id,
            agent_b_id=self.agent_b.user_id,
            user_a_id=self.agent_a.user_id,
            user_b_id=self.agent_b.user_id,
            mutual_value_seen=mutual_value,
            overall_confidence=overall_confidence,
            overall_confidence_score=overall_score,
            threads=unique_threads,
            primary_thread=primary_thread,
            assessment_a=self.assessment_a,
            assessment_b=self.assessment_b,
            conversation_starters_for_a=(
                self.assessment_a.conversation_suggestions
                if self.assessment_a else []
            ),
            conversation_starters_for_b=(
                self.assessment_b.conversation_suggestions
                if self.assessment_b else []
            ),
            rounds=self.rounds,
            started_at=self.started_at or datetime.utcnow(),
            completed_at=self.completed_at or datetime.utcnow(),
            total_duration_ms=int(
                (
                    (self.completed_at or datetime.utcnow()) -
                    (self.started_at or datetime.utcnow())
                ).total_seconds() * 1000
            ),
        )

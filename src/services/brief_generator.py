"""
Connection Brief Generator.

Produces human-readable briefs that help two people start
a meaningful conversation based on agent-to-agent conversation results.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from ..agents.conversation import ConversationResult
from ..models.brief import (
    BriefPair,
    ConfidenceLevel,
    ConnectionBrief,
    ConnectionThread,
    ConversationStarter,
    ThreadType,
)
from ..models.user import User


class BriefGeneratorService:
    """
    Service for generating connection briefs from conversation results.

    Briefs are:
    - Concise: readable in <30 seconds
    - Actionable: gives specific things to say/ask
    - Honest: indicates confidence level
    - Asymmetric: each user sees a version tailored to their perspective
    """

    def __init__(self):
        pass

    def generate_brief_pair(
        self,
        conversation_result: ConversationResult,
        user_a: User,
        user_b: User,
        event_id: UUID,
    ) -> BriefPair:
        """
        Generate a pair of connection briefs from a conversation result.
        One brief for each user's perspective.
        """
        # Generate threads from conversation signals
        threads = self._extract_threads(conversation_result)

        # Determine overall confidence
        overall_confidence = self._map_confidence(
            conversation_result.overall_confidence
        )

        # Generate personalized brief for User A
        brief_for_a = self._generate_brief_for_user(
            for_user=user_a,
            other_user=user_b,
            conversation_result=conversation_result,
            threads=threads,
            event_id=event_id,
            is_user_a=True,
        )

        # Generate personalized brief for User B
        brief_for_b = self._generate_brief_for_user(
            for_user=user_b,
            other_user=user_a,
            conversation_result=conversation_result,
            threads=threads,
            event_id=event_id,
            is_user_a=False,
        )

        return BriefPair(
            user_a_id=user_a.id,
            user_b_id=user_b.id,
            event_id=event_id,
            brief_for_a=brief_for_a,
            brief_for_b=brief_for_b,
            mutual_agreement=conversation_result.mutual_value_seen,
            overall_confidence=overall_confidence,
            primary_thread=threads[0] if threads else None,
        )

    def _generate_brief_for_user(
        self,
        for_user: User,
        other_user: User,
        conversation_result: ConversationResult,
        threads: list[ConnectionThread],
        event_id: UUID,
        is_user_a: bool,
    ) -> ConnectionBrief:
        """Generate a brief from one user's perspective."""

        # Get the assessment from this user's agent
        my_assessment = (
            conversation_result.assessment_a if is_user_a
            else conversation_result.assessment_b
        )

        # Get conversation starters for this user
        my_starters = (
            conversation_result.conversation_starters_for_a if is_user_a
            else conversation_result.conversation_starters_for_b
        )

        # Generate headline
        headline = self._generate_headline(threads, other_user)

        # Generate "why connect" narrative
        why_connect = self._generate_why_connect(
            threads,
            other_user,
            my_assessment,
        )

        # Create conversation starter objects
        starter_objects = [
            ConversationStarter(
                prompt=starter,
                context=self._get_starter_context(starter, threads),
                thread_id=threads[0].id if threads else None,
            )
            for starter in my_starters[:3]
        ]

        # Add default starters if we don't have enough
        if len(starter_objects) < 2:
            starter_objects.extend(
                self._generate_default_starters(other_user, threads)
            )

        # Determine confidence
        confidence = self._map_confidence(
            my_assessment.confidence if my_assessment else "low"
        )
        confidence_explanation = self._generate_confidence_explanation(
            confidence,
            threads,
            conversation_result.mutual_value_seen,
        )

        return ConnectionBrief(
            user_a_id=conversation_result.user_a_id,
            user_b_id=conversation_result.user_b_id,
            event_id=event_id,
            for_user_id=for_user.id,
            headline=headline,
            why_connect=why_connect,
            threads=threads,
            conversation_starters=starter_objects[:3],
            confidence=confidence,
            confidence_explanation=confidence_explanation,
            conversation_id=conversation_result.id,
        )

    def _extract_threads(
        self,
        conversation_result: ConversationResult,
    ) -> list[ConnectionThread]:
        """Extract connection threads from conversation signals."""
        threads = []

        for signal in conversation_result.threads:
            signal_type = signal.get("type", "")
            thread_type = self._map_signal_to_thread_type(signal_type)

            threads.append(ConnectionThread(
                thread_type=thread_type,
                title=self._generate_thread_title(signal),
                description=signal.get("description", ""),
                strength=signal.get("strength", 0.5),
                evidence_from_a=None,  # Could be populated with more data
                evidence_from_b=None,
            ))

        # Sort by strength
        threads.sort(key=lambda t: -t.strength)

        return threads

    def _map_signal_to_thread_type(self, signal_type: str) -> ThreadType:
        """Map internal signal types to ThreadType enum."""
        mapping = {
            "shared_spiky_position": ThreadType.SHARED_POSITION,
            "complementary_knowledge": ThreadType.COMPLEMENTARY_KNOWLEDGE,
            "shared_question": ThreadType.SHARED_QUESTION,
            "productive_disagreement": ThreadType.PRODUCTIVE_DISAGREEMENT,
            "partial_overlap": ThreadType.UNEXPECTED_INTERSECTION,
            "aligned_goals": ThreadType.EXPERTISE_MATCH,
        }
        return mapping.get(signal_type, ThreadType.UNEXPECTED_INTERSECTION)

    def _generate_thread_title(self, signal: dict[str, Any]) -> str:
        """Generate a concise title for a thread."""
        signal_type = signal.get("type", "")

        titles = {
            "shared_spiky_position": "Shared unconventional view",
            "complementary_knowledge": "Knowledge exchange opportunity",
            "shared_question": "Exploring similar questions",
            "productive_disagreement": "Interesting disagreement",
            "partial_overlap": "Unexpected common ground",
            "aligned_goals": "Aligned objectives",
        }

        return titles.get(signal_type, "Potential connection")

    def _generate_headline(
        self,
        threads: list[ConnectionThread],
        other_user: User,
    ) -> str:
        """Generate a 1-sentence headline for the brief."""
        other_name = other_user.profile.display_name

        if not threads:
            return f"Worth meeting {other_name}"

        primary = threads[0]

        headlines = {
            ThreadType.SHARED_POSITION: f"You and {other_name} share an unconventional perspective",
            ThreadType.COMPLEMENTARY_KNOWLEDGE: f"{other_name} might have answers to your questions",
            ThreadType.SHARED_QUESTION: f"You and {other_name} are exploring similar territory",
            ThreadType.PRODUCTIVE_DISAGREEMENT: f"You and {other_name} might have an interesting debate",
            ThreadType.UNEXPECTED_INTERSECTION: f"Unexpected overlap with {other_name}",
            ThreadType.EXPERTISE_MATCH: f"Potential knowledge exchange with {other_name}",
        }

        return headlines.get(primary.thread_type, f"Worth meeting {other_name}")

    def _generate_why_connect(
        self,
        threads: list[ConnectionThread],
        other_user: User,
        assessment: Any,
    ) -> str:
        """Generate 2-3 sentences explaining why to connect."""
        other_name = other_user.profile.display_name

        if not threads:
            return (
                f"Our agents found some potential common ground with {other_name}. "
                f"While the signal isn't strong, there might be something worth exploring."
            )

        parts = []

        # Lead with strongest thread
        primary = threads[0]
        parts.append(primary.description)

        # Add supporting context
        if len(threads) > 1:
            secondary = threads[1]
            parts.append(f"Additionally, {secondary.description.lower()}")

        # Add color about what makes this interesting
        if primary.thread_type == ThreadType.SHARED_POSITION:
            parts.append(
                f"It's rare to find someone who shares this particular view."
            )
        elif primary.thread_type == ThreadType.COMPLEMENTARY_KNOWLEDGE:
            parts.append(
                f"This could be a valuable exchange for both of you."
            )

        return " ".join(parts)

    def _get_starter_context(
        self,
        starter: str,
        threads: list[ConnectionThread],
    ) -> str:
        """Get context for why a conversation starter might work."""
        if "position" in starter.lower() or "view" in starter.lower():
            return "Based on shared perspectives identified by your agents"
        elif "expertise" in starter.lower() or "question" in starter.lower():
            return "Based on complementary knowledge areas"
        elif "interest" in starter.lower() or "topic" in starter.lower():
            return "Based on overlapping interests"
        return "Suggested based on agent analysis"

    def _generate_default_starters(
        self,
        other_user: User,
        threads: list[ConnectionThread],
    ) -> list[ConversationStarter]:
        """Generate default conversation starters."""
        other_name = other_user.profile.display_name
        starters = []

        if threads:
            primary = threads[0]
            starters.append(ConversationStarter(
                prompt=f"Ask {other_name} about their take on {primary.title.lower()}",
                context="Based on the primary connection thread",
                thread_id=primary.id,
            ))

        starters.append(ConversationStarter(
            prompt=f"Share what you're currently working on or thinking about",
            context="A good way to find unexpected connections",
        ))

        return starters

    def _map_confidence(self, confidence_str: str) -> ConfidenceLevel:
        """Map string confidence to ConfidenceLevel enum."""
        mapping = {
            "low": ConfidenceLevel.LOW,
            "medium": ConfidenceLevel.MEDIUM,
            "high": ConfidenceLevel.HIGH,
        }
        return mapping.get(confidence_str.lower(), ConfidenceLevel.LOW)

    def _generate_confidence_explanation(
        self,
        confidence: ConfidenceLevel,
        threads: list[ConnectionThread],
        mutual_value: bool,
    ) -> str:
        """Generate an explanation of the confidence level."""
        if confidence == ConfidenceLevel.HIGH:
            if mutual_value:
                return (
                    "Both agents identified strong potential value. "
                    "Multiple meaningful threads were found."
                )
            return "Strong signals were identified."

        elif confidence == ConfidenceLevel.MEDIUM:
            if threads:
                return (
                    "Some interesting threads were found, but they may be thin. "
                    "Worth exploring to see if there's more depth."
                )
            return "Moderate potential identified."

        else:  # LOW
            return (
                "The connection signal is weak, but included in case there's "
                "something our agents missed. Trust your instincts."
            )

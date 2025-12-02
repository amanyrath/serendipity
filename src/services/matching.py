"""
Matching Service.

Orchestrates the full matching pipeline:
1. Generate shortlists for all users
2. Run agent-to-agent conversations for candidate pairs
3. Generate connection briefs
4. Prepare briefs for at-event retrieval
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from uuid import UUID

from ..agents.conversation import AgentConversation, ConversationResult
from ..agents.user_agent import UserAgent
from ..knowledge_graph.interface import KnowledgeGraphInterface
from ..models.brief import BriefPair, ConfidenceLevel
from ..models.event import Event, EventPool
from ..models.user import User
from .brief_generator import BriefGeneratorService
from .shortlisting import ShortlistingService


@dataclass
class MatchingProgress:
    """Progress tracking for the matching process."""

    event_id: UUID
    total_users: int
    shortlists_generated: int
    pairs_to_evaluate: int
    pairs_evaluated: int
    briefs_generated: int
    started_at: datetime
    current_phase: str
    estimated_completion: Optional[datetime] = None


@dataclass
class MatchingResult:
    """Result of the full matching process for an event."""

    event_id: UUID
    pool: EventPool
    brief_pairs: dict[str, BriefPair]  # "userA_userB" -> BriefPair
    total_pairs_evaluated: int
    total_briefs_generated: int
    high_confidence_matches: int
    medium_confidence_matches: int
    low_confidence_matches: int
    processing_time_seconds: float
    completed_at: datetime


class MatchingService:
    """
    Service that orchestrates the full matching pipeline.

    Target: Process 100-user event in <1 hour of wall-clock time.
    """

    def __init__(
        self,
        knowledge_graph: KnowledgeGraphInterface,
        shortlisting_service: Optional[ShortlistingService] = None,
        brief_generator: Optional[BriefGeneratorService] = None,
        max_concurrent_conversations: int = 10,
    ):
        self.kg = knowledge_graph
        self.shortlisting = shortlisting_service or ShortlistingService(knowledge_graph)
        self.brief_generator = brief_generator or BriefGeneratorService()
        self.max_concurrent = max_concurrent_conversations

        # Caches
        self._user_agents: dict[UUID, UserAgent] = {}
        self._conversation_results: dict[str, ConversationResult] = {}

    async def process_event(
        self,
        event: Event,
        users: list[User],
        progress_callback: Optional[callable] = None,
    ) -> MatchingResult:
        """
        Process an entire event - generate all shortlists and briefs.

        Args:
            event: The event to process
            users: All users participating in the event
            progress_callback: Optional callback for progress updates
        """
        started_at = datetime.utcnow()

        progress = MatchingProgress(
            event_id=event.id,
            total_users=len(users),
            shortlists_generated=0,
            pairs_to_evaluate=0,
            pairs_evaluated=0,
            briefs_generated=0,
            started_at=started_at,
            current_phase="initializing",
        )

        if progress_callback:
            progress_callback(progress)

        # Phase 1: Initialize user agents
        progress.current_phase = "initializing_agents"
        await self._initialize_agents(users)

        if progress_callback:
            progress_callback(progress)

        # Phase 2: Generate shortlists
        progress.current_phase = "generating_shortlists"
        shortlists = await self.shortlisting.generate_all_shortlists(users, event)
        progress.shortlists_generated = len(shortlists)

        if progress_callback:
            progress_callback(progress)

        # Phase 3: Get pairs to evaluate
        pairs = self.shortlisting.get_pairs_to_evaluate(shortlists)
        progress.pairs_to_evaluate = len(pairs)

        if progress_callback:
            progress_callback(progress)

        # Phase 4: Run agent-to-agent conversations
        progress.current_phase = "running_conversations"
        conversation_results = await self._run_conversations(
            pairs,
            progress,
            progress_callback,
        )

        # Phase 5: Generate briefs
        progress.current_phase = "generating_briefs"
        brief_pairs = await self._generate_briefs(
            conversation_results,
            users,
            event,
            progress,
            progress_callback,
        )

        # Build event pool
        pool = EventPool(
            event_id=event.id,
            user_ids=[u.id for u in users],
            user_count=len(users),
            shortlists={
                str(user_id): [str(c.user_id) for c in sl.candidates]
                for user_id, sl in shortlists.items()
            },
            brief_pairs={
                f"{bp.user_a_id}_{bp.user_b_id}": str(bp.id)
                for bp in brief_pairs.values()
            },
            total_pairs_evaluated=len(conversation_results),
            total_briefs_generated=len(brief_pairs),
        )

        # Calculate statistics
        completed_at = datetime.utcnow()
        processing_time = (completed_at - started_at).total_seconds()

        high_conf = sum(
            1 for bp in brief_pairs.values()
            if bp.overall_confidence == ConfidenceLevel.HIGH
        )
        med_conf = sum(
            1 for bp in brief_pairs.values()
            if bp.overall_confidence == ConfidenceLevel.MEDIUM
        )
        low_conf = sum(
            1 for bp in brief_pairs.values()
            if bp.overall_confidence == ConfidenceLevel.LOW
        )

        progress.current_phase = "completed"
        if progress_callback:
            progress_callback(progress)

        return MatchingResult(
            event_id=event.id,
            pool=pool,
            brief_pairs=brief_pairs,
            total_pairs_evaluated=len(conversation_results),
            total_briefs_generated=len(brief_pairs),
            high_confidence_matches=high_conf,
            medium_confidence_matches=med_conf,
            low_confidence_matches=low_conf,
            processing_time_seconds=processing_time,
            completed_at=completed_at,
        )

    async def _initialize_agents(self, users: list[User]) -> None:
        """Initialize user agents for all users."""
        for user in users:
            if user.id not in self._user_agents:
                agent = UserAgent(user, self.kg)
                await agent.explore()
                self._user_agents[user.id] = agent

    async def _run_conversations(
        self,
        pairs: list[tuple[UUID, UUID]],
        progress: MatchingProgress,
        progress_callback: Optional[callable],
    ) -> dict[str, ConversationResult]:
        """Run agent-to-agent conversations for all pairs."""
        results = {}

        # Process in batches for concurrency control
        for i in range(0, len(pairs), self.max_concurrent):
            batch = pairs[i:i + self.max_concurrent]

            # Run batch concurrently
            batch_tasks = [
                self._run_single_conversation(user_a_id, user_b_id)
                for user_a_id, user_b_id in batch
            ]

            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

            for (user_a_id, user_b_id), result in zip(batch, batch_results):
                if isinstance(result, Exception):
                    # Log error but continue
                    print(f"Conversation failed for {user_a_id}-{user_b_id}: {result}")
                    continue

                key = f"{user_a_id}_{user_b_id}"
                results[key] = result
                progress.pairs_evaluated += 1

                if progress_callback:
                    progress_callback(progress)

        return results

    async def _run_single_conversation(
        self,
        user_a_id: UUID,
        user_b_id: UUID,
    ) -> ConversationResult:
        """Run a single agent-to-agent conversation."""
        # Check cache first
        key = f"{user_a_id}_{user_b_id}"
        if key in self._conversation_results:
            return self._conversation_results[key]

        # Get agents
        agent_a = self._user_agents.get(user_a_id)
        agent_b = self._user_agents.get(user_b_id)

        if not agent_a or not agent_b:
            raise ValueError(f"Agents not initialized for {user_a_id} or {user_b_id}")

        # Run conversation
        conversation = AgentConversation(agent_a, agent_b)
        result = await conversation.run()

        # Cache result
        self._conversation_results[key] = result

        return result

    async def _generate_briefs(
        self,
        conversation_results: dict[str, ConversationResult],
        users: list[User],
        event: Event,
        progress: MatchingProgress,
        progress_callback: Optional[callable],
    ) -> dict[str, BriefPair]:
        """Generate connection briefs from conversation results."""
        user_map = {u.id: u for u in users}
        brief_pairs = {}

        for key, result in conversation_results.items():
            user_a = user_map.get(result.user_a_id)
            user_b = user_map.get(result.user_b_id)

            if not user_a or not user_b:
                continue

            # Only generate briefs if at least one agent saw value,
            # or if we want to include all matches regardless
            # (The PRD says: "Always produce something")
            brief_pair = self.brief_generator.generate_brief_pair(
                result, user_a, user_b, event.id
            )

            brief_pairs[key] = brief_pair
            progress.briefs_generated += 1

            if progress_callback:
                progress_callback(progress)

        return brief_pairs

    async def get_brief_for_pair(
        self,
        user_a_id: UUID,
        user_b_id: UUID,
        for_user_id: UUID,
        event_id: UUID,
    ) -> Optional[dict]:
        """
        Get the connection brief for a specific pair.
        Returns the brief personalized for the requesting user.
        """
        # Try both orderings
        key1 = f"{user_a_id}_{user_b_id}"
        key2 = f"{user_b_id}_{user_a_id}"

        result = self._conversation_results.get(key1) or self._conversation_results.get(key2)

        if not result:
            return None

        # Get the appropriate brief
        is_user_a = for_user_id == result.user_a_id

        if is_user_a:
            starters = result.conversation_starters_for_a
            assessment = result.assessment_a
        else:
            starters = result.conversation_starters_for_b
            assessment = result.assessment_b

        return {
            "conversation_id": str(result.id),
            "mutual_value": result.mutual_value_seen,
            "confidence": result.overall_confidence,
            "threads": result.threads,
            "primary_thread": result.primary_thread,
            "conversation_starters": starters,
            "assessment": {
                "sees_value": assessment.sees_value if assessment else False,
                "confidence": assessment.confidence if assessment else "low",
                "value_signals": assessment.value_signals if assessment else [],
            },
        }

    def clear_caches(self) -> None:
        """Clear all caches."""
        self._user_agents.clear()
        self._conversation_results.clear()

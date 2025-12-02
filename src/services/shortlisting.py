"""
Shortlisting Service.

Reduces the O(n²) agent conversations to a manageable set using
lightweight heuristics before deep agent-to-agent exploration.
"""

import random
from dataclasses import dataclass, field
from typing import Optional
from uuid import UUID

from ..knowledge_graph.interface import KnowledgeGraphInterface
from ..models.event import Event, EventType
from ..models.user import User


@dataclass
class ShortlistCandidate:
    """A candidate in a shortlist with scoring metadata."""

    user_id: UUID
    score: float  # Combined heuristic score
    topic_overlap: float  # How much topic overlap
    goal_alignment: float  # How aligned are stated goals
    serendipity_score: float  # Random factor for unexpected matches
    reasons: list[str] = field(default_factory=list)


@dataclass
class Shortlist:
    """A user's shortlist of candidates for deep agent conversation."""

    user_id: UUID
    event_id: UUID
    candidates: list[ShortlistCandidate]
    total_pool_size: int
    generated_at: str = ""


class ShortlistingService:
    """
    Service for generating shortlists of potential matches.

    The shortlisting layer:
    - Filters obvious non-matches before expensive agent conversations
    - Preserves room for unexpected connections (serendipity)
    - Uses lightweight heuristics, not deep analysis
    - Errs toward inclusion, not exclusion
    """

    def __init__(
        self,
        knowledge_graph: KnowledgeGraphInterface,
        default_shortlist_size: int = 20,
        serendipity_slots: int = 3,  # Random matches to preserve serendipity
    ):
        self.kg = knowledge_graph
        self.default_shortlist_size = default_shortlist_size
        self.serendipity_slots = serendipity_slots

    async def generate_shortlist(
        self,
        user: User,
        pool: list[User],
        event: Event,
        shortlist_size: Optional[int] = None,
    ) -> Shortlist:
        """
        Generate a shortlist of candidates for a user from the pool.

        Args:
            user: The user to generate shortlist for
            pool: All users in the event pool
            event: The event context
            shortlist_size: Override default shortlist size
        """
        size = shortlist_size or event.shortlist_size or self.default_shortlist_size

        # Remove self from pool
        candidates_pool = [u for u in pool if u.id != user.id]

        if len(candidates_pool) <= size:
            # Pool is small enough, include everyone
            candidates = [
                ShortlistCandidate(
                    user_id=u.id,
                    score=1.0,
                    topic_overlap=0.5,
                    goal_alignment=0.5,
                    serendipity_score=0.0,
                    reasons=["Small pool - included all candidates"],
                )
                for u in candidates_pool
            ]
            return Shortlist(
                user_id=user.id,
                event_id=event.id,
                candidates=candidates,
                total_pool_size=len(pool),
            )

        # Score all candidates
        scored_candidates = []
        for candidate in candidates_pool:
            score = await self._score_candidate(user, candidate, event)
            scored_candidates.append(score)

        # Sort by score
        scored_candidates.sort(key=lambda x: -x.score)

        # Take top candidates, leaving room for serendipity slots
        deterministic_slots = size - self.serendipity_slots
        shortlist_candidates = scored_candidates[:deterministic_slots]

        # Add serendipity slots (random picks from remaining)
        remaining = scored_candidates[deterministic_slots:]
        if remaining and self.serendipity_slots > 0:
            serendipity_picks = random.sample(
                remaining,
                min(self.serendipity_slots, len(remaining))
            )
            for pick in serendipity_picks:
                pick.serendipity_score = 1.0
                pick.reasons.append("Serendipity pick - exploring unexpected match")
            shortlist_candidates.extend(serendipity_picks)

        return Shortlist(
            user_id=user.id,
            event_id=event.id,
            candidates=shortlist_candidates,
            total_pool_size=len(pool),
        )

    async def _score_candidate(
        self,
        user: User,
        candidate: User,
        event: Event,
    ) -> ShortlistCandidate:
        """
        Score a candidate using lightweight heuristics.
        """
        reasons = []

        # 1. Topic overlap score
        topic_overlap = await self.kg.compute_user_similarity(user.id, candidate.id)
        if topic_overlap > 0.3:
            reasons.append(f"Topic overlap: {topic_overlap:.0%}")

        # 2. Goal alignment score
        goal_alignment = self._compute_goal_alignment(user, candidate, event)
        if goal_alignment > 0.3:
            reasons.append(f"Goal alignment: {goal_alignment:.0%}")

        # 3. Context-specific heuristics
        context_score, context_reasons = await self._apply_context_heuristics(
            user, candidate, event
        )
        reasons.extend(context_reasons)

        # 4. Partial overlap bonus (sweet spot: not too similar, not too different)
        partial_overlap_bonus = 0.0
        if 0.2 <= topic_overlap <= 0.5:
            partial_overlap_bonus = 0.2
            reasons.append("Good partial overlap")

        # Combine scores
        combined_score = (
            topic_overlap * 0.3 +
            goal_alignment * 0.3 +
            context_score * 0.2 +
            partial_overlap_bonus +
            random.uniform(0, 0.1)  # Small random factor
        )

        return ShortlistCandidate(
            user_id=candidate.id,
            score=combined_score,
            topic_overlap=topic_overlap,
            goal_alignment=goal_alignment,
            serendipity_score=0.0,
            reasons=reasons,
        )

    def _compute_goal_alignment(
        self,
        user: User,
        candidate: User,
        event: Event,
    ) -> float:
        """Compute how aligned the users' stated goals are."""
        user_goals = set(g.lower() for g in user.profile.looking_for)
        candidate_goals = set(g.lower() for g in candidate.profile.looking_for)

        if not user_goals or not candidate_goals:
            return 0.3  # Neutral if no goals stated

        # Check for complementary goals
        complementary_pairs = [
            ("mentor", "mentee"),
            ("co-founder", "co-founder"),
            ("investor", "startup"),
            ("hiring", "job"),
            ("teacher", "learner"),
        ]

        for goal_a, goal_b in complementary_pairs:
            if (
                (goal_a in user_goals and goal_b in candidate_goals) or
                (goal_b in user_goals and goal_a in candidate_goals)
            ):
                return 0.9

        # Check for direct overlap
        overlap = user_goals & candidate_goals
        if overlap:
            return 0.7

        return 0.3

    async def _apply_context_heuristics(
        self,
        user: User,
        candidate: User,
        event: Event,
    ) -> tuple[float, list[str]]:
        """
        Apply context-specific heuristics based on event type.
        """
        reasons = []
        score = 0.5  # Default neutral score

        if event.event_type == EventType.PROFESSIONAL:
            # Professional context - weight expertise matching higher
            user_expertise = await self.kg.get_expertise_areas(user.id)
            candidate_gaps = await self.kg.get_knowledge_gaps(candidate.id)

            user_expertise_areas = set(e.area.lower() for e in user_expertise)
            candidate_gap_areas = set(g.area.lower() for g in candidate_gaps)

            # Check if user's expertise matches candidate's gaps
            match = user_expertise_areas & candidate_gap_areas
            if match:
                score += 0.3
                reasons.append(f"Expertise-gap match: {list(match)[0]}")

        elif event.event_type == EventType.ROMANTIC:
            # Romantic context - different heuristics apply
            # (In a full implementation, this would consider preferences)
            score = 0.5
            reasons.append("Romantic context - baseline scoring")

        elif event.event_type == EventType.FRIENDSHIP:
            # Friendship context - weight shared interests higher
            user_topics = await self.kg.discover_topics(user.id, limit=10)
            candidate_topics = await self.kg.discover_topics(candidate.id, limit=10)

            user_topic_names = set(t.name.lower() for t in user_topics)
            candidate_topic_names = set(t.name.lower() for t in candidate_topics)

            overlap = user_topic_names & candidate_topic_names
            if len(overlap) >= 3:
                score += 0.2
                reasons.append("Multiple shared interests")

        return score, reasons

    async def generate_all_shortlists(
        self,
        pool: list[User],
        event: Event,
    ) -> dict[UUID, Shortlist]:
        """
        Generate shortlists for all users in a pool.
        """
        shortlists = {}

        for user in pool:
            shortlist = await self.generate_shortlist(user, pool, event)
            shortlists[user.id] = shortlist

        return shortlists

    def get_pairs_to_evaluate(
        self,
        shortlists: dict[UUID, Shortlist],
    ) -> list[tuple[UUID, UUID]]:
        """
        Get unique pairs that need agent-to-agent conversation.

        Returns pairs where at least one user has the other on their shortlist.
        """
        pairs_set = set()

        for user_id, shortlist in shortlists.items():
            for candidate in shortlist.candidates:
                # Create ordered pair to avoid duplicates
                pair = tuple(sorted([str(user_id), str(candidate.user_id)]))
                pairs_set.add(pair)

        return [
            (UUID(pair[0]), UUID(pair[1]))
            for pair in pairs_set
        ]

"""
Feedback Service.

Collects and aggregates feedback on connection briefs for future learning.
Note: Learning from feedback is out of V1 scope - this service only collects.
"""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID, uuid4

from ..models.feedback import (
    AggregatedEventFeedback,
    ConnectionOutcome,
    Feedback,
    FeedbackPrompt,
    FeedbackType,
)


class FeedbackService:
    """
    Service for collecting feedback on connection briefs.

    Feedback is:
    - Per-user, not shared with the other party
    - Used only to evaluate brief quality in aggregate
    - Collected post-event (typically next day)
    """

    def __init__(self):
        # In-memory storage for demo purposes
        # In production, this would be a database
        self._feedback: dict[UUID, Feedback] = {}
        self._prompts: dict[UUID, FeedbackPrompt] = {}

    async def create_feedback_prompt(
        self,
        user_id: UUID,
        event_id: UUID,
        exchange_id: UUID,
        delay_hours: int = 24,
    ) -> FeedbackPrompt:
        """
        Schedule a feedback prompt for a user.
        Typically scheduled for the day after the event.
        """
        prompt = FeedbackPrompt(
            user_id=user_id,
            event_id=event_id,
            exchange_id=exchange_id,
            scheduled_for=datetime.utcnow() + timedelta(hours=delay_hours),
        )

        self._prompts[prompt.id] = prompt
        return prompt

    async def get_pending_prompts(
        self,
        user_id: Optional[UUID] = None,
        event_id: Optional[UUID] = None,
    ) -> list[FeedbackPrompt]:
        """Get pending feedback prompts, optionally filtered."""
        now = datetime.utcnow()
        prompts = []

        for prompt in self._prompts.values():
            if prompt.completed:
                continue
            if prompt.scheduled_for > now:
                continue
            if user_id and prompt.user_id != user_id:
                continue
            if event_id and prompt.event_id != event_id:
                continue
            prompts.append(prompt)

        return prompts

    async def submit_feedback(
        self,
        user_id: UUID,
        other_user_id: UUID,
        brief_id: UUID,
        event_id: UUID,
        exchange_occurred: bool,
        conversation_occurred: bool = False,
        outcome: Optional[ConnectionOutcome] = None,
        rating: Optional[FeedbackType] = None,
        brief_was_useful: Optional[bool] = None,
        found_something_unexpected: Optional[bool] = None,
        conversation_starters_helped: Optional[bool] = None,
        what_worked: Optional[str] = None,
        what_didnt_work: Optional[str] = None,
        additional_comments: Optional[str] = None,
    ) -> Feedback:
        """
        Submit feedback for a connection.
        """
        feedback = Feedback(
            user_id=user_id,
            other_user_id=other_user_id,
            brief_id=brief_id,
            event_id=event_id,
            exchange_occurred=exchange_occurred,
            conversation_occurred=conversation_occurred,
            outcome=outcome,
            rating=rating,
            brief_was_useful=brief_was_useful,
            found_something_unexpected=found_something_unexpected,
            conversation_starters_helped=conversation_starters_helped,
            what_worked=what_worked,
            what_didnt_work=what_didnt_work,
            additional_comments=additional_comments,
            submitted_at=datetime.utcnow(),
        )

        self._feedback[feedback.id] = feedback

        # Mark any related prompts as completed
        for prompt in self._prompts.values():
            if (
                prompt.user_id == user_id and
                prompt.event_id == event_id and
                not prompt.completed
            ):
                prompt.completed = True

        return feedback

    async def get_user_feedback(
        self,
        user_id: UUID,
        event_id: Optional[UUID] = None,
    ) -> list[Feedback]:
        """Get all feedback submitted by a user."""
        feedback_list = []
        for feedback in self._feedback.values():
            if feedback.user_id != user_id:
                continue
            if event_id and feedback.event_id != event_id:
                continue
            feedback_list.append(feedback)
        return feedback_list

    async def aggregate_event_feedback(
        self,
        event_id: UUID,
    ) -> AggregatedEventFeedback:
        """
        Aggregate all feedback for an event into metrics.

        Metrics:
        - Brief Utility Rate: % who found brief useful
        - "Holy Shit" Rate: % who found unexpected connection
        - Exchange Rate: % who actually exchanged
        - Conversation Rate: % of exchanges that led to conversation
        - Positive Feedback Rate: % thumbs up
        """
        event_feedback = [
            f for f in self._feedback.values()
            if f.event_id == event_id
        ]

        total = len(event_feedback)
        if total == 0:
            return AggregatedEventFeedback(event_id=event_id)

        # Count exchanges
        exchanges = sum(1 for f in event_feedback if f.exchange_occurred)

        # Count conversations
        conversations = sum(1 for f in event_feedback if f.conversation_occurred)

        # Count ratings
        thumbs_up = sum(
            1 for f in event_feedback
            if f.rating == FeedbackType.THUMBS_UP
        )
        thumbs_down = sum(
            1 for f in event_feedback
            if f.rating == FeedbackType.THUMBS_DOWN
        )
        skips = sum(
            1 for f in event_feedback
            if f.rating == FeedbackType.SKIP
        )

        # Count utility
        useful_count = sum(
            1 for f in event_feedback
            if f.brief_was_useful is True
        )
        useful_respondents = sum(
            1 for f in event_feedback
            if f.brief_was_useful is not None
        )

        # Count "holy shit" moments
        unexpected_count = sum(
            1 for f in event_feedback
            if f.found_something_unexpected is True
        )
        unexpected_respondents = sum(
            1 for f in event_feedback
            if f.found_something_unexpected is not None
        )

        # Calculate rates
        response_rate = total / max(exchanges, 1)  # Approximate
        conversation_rate = conversations / max(exchanges, 1)
        positive_rate = thumbs_up / max(thumbs_up + thumbs_down, 1)
        utility_rate = useful_count / max(useful_respondents, 1)
        holy_shit_rate = unexpected_count / max(unexpected_respondents, 1)

        return AggregatedEventFeedback(
            event_id=event_id,
            total_exchanges=exchanges,
            feedback_responses=total,
            response_rate=response_rate,
            conversations_occurred=conversations,
            conversation_rate=conversation_rate,
            thumbs_up_count=thumbs_up,
            thumbs_down_count=thumbs_down,
            skip_count=skips,
            positive_rate=positive_rate,
            brief_utility_rate=utility_rate,
            holy_shit_rate=holy_shit_rate,
        )

    async def get_feedback_summary(
        self,
        event_id: UUID,
    ) -> dict:
        """
        Get a human-readable summary of event feedback.
        """
        aggregated = await self.aggregate_event_feedback(event_id)

        return {
            "event_id": str(event_id),
            "total_responses": aggregated.feedback_responses,
            "metrics": {
                "brief_utility_rate": f"{aggregated.brief_utility_rate:.0%}",
                "holy_shit_rate": f"{aggregated.holy_shit_rate:.0%}",
                "conversation_rate": f"{aggregated.conversation_rate:.0%}",
                "positive_feedback_rate": f"{aggregated.positive_rate:.0%}",
            },
            "targets": {
                "brief_utility_rate": ">60%",
                "exchange_rate": ">50%",
                "conversation_rate": ">80%",
                "positive_feedback_rate": ">50%",
                "holy_shit_rate": ">20%",
            },
            "meeting_targets": {
                "brief_utility": aggregated.brief_utility_rate > 0.6,
                "conversation": aggregated.conversation_rate > 0.8,
                "positive": aggregated.positive_rate > 0.5,
                "holy_shit": aggregated.holy_shit_rate > 0.2,
            },
        }

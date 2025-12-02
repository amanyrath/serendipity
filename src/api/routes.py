"""
API Routes for Serendipity.

Provides endpoints for:
- User management
- Event management
- Brief retrieval (for mobile app)
- QR exchange
- Feedback collection
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from pydantic import BaseModel, Field

from ..models.brief import ConfidenceLevel
from ..models.event import Event, EventStatus, EventType
from ..models.feedback import ConnectionOutcome, FeedbackType
from ..models.knowledge_graph import (
    Expertise,
    FiveByFiveMatrix,
    KnowledgeGap,
    Position,
    Question,
)
from ..models.user import (
    KnowledgeSourceType,
    PrivacyLevel,
    PrivacySettings,
    User,
    UserProfile,
)

# Create routers
users_router = APIRouter(prefix="/users", tags=["users"])
events_router = APIRouter(prefix="/events", tags=["events"])
briefs_router = APIRouter(prefix="/briefs", tags=["briefs"])
exchange_router = APIRouter(prefix="/exchange", tags=["exchange"])
feedback_router = APIRouter(prefix="/feedback", tags=["feedback"])


# ============= Request/Response Models =============

class CreateUserRequest(BaseModel):
    """Request to create a new user."""

    email: str
    display_name: str
    bio: Optional[str] = None
    location: Optional[str] = None
    professional_context: Optional[str] = None
    looking_for: list[str] = Field(default_factory=list)
    knowledge_source_type: KnowledgeSourceType = KnowledgeSourceType.FIVE_BY_FIVE
    privacy_level: PrivacyLevel = PrivacyLevel.CONSERVATIVE


class UpdatePrivacyRequest(BaseModel):
    """Request to update privacy settings."""

    default_level: Optional[PrivacyLevel] = None
    excluded_topics: Optional[list[str]] = None
    allow_position_sharing: Optional[bool] = None
    allow_question_sharing: Optional[bool] = None


class FiveByFiveRequest(BaseModel):
    """Request to submit 5x5 matrix data."""

    active_questions: list[dict] = Field(default_factory=list)  # question, domain, urgency
    spiky_positions: list[dict] = Field(default_factory=list)  # statement, domain, spikiness
    recent_insights: list[str] = Field(default_factory=list)
    knowledge_gaps: list[dict] = Field(default_factory=list)  # area, description, importance
    expertise_claims: list[dict] = Field(default_factory=list)  # area, description, depth


class CreateEventRequest(BaseModel):
    """Request to create an event."""

    name: str
    description: Optional[str] = None
    event_type: EventType = EventType.GENERAL
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    location: Optional[str] = None
    is_virtual: bool = False
    max_attendees: Optional[int] = None
    shortlist_size: int = 20


class ExchangeRequest(BaseModel):
    """Request to exchange briefs via QR code."""

    initiator_user_id: UUID
    scanned_user_id: UUID
    event_id: UUID


class FeedbackRequest(BaseModel):
    """Request to submit feedback."""

    other_user_id: UUID
    brief_id: UUID
    event_id: UUID
    exchange_occurred: bool
    conversation_occurred: bool = False
    outcome: Optional[ConnectionOutcome] = None
    rating: Optional[FeedbackType] = None
    brief_was_useful: Optional[bool] = None
    found_something_unexpected: Optional[bool] = None
    conversation_starters_helped: Optional[bool] = None
    what_worked: Optional[str] = None
    what_didnt_work: Optional[str] = None


# ============= In-Memory Storage (for demo) =============
# In production, this would be replaced with a database

_users: dict[UUID, User] = {}
_events: dict[UUID, Event] = {}
_event_users: dict[UUID, list[UUID]] = {}  # event_id -> [user_ids]
_matrices: dict[UUID, FiveByFiveMatrix] = {}


# ============= User Endpoints =============

@users_router.post("/", response_model=dict)
async def create_user(request: CreateUserRequest):
    """Create a new user."""
    profile = UserProfile(
        display_name=request.display_name,
        bio=request.bio,
        location=request.location,
        professional_context=request.professional_context,
        looking_for=request.looking_for,
    )

    privacy = PrivacySettings(default_level=request.privacy_level)

    user = User(
        email=request.email,
        profile=profile,
        knowledge_source_type=request.knowledge_source_type,
        privacy_settings=privacy,
    )

    _users[user.id] = user

    return {
        "id": str(user.id),
        "email": user.email,
        "profile": {
            "display_name": profile.display_name,
            "bio": profile.bio,
            "looking_for": profile.looking_for,
        },
        "knowledge_source_type": user.knowledge_source_type.value,
        "created_at": user.created_at.isoformat(),
    }


@users_router.get("/{user_id}")
async def get_user(user_id: UUID):
    """Get a user by ID."""
    user = _users.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "id": str(user.id),
        "email": user.email,
        "profile": {
            "display_name": user.profile.display_name,
            "bio": user.profile.bio,
            "looking_for": user.profile.looking_for,
        },
        "knowledge_source_type": user.knowledge_source_type.value,
    }


@users_router.put("/{user_id}/privacy")
async def update_privacy(user_id: UUID, request: UpdatePrivacyRequest):
    """Update user's privacy settings."""
    user = _users.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if request.default_level:
        user.privacy_settings.default_level = request.default_level
    if request.excluded_topics is not None:
        user.privacy_settings.excluded_topics = request.excluded_topics
    if request.allow_position_sharing is not None:
        user.privacy_settings.allow_position_sharing = request.allow_position_sharing
    if request.allow_question_sharing is not None:
        user.privacy_settings.allow_question_sharing = request.allow_question_sharing

    return {"status": "updated", "privacy_settings": user.privacy_settings.model_dump()}


@users_router.post("/{user_id}/five-by-five")
async def submit_five_by_five(user_id: UUID, request: FiveByFiveRequest):
    """Submit 5x5 matrix data for a user."""
    user = _users.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Convert request data to model objects
    questions = [
        Question(
            question=q.get("question", ""),
            domain=q.get("domain", "general"),
            urgency=q.get("urgency", 0.5),
        )
        for q in request.active_questions[:5]
    ]

    positions = [
        Position(
            statement=p.get("statement", ""),
            domain=p.get("domain", "general"),
            spikiness=p.get("spikiness", 0.5),
        )
        for p in request.spiky_positions[:5]
    ]

    gaps = [
        KnowledgeGap(
            area=g.get("area", ""),
            description=g.get("description", ""),
            importance=g.get("importance", 0.5),
        )
        for g in request.knowledge_gaps[:5]
    ]

    expertise = [
        Expertise(
            area=e.get("area", ""),
            description=e.get("description", ""),
            depth=e.get("depth", 0.5),
        )
        for e in request.expertise_claims[:5]
    ]

    matrix = FiveByFiveMatrix(
        user_id=user_id,
        active_questions=questions,
        spiky_positions=positions,
        recent_insights=request.recent_insights[:5],
        knowledge_gaps=gaps,
        expertise_claims=expertise,
    )

    _matrices[user_id] = matrix

    return {
        "status": "submitted",
        "user_id": str(user_id),
        "items_count": {
            "questions": len(questions),
            "positions": len(positions),
            "insights": len(request.recent_insights[:5]),
            "gaps": len(gaps),
            "expertise": len(expertise),
        },
    }


# ============= Event Endpoints =============

@events_router.post("/", response_model=dict)
async def create_event(request: CreateEventRequest):
    """Create a new event."""
    event = Event(
        name=request.name,
        description=request.description,
        event_type=request.event_type,
        start_time=request.start_time,
        end_time=request.end_time,
        location=request.location,
        is_virtual=request.is_virtual,
        max_attendees=request.max_attendees,
        shortlist_size=request.shortlist_size,
    )

    _events[event.id] = event
    _event_users[event.id] = []

    return {
        "id": str(event.id),
        "name": event.name,
        "status": event.status.value,
        "event_type": event.event_type.value,
        "shortlist_size": event.shortlist_size,
        "created_at": event.created_at.isoformat(),
    }


@events_router.get("/{event_id}")
async def get_event(event_id: UUID):
    """Get an event by ID."""
    event = _events.get(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    return {
        "id": str(event.id),
        "name": event.name,
        "description": event.description,
        "status": event.status.value,
        "event_type": event.event_type.value,
        "attendee_count": len(_event_users.get(event_id, [])),
        "briefs_generated": event.briefs_generated,
    }


@events_router.post("/{event_id}/join")
async def join_event(event_id: UUID, user_id: UUID):
    """Add a user to an event."""
    event = _events.get(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    user = _users.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if event_id not in _event_users:
        _event_users[event_id] = []

    if user_id not in _event_users[event_id]:
        _event_users[event_id].append(user_id)

    return {
        "status": "joined",
        "event_id": str(event_id),
        "user_id": str(user_id),
        "total_attendees": len(_event_users[event_id]),
    }


@events_router.post("/{event_id}/process")
async def process_event(event_id: UUID, background_tasks: BackgroundTasks):
    """
    Trigger brief generation for an event.
    This runs in the background.
    """
    event = _events.get(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if event.briefs_generated:
        return {"status": "already_processed", "event_id": str(event_id)}

    event.status = EventStatus.PROCESSING
    event.briefs_generation_started_at = datetime.utcnow()

    # In production, this would trigger the matching service
    # background_tasks.add_task(process_event_matching, event_id)

    return {
        "status": "processing_started",
        "event_id": str(event_id),
        "attendee_count": len(_event_users.get(event_id, [])),
    }


@events_router.get("/{event_id}/attendees")
async def get_event_attendees(event_id: UUID):
    """Get all attendees for an event."""
    event = _events.get(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    user_ids = _event_users.get(event_id, [])
    attendees = []

    for uid in user_ids:
        user = _users.get(uid)
        if user:
            attendees.append({
                "id": str(user.id),
                "display_name": user.profile.display_name,
            })

    return {"event_id": str(event_id), "attendees": attendees}


# ============= Brief Endpoints =============

@briefs_router.get("/{user_id}/event/{event_id}")
async def get_user_briefs(user_id: UUID, event_id: UUID):
    """
    Get all briefs for a user at an event.
    Used by mobile app to download briefs for offline use.
    """
    user = _users.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    event = _events.get(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    # In production, this would fetch pre-computed briefs
    return {
        "user_id": str(user_id),
        "event_id": str(event_id),
        "briefs": [],  # Would contain actual briefs
        "downloaded_at": datetime.utcnow().isoformat(),
    }


@briefs_router.get("/{user_id}/pair/{other_user_id}/event/{event_id}")
async def get_pair_brief(user_id: UUID, other_user_id: UUID, event_id: UUID):
    """
    Get the brief for a specific pair.
    Called after QR exchange.
    """
    user = _users.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    other_user = _users.get(other_user_id)
    if not other_user:
        raise HTTPException(status_code=404, detail="Other user not found")

    # In production, this would fetch the pre-computed brief
    return {
        "user_id": str(user_id),
        "other_user_id": str(other_user_id),
        "other_user_name": other_user.profile.display_name,
        "event_id": str(event_id),
        "brief": {
            "headline": f"Worth meeting {other_user.profile.display_name}",
            "why_connect": "Brief not yet generated",
            "conversation_starters": [],
            "confidence": "low",
        },
    }


# ============= Exchange Endpoints =============

@exchange_router.post("/")
async def exchange_briefs(request: ExchangeRequest):
    """
    Record a brief exchange between two users.
    Triggered when one user scans another's QR code.
    """
    initiator = _users.get(request.initiator_user_id)
    scanned = _users.get(request.scanned_user_id)
    event = _events.get(request.event_id)

    if not initiator:
        raise HTTPException(status_code=404, detail="Initiator not found")
    if not scanned:
        raise HTTPException(status_code=404, detail="Scanned user not found")
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    # In production, this would record the exchange and return briefs
    return {
        "status": "exchanged",
        "initiator_id": str(request.initiator_user_id),
        "scanned_id": str(request.scanned_user_id),
        "event_id": str(request.event_id),
        "exchanged_at": datetime.utcnow().isoformat(),
        "brief_for_initiator": {
            "headline": f"Worth meeting {scanned.profile.display_name}",
        },
        "brief_for_scanned": {
            "headline": f"Worth meeting {initiator.profile.display_name}",
        },
    }


@exchange_router.get("/{user_id}/qr-data")
async def get_qr_data(user_id: UUID, event_id: UUID):
    """
    Get data to encode in QR code for a user.
    """
    user = _users.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Return data to encode in QR code
    return {
        "user_id": str(user_id),
        "event_id": str(event_id),
        "display_name": user.profile.display_name,
        "timestamp": datetime.utcnow().isoformat(),
    }


# ============= Feedback Endpoints =============

@feedback_router.post("/{user_id}")
async def submit_feedback(user_id: UUID, request: FeedbackRequest):
    """Submit feedback for a connection."""
    user = _users.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # In production, this would use the FeedbackService
    return {
        "status": "submitted",
        "user_id": str(user_id),
        "other_user_id": str(request.other_user_id),
        "rating": request.rating.value if request.rating else None,
        "submitted_at": datetime.utcnow().isoformat(),
    }


@feedback_router.get("/{user_id}/pending")
async def get_pending_feedback(user_id: UUID, event_id: Optional[UUID] = None):
    """Get pending feedback prompts for a user."""
    user = _users.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # In production, this would query the FeedbackService
    return {
        "user_id": str(user_id),
        "pending_prompts": [],
    }


@feedback_router.get("/event/{event_id}/summary")
async def get_event_feedback_summary(event_id: UUID):
    """Get aggregated feedback summary for an event."""
    event = _events.get(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    # In production, this would aggregate actual feedback
    return {
        "event_id": str(event_id),
        "total_responses": 0,
        "metrics": {
            "brief_utility_rate": "N/A",
            "holy_shit_rate": "N/A",
            "conversation_rate": "N/A",
            "positive_feedback_rate": "N/A",
        },
    }

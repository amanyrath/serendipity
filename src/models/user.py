"""User-related data models."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class KnowledgeSourceType(str, Enum):
    """Type of knowledge source the user has."""

    STRUCTURED_GRAPH = "structured_graph"  # Roam, Logseq - direct graph traversal
    UNSTRUCTURED_NOTES = "unstructured_notes"  # Notion, Obsidian - vectorized
    FIVE_BY_FIVE = "five_by_five"  # Manual 5x5 matrix input


class PrivacyLevel(str, Enum):
    """Privacy level for content sharing."""

    CONSERVATIVE = "conservative"  # Default - share only what's necessary
    MODERATE = "moderate"  # Share themes and summaries freely
    OPEN = "open"  # Share most content except explicitly private


class PrivacySettings(BaseModel):
    """User privacy configuration for agent behavior."""

    default_level: PrivacyLevel = PrivacyLevel.CONSERVATIVE
    excluded_topics: list[str] = Field(default_factory=list)
    excluded_sources: list[str] = Field(default_factory=list)
    allow_position_sharing: bool = True
    allow_question_sharing: bool = True
    allow_expertise_sharing: bool = True
    allow_gap_sharing: bool = True


class UserProfile(BaseModel):
    """Public-facing user profile information."""

    display_name: str
    bio: Optional[str] = None
    location: Optional[str] = None
    professional_context: Optional[str] = None
    looking_for: list[str] = Field(default_factory=list)  # e.g., "co-founder", "mentor"


class User(BaseModel):
    """Core user model."""

    id: UUID = Field(default_factory=uuid4)
    email: str
    profile: UserProfile
    knowledge_source_type: KnowledgeSourceType
    knowledge_source_id: Optional[str] = None  # External ID for connected source
    privacy_settings: PrivacySettings = Field(default_factory=PrivacySettings)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class UserInEvent(BaseModel):
    """User's participation in a specific event."""

    user_id: UUID
    event_id: UUID
    joined_at: datetime = Field(default_factory=datetime.utcnow)
    shortlist_generated: bool = False
    briefs_generated: bool = False
    briefs_downloaded: bool = False

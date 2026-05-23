"""
Pydantic models for request/response validation and serialization.

All API schemas are defined here to maintain a single source of truth
for data contracts between the frontend and backend.
"""

from __future__ import annotations
from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
# Scenario schemas
# ──────────────────────────────────────────────

class PersonaSchema(BaseModel):
    """Defines the AI agent's persona for a scenario."""
    name: str = Field(..., description="Display name of the AI persona")
    role: str = Field(..., description="Role the persona assumes during the call")
    tone: str = Field(..., description="Conversational tone directive")


class ScenarioSchema(BaseModel):
    """Complete scenario configuration loaded from a JSON file."""
    id: str = Field(..., description="Unique scenario identifier (slug)")
    name: str = Field(..., description="Human-readable scenario name")
    description: str = Field(..., description="Short description of the scenario's purpose")
    persona: PersonaSchema
    first_message: str = Field(..., description="Opening message template (supports {contact_name})")
    system_prompt: str = Field(..., description="System prompt template (supports {contact_name})")
    goal: str = Field(..., description="Primary objective of the call")
    end_conditions: list[str] = Field(..., description="Conditions that signal call completion")


class ScenarioListItem(BaseModel):
    """Lightweight scenario summary for the listing endpoint."""
    id: str
    name: str
    description: str
    persona_name: str
    goal: str


# ──────────────────────────────────────────────
# Session schemas (OpenAI Realtime API)
# ──────────────────────────────────────────────

class SessionRequest(BaseModel):
    """Request body for creating an OpenAI Realtime session."""
    scenario_id: str = Field(..., description="ID of the scenario to use")
    contact_name: str = Field(..., description="Name of the contact", min_length=1)


class SessionResponse(BaseModel):
    """Response containing the ephemeral client_secret for WebRTC connection."""
    model_config = {"populate_by_name": True}

    client_secret: dict = Field(
        ...,
        description="Ephemeral client_secret object from OpenAI (contains 'value' and 'expires_at')",
    )
    session_id: str = Field(..., description="OpenAI Realtime session ID")
    scenario_name: str = Field(..., description="Name of the selected scenario")
    system_prompt: str = Field("", description="System prompt for the frontend to send via session.update")
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ──────────────────────────────────────────────
# Error schemas
# ──────────────────────────────────────────────

class ErrorResponse(BaseModel):
    """Standard error response body."""
    detail: str
    status_code: int

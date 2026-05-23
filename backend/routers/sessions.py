"""
Sessions router.

Provides the endpoint for creating OpenAI Realtime API sessions
and the WebSocket endpoint for real-time call status updates.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status

import httpx

from backend.models.schemas import (
    ErrorResponse,
    SessionRequest,
    SessionResponse,
)
from backend.services.realtime_service import RealtimeService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Sessions"])


# ──────────────────────────────────────────────
# WebSocket connection manager
# ──────────────────────────────────────────────

class ConnectionManager:
    """Manages active WebSocket connections for real-time call status updates."""

    def __init__(self) -> None:
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("WebSocket connected. Total connections: %d", len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a WebSocket connection from the active pool."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info("WebSocket disconnected. Total connections: %d", len(self.active_connections))

    async def broadcast(self, message: dict) -> None:
        """Broadcast a message to all active WebSocket connections."""
        disconnected: list[WebSocket] = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.disconnect(conn)


manager = ConnectionManager()


def get_realtime_service() -> RealtimeService:
    """Dependency that provides a RealtimeService instance."""
    return RealtimeService()


# ──────────────────────────────────────────────
# REST endpoint
# ──────────────────────────────────────────────

@router.post(
    "/sessions",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        404: {"model": ErrorResponse, "description": "Scenario not found"},
        502: {"model": ErrorResponse, "description": "OpenAI API error"},
    },
    summary="Create an OpenAI Realtime session",
)
async def create_session(
    request: SessionRequest,
    service: RealtimeService = Depends(get_realtime_service),
) -> SessionResponse:
    """
    Create a new OpenAI Realtime API session for browser-based voice calls.

    The frontend sends a scenario_id and contact_name. This endpoint loads
    the scenario, builds the system prompt, calls the OpenAI Realtime
    sessions endpoint, and returns the ephemeral client_secret needed by the
    frontend to establish a direct WebRTC connection to OpenAI.
    """
    scenario = service.get_scenario(request.scenario_id)
    if scenario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario not found: {request.scenario_id}",
        )

    try:
        session_data = await service.create_session(scenario, request.contact_name)
    except httpx.HTTPStatusError as exc:
        logger.error(
            "OpenAI Realtime API error: %s — %s",
            exc.response.status_code,
            exc.response.text,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"OpenAI API returned {exc.response.status_code}: {exc.response.text}",
        )

    client_secret = session_data.get("client_secret", {})
    session_id = session_data.get("id", "unknown")

    logger.info(
        "Session created: session_id=%s, scenario=%s, contact=%s",
        session_id,
        request.scenario_id,
        request.contact_name,
    )

    return SessionResponse(
        client_secret=client_secret,
        session_id=session_id,
        scenario_name=scenario.name,
        system_prompt=session_data.get("_system_prompt", ""),
    )


# ──────────────────────────────────────────────
# WebSocket endpoint
# ──────────────────────────────────────────────

@router.websocket("/ws/call-status")
async def websocket_call_status(websocket: WebSocket) -> None:
    """
    WebSocket endpoint for real-time call status updates.

    Clients connect here to receive push notifications whenever
    a call status changes. The connection stays alive until the
    client disconnects.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive — listen for client messages (e.g., pings)
            data = await websocket.receive_text()
            # Echo acknowledgement for any client message
            await websocket.send_json({"type": "ack", "data": data})
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("Client disconnected from WebSocket")

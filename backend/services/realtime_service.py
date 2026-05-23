"""
OpenAI Realtime API service layer.

Encapsulates all interactions with the OpenAI Realtime API and manages
scenario loading from local JSON files. Replaces the previous Vapi service.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional

import httpx

from backend.config import settings
from backend.models.schemas import ScenarioListItem, ScenarioSchema

logger = logging.getLogger(__name__)

OPENAI_REALTIME_URL = "https://api.openai.com/v1/realtime/client_secrets"
OPENAI_REALTIME_MODEL = "gpt-realtime-2"


class RealtimeService:
    """
    Service class for interacting with the OpenAI Realtime API and managing
    scenario configurations.
    """

    def __init__(self) -> None:
        self._api_key: str = settings.OPENAI_API_KEY
        self._scenarios_dir: Path = settings.SCENARIOS_DIR
        self._scenarios_cache: dict[str, ScenarioSchema] = {}
        self._load_scenarios()

    # ──────────────────────────────────────────
    # Scenario management
    # ──────────────────────────────────────────

    def _load_scenarios(self) -> None:
        """Load and validate all scenario JSON files from the scenarios directory."""
        if not self._scenarios_dir.exists():
            logger.warning("Scenarios directory does not exist: %s", self._scenarios_dir)
            return

        for json_file in sorted(self._scenarios_dir.glob("*.json")):
            try:
                raw = json.loads(json_file.read_text(encoding="utf-8"))
                scenario = ScenarioSchema(**raw)
                self._scenarios_cache[scenario.id] = scenario
                logger.info("Loaded scenario: %s (%s)", scenario.id, scenario.name)
            except (json.JSONDecodeError, ValueError) as exc:
                logger.error("Failed to load scenario %s: %s", json_file.name, exc)

    def list_scenarios(self) -> list[ScenarioListItem]:
        """Return a lightweight list of all available scenarios."""
        return [
            ScenarioListItem(
                id=s.id,
                name=s.name,
                description=s.description,
                persona_name=s.persona.name,
                goal=s.goal,
            )
            for s in self._scenarios_cache.values()
        ]

    def get_scenario(self, scenario_id: str) -> Optional[ScenarioSchema]:
        """Retrieve a full scenario configuration by ID."""
        return self._scenarios_cache.get(scenario_id)

    # ──────────────────────────────────────────
    # OpenAI Realtime session creation
    # ──────────────────────────────────────────

    async def create_session(
        self, scenario: ScenarioSchema, contact_name: str
    ) -> dict[str, Any]:
        """
        Create an OpenAI Realtime API session with WebRTC transport.

        Calls POST https://api.openai.com/v1/realtime/sessions with the
        scenario's system prompt (contact_name interpolated) and returns the
        full session response including the ephemeral client_secret needed
        by the frontend to establish a WebRTC connection.

        Args:
            scenario: The scenario configuration to use.
            contact_name: Name of the contact (interpolated into the system prompt).

        Returns:
            The full OpenAI session response dict, including client_secret.

        Raises:
            httpx.HTTPStatusError: If the OpenAI API returns an error.
        """
        system_prompt = scenario.system_prompt.replace("{contact_name}", contact_name)
        first_message = scenario.first_message.replace("{contact_name}", contact_name)

        # Prepend the first message instruction to the system prompt so the
        # agent knows how to greet the user when the session starts.
        full_instructions = (
            f"{system_prompt}\n\n"
            f"IMPORTANT: When the conversation begins, immediately greet the user "
            f"with the following opening message (do not wait for them to speak first):\n"
            f'"{first_message}"'
        )

        # The GA client_secrets endpoint accepts an empty body.
        # Model, voice, instructions, etc. are configured later via
        # session.update over the WebRTC data channel.
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                OPENAI_REALTIME_URL,
                json={},
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()

        # GA response shape:
        #   { "value": "ek_...", "expires_at": ..., "session": { "id": "sess_...", ... } }
        # Restructure for the frontend / router which expects client_secret.value
        session_id = data.get("session", {}).get("id", "unknown")

        logger.info(
            "Realtime session created: session_id=%s, scenario=%s, contact=%s",
            session_id,
            scenario.id,
            contact_name,
        )

        return {
            "client_secret": {
                "value": data["value"],
                "expires_at": data["expires_at"],
            },
            "id": session_id,
            "_system_prompt": full_instructions,
        }

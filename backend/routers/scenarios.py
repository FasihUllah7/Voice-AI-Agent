"""
Scenarios router.

Provides endpoints for retrieving available voice agent scenario
configurations. All business logic is delegated to RealtimeService.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from backend.models.schemas import ScenarioListItem, ScenarioSchema
from backend.services.realtime_service import RealtimeService

router = APIRouter(prefix="/scenarios", tags=["Scenarios"])


def get_realtime_service() -> RealtimeService:
    """Dependency that provides a RealtimeService instance."""
    return RealtimeService()


@router.get(
    "",
    response_model=list[ScenarioListItem],
    status_code=status.HTTP_200_OK,
    summary="List all scenarios",
)
async def list_scenarios(
    service: RealtimeService = Depends(get_realtime_service),
) -> list[ScenarioListItem]:
    """
    Return a list of all available voice agent scenarios.

    Each scenario defines a persona, conversation script, and goal for
    the AI agent to follow during a voice call.
    """
    return service.list_scenarios()


@router.get(
    "/{scenario_id}",
    response_model=ScenarioSchema,
    status_code=status.HTTP_200_OK,
    summary="Get scenario details",
)
async def get_scenario(
    scenario_id: str,
    service: RealtimeService = Depends(get_realtime_service),
) -> ScenarioSchema:
    """
    Return the full configuration for a specific scenario by ID.

    Includes persona details, system prompt, first message template,
    goal, and end conditions.
    """
    scenario = service.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario not found: {scenario_id}",
        )
    return scenario

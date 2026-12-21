
import httpx

from fastapi import APIRouter, Depends, HTTPException

from app.gateway.schemas import ChatCompletionRequest
from app.providers.registry import provider_registry
from app.api.dependencies import get_current_team
from app.models.entities import Team


router = APIRouter(tags=["LLM Gateway"])


@router.post("/v1/chat/completions")
async def create_chat_completion(
    request: ChatCompletionRequest,
    current_team: Team = Depends(get_current_team),
):
    # The request is authenticated and associated with a team.
    provider, model_name = provider_registry.resolve_model(
        request.model
    )

    if provider is None:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "provider_not_configured",
                "message": (
                    f"No configured provider found for "
                    f"model '{request.model}'"
                ),
            },
        )

    try:
        result = await provider.chat_completion(
            model=model_name,
            messages=[
                message.model_dump()
                for message in request.messages
            ],
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )

        return result

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail={
                "error": "provider_timeout",
                "message": "The selected provider timed out.",
            },
        )

    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error": "provider_error",
                "provider": provider.name,
                "upstream_status": exc.response.status_code,
            },
        )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail={
                "error": "provider_connection_error",
                "provider": provider.name,
            },
        )

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import generate_api_key, hash_api_key
from app.models.entities import APIKey, Team


router = APIRouter(prefix="/api/eval", tags=["Evaluation Hooks"])


class TeamCreateRequest(BaseModel):
    rpm: int = Field(default=60, ge=1)
    budget_inr: Decimal = Field(default=Decimal("1000.00"), gt=0)
    blocked_topics: list[str] = Field(default_factory=list)


@router.post("/team")
async def create_evaluation_team(
    payload: TeamCreateRequest | None = None,
    db: AsyncSession = Depends(get_db),
):
    if not settings.eval_hooks_enabled:
        raise HTTPException(
            status_code=404,
            detail="Evaluation hooks are disabled",
        )

    payload = payload or TeamCreateRequest()

    raw_key = generate_api_key()

    team = Team(
        name=f"eval-team-{uuid.uuid4().hex[:12]}",
        rpm_limit=payload.rpm,
        budget_inr=payload.budget_inr,
        blocked_topics=payload.blocked_topics,
    )

    db.add(team)
    await db.flush()

    api_key = APIKey(
        team_id=team.id,
        name="evaluation-key",
        key_prefix=raw_key[:16],
        key_hash=hash_api_key(raw_key),
        rpm_limit=payload.rpm,
    )

    db.add(api_key)

    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    return {"api_key": raw_key}
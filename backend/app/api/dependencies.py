from datetime import datetime, timezone

from fastapi import Depends, Header, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import hash_api_key
from app.models.entities import APIKey, Team
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

bearer_scheme = HTTPBearer(auto_error=False)

async def get_current_team(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Team:

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid API key",
        )

    raw_key = credentials.credentials.strip()

    if not raw_key:
        raise HTTPException(status_code=401, detail="Invalid API key")

    key_hash = hash_api_key(raw_key)
    now = datetime.now(timezone.utc)

    query = (
        select(Team)
        .join(APIKey, APIKey.team_id == Team.id)
        .where(
            APIKey.key_hash == key_hash,
            APIKey.is_active.is_(True),
            Team.is_active.is_(True),
            or_(
                APIKey.expires_at.is_(None),
                APIKey.expires_at > now,
            ),
        )
    )

    result = await db.execute(query)
    team = result.scalar_one_or_none()

    if team is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired API key",
        )

    return team
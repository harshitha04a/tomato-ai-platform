import uuid

from datetime import datetime
from decimal import Decimal
from pgvector.sqlalchemy import Vector
from sqlalchemy import UniqueConstraint

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Uuid

from app.core.database import Base


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    rpm_limit: Mapped[int] = mapped_column(Integer, default=60)

    budget_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("1000.00")
    )

    blocked_topics: Mapped[list] = mapped_column(JSON, default=list)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class APIKey(Base):
    __tablename__ = "api_keys"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id"), nullable=False, index=True
    )

    name: Mapped[str] = mapped_column(String(100), default="default")

    key_prefix: Mapped[str] = mapped_column(String(16), nullable=False)

    key_hash: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    rpm_limit: Mapped[int] = mapped_column(
    Integer,
    nullable=False,
    default=60,
        )


class ProviderConfig(Base):
    __tablename__ = "provider_configs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    base_url: Mapped[str] = mapped_column(Text, nullable=False)

    default_model: Mapped[str] = mapped_column(String(150), nullable=False)

    credential_env_var: Mapped[str | None] = mapped_column(
        String(150), nullable=True
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class RoutingPolicy(Base):
    __tablename__ = "routing_policies"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id"), unique=True, nullable=False
    )

    strategy: Mapped[str] = mapped_column(
        String(30), default="best_quality"
    )

    preferred_providers: Mapped[list] = mapped_column(JSON, default=list)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class UsageRecord(Base):
    __tablename__ = "usage_records"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id"), nullable=False, index=True
    )

    provider: Mapped[str] = mapped_column(String(100), nullable=False)

    model: Mapped[str] = mapped_column(String(150), nullable=False)

    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)

    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)

    total_tokens: Mapped[int] = mapped_column(Integer, default=0)

    cost_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 6), default=Decimal("0")
    )

    latency_ms: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
class PromptTemplate(Base):
    __tablename__ = "prompt_templates"

    __table_args__ = (
        UniqueConstraint("team_id", "name", name="uq_team_prompt_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id"), nullable=False, index=True
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)

    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    variables: Mapped[list] = mapped_column(JSON, default=list)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PromptVersion(Base):
    __tablename__ = "prompt_versions"

    __table_args__ = (
        UniqueConstraint(
            "template_id", "version", name="uq_prompt_template_version"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    template_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("prompt_templates.id"), nullable=False, index=True
    )

    version: Mapped[int] = mapped_column(Integer, nullable=False)

    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)

    model_config: Mapped[dict] = mapped_column(JSON, default=dict)

    is_promoted: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class EvaluationDataset(Base):
    __tablename__ = "evaluation_datasets"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id"), nullable=False, index=True
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)

    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    examples: Mapped[list] = mapped_column(JSON, default=list)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evaluation_datasets.id"), nullable=False, index=True
    )

    prompt_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("prompt_versions.id"), nullable=False, index=True
    )

    model_name: Mapped[str] = mapped_column(String(150), nullable=False)

    status: Mapped[str] = mapped_column(
        String(30), default="pending"
    )

    results: Mapped[dict] = mapped_column(JSON, default=dict)

    accuracy_score: Mapped[float | None] = mapped_column(
        nullable=True
    )

    average_latency_ms: Mapped[float | None] = mapped_column(
        nullable=True
    )

    total_cost_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 6), default=Decimal("0")
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class SemanticCache(Base):
    __tablename__ = "semantic_cache"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id"), nullable=False, index=True
    )

    query_text: Mapped[str] = mapped_column(Text, nullable=False)

    query_embedding: Mapped[list[float]] = mapped_column(
        Vector(384), nullable=False
    )

    cached_response: Mapped[dict] = mapped_column(JSON, nullable=False)

    model_name: Mapped[str] = mapped_column(String(150), nullable=False)

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Trace(Base):
    __tablename__ = "traces"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    trace_id: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )

    parent_span_id: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )

    team_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("teams.id"), nullable=True, index=True
    )

    operation: Mapped[str] = mapped_column(String(150), nullable=False)

    route: Mapped[str | None] = mapped_column(String(150), nullable=True)

    provider: Mapped[str | None] = mapped_column(String(100), nullable=True)

    model_name: Mapped[str | None] = mapped_column(String(150), nullable=True)

    status: Mapped[str] = mapped_column(String(30), default="success")

    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)

    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)

    cost_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 6), default=Decimal("0")
    )

    latency_ms: Mapped[int] = mapped_column(Integer, default=0)

    cache_hit: Mapped[bool] = mapped_column(Boolean, default=False)

    fallback_used: Mapped[bool] = mapped_column(Boolean, default=False)

    trace_metadata: Mapped[dict] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
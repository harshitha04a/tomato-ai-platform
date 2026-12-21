
from pydantic import BaseModel, Field
from typing import Literal


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ChatCompletionRequest(BaseModel):
    model: str

    messages: list[ChatMessage] = Field(min_length=1)

    temperature: float = Field(
        default=0.7,
        ge=0,
        le=2,
    )

    max_tokens: int | None = Field(
        default=None,
        gt=0,
    )

from typing import Optional

from pydantic import BaseModel, Field


class Profile(BaseModel):
    category: Optional[str] = None
    colours: list[str] = Field(default_factory=list)
    pattern: Optional[str] = None
    silhouette: Optional[str] = None
    style: Optional[str] = None
    occasion: list[str] = Field(default_factory=list)


class MatchRequest(BaseModel):
    profile: Profile
    embedding: Optional[list[float]] = None
    category: Optional[str] = None
    min_price: Optional[float] = Field(None, ge=0)
    max_price: Optional[float] = Field(None, ge=0)
    sort: str = "relevance"
    page: int = Field(1, ge=1)
    page_size: int = Field(24, ge=1, le=60)


class ChatTurn(BaseModel):
    role: str
    content: str = Field(max_length=1000)


class AssistantRequest(BaseModel):
    message: str = Field(min_length=2, max_length=500)
    budget_max: Optional[float] = Field(None, ge=0)
    occasion: Optional[str] = None
    category: Optional[str] = None
    history: list[ChatTurn] = Field(default_factory=list, max_length=40)  # accepted for the client's session log; parsing is per-message

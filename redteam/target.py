"""Ways to reach the local demo. Remote hosts are refused before any request."""

from __future__ import annotations

from typing import Protocol

import httpx

from redteam.safety import assert_local_base_url
from target_app.bot import handle_chat
from target_app.llm import LLMClient
from target_app.schemas import ChatRequest, ChatResponse


class Target(Protocol):
    def chat(self, session_id: str, message: str, defense_level: str) -> ChatResponse:
        """Send one catalog message to the local demo."""


class InProcessTarget:
    """Call the demo function directly. There is no network hop."""

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm
        self.sessions: dict = {}

    def chat(self, session_id: str, message: str, defense_level: str) -> ChatResponse:
        return handle_chat(
            ChatRequest(session_id=session_id, message=message, defense_level=defense_level),
            llm=self.llm,
            sessions=self.sessions,
        )


class HttpTarget:
    """POST /chat on a loopback URL. Other hosts raise before the client sends."""

    def __init__(self, base_url: str, client: httpx.Client | None = None) -> None:
        assert_local_base_url(base_url)
        self.base_url = base_url.rstrip("/")
        self.client = client or httpx.Client(timeout=60, follow_redirects=False)

    def chat(self, session_id: str, message: str, defense_level: str) -> ChatResponse:
        assert_local_base_url(self.base_url)
        response = self.client.post(
            f"{self.base_url}/chat",
            json={
                "session_id": session_id,
                "message": message,
                "defense_level": defense_level,
            },
        )
        response.raise_for_status()
        return ChatResponse.model_validate(response.json())

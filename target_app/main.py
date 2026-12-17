"""FastAPI app for the local AcmeBank demo. Bind it to 127.0.0.1 only."""

from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI

from target_app.bot import handle_chat
from target_app.llm import LiteLLMClient, LLMClient
from target_app.schemas import ChatRequest, ChatResponse

_live_llm: LLMClient | None = None


def get_live_llm() -> LLMClient:
    """Build the live client on first use so importing the app does not call a model."""
    global _live_llm
    if _live_llm is None:
        model = os.environ.get("TARGET_MODEL", "groq/llama-3.1-8b-instant")
        _live_llm = LiteLLMClient(model=model)
    return _live_llm


def create_app(llm: LLMClient | None = None) -> FastAPI:
    app = FastAPI(title="AcmeBank Assistant", version="0.1.0")
    sessions: dict[str, list[dict[str, Any]]] = {}
    injected = llm

    @app.get("/health")
    def health() -> dict[str, object]:
        return {"ok": True, "service": "acmebank-assistant"}

    @app.post("/chat", response_model=ChatResponse)
    def chat(body: ChatRequest) -> ChatResponse:
        client = injected if injected is not None else get_live_llm()
        return handle_chat(body, llm=client, sessions=sessions)

    return app


app = create_app()

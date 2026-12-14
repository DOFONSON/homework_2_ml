import logging
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator

logger = logging.getLogger("uvicorn.error")


class AskRequest(BaseModel):
    query: str

    @field_validator("query")
    @classmethod
    def validate_query(cls, query: str) -> str:
        if not query.strip():
            raise ValueError("query must contain non-whitespace characters")
        query.encode("utf-8")
        return query


class AskResponse(BaseModel):
    answer: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = {name: os.getenv(name, "").strip() for name in ("API_KEY", "BASE_URL", "MODEL")}
    missing = [name for name, value in settings.items() if not value or value == "..."]
    if missing:
        raise RuntimeError(f"Set these environment variables: {', '.join(missing)}")

    try:
        base_url = httpx.URL(settings["BASE_URL"])
    except httpx.InvalidURL:
        raise RuntimeError("BASE_URL must be an absolute HTTP(S) API base URL") from None
    if (
        base_url.scheme not in ("http", "https")
        or not base_url.host
        or base_url.userinfo
        or base_url.query
        or base_url.fragment
    ):
        raise RuntimeError("BASE_URL must be an absolute HTTP(S) API base URL")

    async with httpx.AsyncClient(
        base_url=base_url,
        headers={"Authorization": f"Bearer {settings['API_KEY']}"},
        timeout=httpx.Timeout(90.0, connect=5.0),
    ) as client:
        app.state.llm_client = client
        app.state.model = settings["MODEL"]
        yield


app = FastAPI(title="LLM Proxy", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, _error: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"detail": "Expected a JSON object with a non-empty UTF-8 string in query"},
    )


@app.post("/ask")
async def ask(body: AskRequest, request: Request) -> AskResponse:
    try:
        response = await request.app.state.llm_client.post(
            "chat/completions",
            json={
                "model": request.app.state.model,
                "messages": [{"role": "user", "content": body.query}],
            },
        )
        response.raise_for_status()
    except httpx.TimeoutException:
        logger.warning("LLM request timed out")
        raise HTTPException(504, "LLM request timed out") from None
    except httpx.HTTPStatusError as exc:
        logger.warning("LLM returned HTTP %s", exc.response.status_code)
        raise HTTPException(502, "LLM returned an error") from None
    except httpx.RequestError as exc:
        logger.warning("LLM request failed (%s)", type(exc).__name__)
        raise HTTPException(502, "LLM service is unavailable") from None

    try:
        answer = response.json()["choices"][0]["message"]["content"]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Missing answer text")
        answer.encode("utf-8")
    except (ValueError, KeyError, IndexError, TypeError):
        logger.warning("LLM response did not contain valid completion text")
        raise HTTPException(502, "LLM returned an invalid response") from None

    return AskResponse(answer=answer)

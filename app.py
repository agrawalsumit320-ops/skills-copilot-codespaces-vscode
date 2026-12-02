import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import UUID, uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request as FastAPIRequest, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).with_name(".env"))

app = FastAPI(title="AI Chat Assistant")
app.mount("/static", StaticFiles(directory=Path(__file__).with_name("static")), name="static")

session_history: dict[str, list[dict[str, str]]] = {}
MAX_HISTORY_MESSAGES = 20


class ChatMessage(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


def respond_to_message(message: str, session_id: str) -> str:
    api_key = os.getenv("API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="The assistant is not configured.")

    messages = [*session_history.get(session_id, []), {"role": "user", "content": message}]
    payload = {
        "model": os.getenv("MODEL", "gpt-4o-mini"),
        "messages": [{"role": "system", "content": "You are a helpful assistant."}, *messages],
    }
    request = Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + api_key, "Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=30) as upstream_response:
            data = json.loads(upstream_response.read().decode("utf-8"))
        reply = data["choices"][0]["message"]["content"]
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("The LLM returned an empty response.")
    except (HTTPError, URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError) as error:
        raise HTTPException(status_code=502, detail="The assistant could not complete your request.") from error

    session_history[session_id] = (
        messages + [{"role": "assistant", "content": reply}]
    )[-MAX_HISTORY_MESSAGES:]
    return reply


@app.get("/")
def home() -> Response:
    return FileResponse(Path(__file__).with_name("static") / "index.html")


def get_session_id(request: FastAPIRequest) -> str:
    try:
        return str(UUID(request.cookies.get("chat_session", "")))
    except (AttributeError, TypeError, ValueError):
        return str(uuid4())


@app.post("/chat")
def chat(body: ChatMessage, request: FastAPIRequest, response: Response) -> dict[str, str]:
    if not body.message.strip():
        raise HTTPException(status_code=422, detail="Message must not be empty.")
    session_id = get_session_id(request)
    response.set_cookie(
        "chat_session",
        session_id,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
    )
    return {"reply": respond_to_message(body.message.strip(), session_id)}

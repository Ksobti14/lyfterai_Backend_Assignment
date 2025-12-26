import hmac
import hashlib
import time
import uuid
from datetime import datetime
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel, Field
from pydantic import StringConstraints
from typing_extensions import Annotated
from app.config import DATABASE_URL, WEBHOOK_SECRET, LOG_LEVEL
from app.models import init_db
from app.storage import insert_message, fetch_messages, fetch_stats
from app.logging_utils import setup_logger
from app.metrics import inc_http, inc_webhook, render_metrics

app = FastAPI()
logger = setup_logger(LOG_LEVEL)

db_path = DATABASE_URL.replace("sqlite:///", "")
conn = init_db(db_path)


E164 = Annotated[str, StringConstraints(pattern=r"^\+\d+$")]
IsoTs = Annotated[str, StringConstraints(pattern=r".*Z$")]

class WebhookMessage(BaseModel):
    message_id: str = Field(..., min_length=1)
    from_: E164 = Field(..., alias="from")
    to: E164
    ts: IsoTs
    text: str | None = Field(None, max_length=4096)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start = time.time()
    response = await call_next(request)
    latency = int((time.time() - start) * 1000)

    inc_http(request.url.path, response.status_code)

    logger.info(
        "request",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "latency_ms": latency,
        },
    )
    return response


@app.post("/webhook")
async def webhook(request: Request):
    if not WEBHOOK_SECRET:
        raise HTTPException(503)

    raw_body = await request.body()
    signature = request.headers.get("X-Signature")

    expected = hmac.new(
        WEBHOOK_SECRET.encode(),
        raw_body,
        hashlib.sha256
    ).hexdigest()

    if not signature or signature != expected:
        inc_webhook("invalid_signature")
        raise HTTPException(401, detail="invalid signature")

    payload = WebhookMessage.model_validate_json(raw_body)
    msg = payload.model_dump(by_alias=True)
    msg["created_at"] = datetime.utcnow().isoformat() + "Z"

    result = insert_message(conn, msg)
    inc_webhook(result)

    return {"status": "ok"}


@app.get("/messages")
def list_messages(
    limit: int = 50,
    offset: int = 0,
    from_: str | None = None,
    since: str | None = None,
    q: str | None = None,
):
    data, total = fetch_messages(conn, limit, offset, from_, since, q)
    return {
        "data": data,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@app.get("/stats")
def stats():
    return fetch_stats(conn)


@app.get("/health/live")
def health_live():
    return {"status": "live"}


@app.get("/health/ready")
def health_ready():
    try:
        conn.execute("SELECT 1")
        if not WEBHOOK_SECRET:
            raise Exception
        return {"status": "ready"}
    except Exception:
        raise HTTPException(503)


@app.get("/metrics")
def metrics():
    return render_metrics()
